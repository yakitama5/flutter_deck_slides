"""Read and update the text behind an existing FlutterDeck note."""

from dataclasses import dataclass
from hashlib import sha256
import os
from pathlib import Path
import re
import stat
import tempfile

from .catalog import Deck, NoteBinding, Slide
from .dart_source import encode_string


class EditorError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class TextSpan:
    path: Path
    source: str
    start: int
    end: int
    suffix: str = ""

    @property
    def value(self) -> str:
        return self.source[self.start : self.end]

    def replace(self, value: str) -> str:
        if "\r\n" in self.source:
            value = value.replace("\r\n", "\n").replace("\n", "\r\n")
        return self.source[: self.start] + value + self.suffix + self.source[self.end :]


@dataclass(frozen=True)
class NoteDocument:
    note: NoteBinding
    span: TextSpan | None
    markdown: TextSpan | None = None
    reason: str | None = None

    @property
    def text(self) -> str:
        return self.note.text if self.markdown is None else self.note.text.strip()

    @property
    def revision(self) -> str:
        digest = sha256(self.text.encode("utf-8"))
        for span in (self.span, self.markdown):
            if span is not None:
                digest.update(b"\0" + os.fsencode(span.path))
                digest.update(b"\0" + span.value.encode("utf-8"))
        return digest.hexdigest()

    def payload(self) -> dict:
        result = {
            "text": self.text,
            "revision": self.revision,
            "writable": self.span is not None and self.reason is None,
        }
        if self.reason:
            result["reason"] = self.reason
        return result

    def save(self, text: str, revision: str) -> None:
        if self.span is None or self.reason:
            raise EditorError(409, self.reason or "このノートの編集元を特定できませんでした。")
        if revision != self.revision:
            raise EditorError(409, "別の編集でノートが変更されました。最新の原稿を読み込んでください。")

        text = text.replace("\r\n", "\n").replace("\r", "\n")
        changes = {}
        generated = self.markdown is not None and self.markdown.path.parent.name == _GENERATED_DECK
        if self.markdown is not None:
            text = text.strip()
            # The existing LT generator splits on every occurrence of its marker.
            has_marker = re.search(r"(?m)^## ", text) or "**話す**" in text if generated else _HEADING.search(text)
            if has_marker:
                raise EditorError(422, "原稿の章見出しと重なる行を変更して保存してください。")
            if not text and generated:
                raise EditorError(422, "このデッキの原稿は、各ページに読み上げ本文が必要です。")
            changes[self.markdown] = self.markdown.replace(text)

        if text != self.text:
            literal = encode_string(text + "\n" if generated else text, self.note.tokens, self.note.references)
            changes[self.span] = self.span.replace(literal)
            _write_changes(changes)


_GENERATED_DECK = "20260919_flutterkaigi_mini_lt"
_MIRRORED_DECK = "202609_technologychoice_reasons"
_HEADING = re.compile(r"^## (\d{2}) ([^\r\n]+)\r?$", re.MULTILINE)


def note_document(deck: Deck, slide: Slide, index: int) -> NoteDocument | None:
    note = slide.note
    if note is None:
        return None
    if note.path is None or not note.tokens:
        return NoteDocument(note, None, reason=note.reason or "このノートは読み取り専用です。")

    span = TextSpan(note.path, note.source, note.tokens[0].start, note.tokens[-1].end)
    if deck.id not in {_GENERATED_DECK, _MIRRORED_DECK}:
        return NoteDocument(note, span)

    mirror = _manuscript_span(deck, slide, index)
    if mirror is None:
        return NoteDocument(
            note,
            span,
            reason="SCRIPT.md の本文とスライドのノートが一致していません。同期後に編集できます。",
        )
    return NoteDocument(note, span, mirror)


def _manuscript_span(deck: Deck, slide: Slide, index: int) -> TextSpan | None:
    file = deck.path / "SCRIPT.md"
    if not file.is_file() or file.is_symlink():
        return None
    source = file.read_bytes().decode("utf-8")
    headings = list(_HEADING.finditer(source))

    for position, heading in enumerate(headings):
        end = headings[position + 1].start() if position + 1 < len(headings) else len(source)
        section = source[heading.end() : end]
        if deck.id == _GENERATED_DECK:
            if int(heading[1]) != index + 1 or heading[2].strip() != slide.title.strip():
                continue
            marker = re.search(r"^\*\*話す\*\*\r?$", section, re.MULTILINE)
        else:
            marker = re.search(rf"^[^\r\n]+／`{re.escape(slide.route)}`\r?$", section, re.MULTILINE)
            if not marker:
                continue
        if not marker:
            return None

        body = section[marker.end() :]
        start = heading.end() + marker.end() + (len(body) - len(body.lstrip()))
        current = slide.note.text.strip()
        if "\r\n" in source:
            current = current.replace("\r\n", "\n").replace("\n", "\r\n")
        if not current and deck.id == _MIRRORED_DECK:
            gap = re.match(r"\r?\n\r?\n", body)
            if gap is None:
                return None
            start = heading.end() + marker.end() + gap.end()
            padding = "\r\n\r\n" if "\r\n" in source else "\n\n"
            suffix = "" if source[start:].startswith(padding) or start == len(source) else padding
            return TextSpan(file, source, start, start, suffix)
        rest = source[start:end]
        if not rest.startswith(current) or (deck.id == _GENERATED_DECK and rest.strip() != current):
            return None
        if rest[len(current) :].strip() and not rest[len(current) :].startswith(("\n\n", "\r\n\r\n")):
            return None
        return TextSpan(file, source, start, start + len(current))

    return None


def _write_changes(changes: dict[TextSpan, str]) -> None:
    staged = []
    replaced = []
    try:
        for span, value in changes.items():
            staged.append((span, value, _stage(span.path, value)))
        for span in changes:
            if span.path.read_bytes() != span.source.encode("utf-8"):
                raise EditorError(409, "保存中に原稿が変更されました。最新の原稿を読み込んでください。")
        for span, value, temporary in staged:
            os.replace(temporary, span.path)
            replaced.append((span, value))
    except OSError as error:
        for span, value in reversed(replaced):
            if span.path.read_bytes() == value.encode("utf-8"):
                os.replace(_stage(span.path, span.source), span.path)
        raise EditorError(500, "原稿ファイルを保存できませんでした。書き込み権限を確認してください。") from error
    finally:
        for _, _, temporary in staged:
            temporary.unlink(missing_ok=True)


def _stage(path: Path, text: str) -> Path:
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as file:
        temporary = Path(file.name)
        try:
            temporary.chmod(stat.S_IMODE(path.stat().st_mode))
            file.write(text.encode("utf-8"))
            file.flush()
            os.fsync(file.fileno())
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
    return temporary
