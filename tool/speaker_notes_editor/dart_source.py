"""Scan Dart source and edit string literals without evaluating Dart code."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Token:
    kind: str
    text: str
    start: int
    end: int


_IDENTIFIER = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*")
_SHORT_REFERENCE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_NUMBER = re.compile(
    r"0[xX][0-9a-fA-F][0-9a-fA-F_]*|"
    r"(?:[0-9][0-9_]*(?:\.[0-9][0-9_]*)?|\.[0-9][0-9_]*)(?:[eE][+-]?[0-9][0-9_]*)?"
)
_COMMENT_MARKER = re.compile(r"/\*|\*/")
_LINE_END = re.compile(r"[\r\n]")
_QUOTES = ("'", '"')


def _comment_end(source: str, start: int) -> int:
    if source.startswith("//", start):
        newline = _LINE_END.search(source, start + 2)
        return newline.start() if newline else len(source)
    depth = 1
    for marker in _COMMENT_MARKER.finditer(source, start + 2):
        depth += 1 if marker[0] == "/*" else -1
        if depth == 0:
            return marker.end()
    raise ValueError(f"Unterminated Dart comment at offset {start}")


def _is_string(source: str, i: int) -> bool:
    return source[i] in _QUOTES or (
        source[i] == "r" and i + 1 < len(source) and source[i + 1] in _QUOTES
    )


def _string_style(source: str, start: int) -> tuple[bool, str]:
    raw = source[start] == "r"
    i = start + int(raw)
    quote = source[i]
    return raw, quote * 3 if source.startswith(quote * 3, i) else quote


def _interpolation_end(source: str, start: int) -> int:
    """Find the end of a braced interpolation, including its closing brace."""
    i = start + 2
    depth = 1
    while i < len(source):
        if source.startswith(("//", "/*"), i):
            i = _comment_end(source, i)
        elif _is_string(source, i):
            i = _string_end(source, i)
        elif match := _IDENTIFIER.match(source, i):
            i = match.end()
        else:
            char = source[i]
            i += 1
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    return i
    raise ValueError(f"Unterminated Dart interpolation at offset {start}")


def _string_end(source: str, start: int) -> int:
    raw, delimiter = _string_style(source, start)
    i = start + int(raw) + len(delimiter)
    while i < len(source):
        if source.startswith(delimiter, i):
            return i + len(delimiter)
        if not raw and source[i] == "\\":
            i += 2
        elif not raw and source.startswith("${", i):
            i = _interpolation_end(source, i)
        elif len(delimiter) == 1 and source[i] in "\r\n":
            break
        else:
            i += 1
    raise ValueError(f"Unterminated Dart string at offset {start}")


def tokenize(source: str) -> list[Token]:
    """Return non-comment tokens. Each punctuation symbol is a separate token."""
    tokens = []
    i = 0
    while i < len(source):
        if source[i].isspace():
            i += 1
            continue
        if source.startswith(("//", "/*"), i):
            i = _comment_end(source, i)
            continue
        if _is_string(source, i):
            kind, end = "string", _string_end(source, i)
        elif match := _IDENTIFIER.match(source, i):
            kind, end = "identifier", match.end()
        elif match := _NUMBER.match(source, i):
            kind, end = "number", match.end()
        else:
            kind, end = "symbol", i + 1
        tokens.append(Token(kind, source[i:end], i, end))
        i = end
    return tokens


_ESCAPES = {"n": "\n", "r": "\r", "t": "\t", "b": "\b", "f": "\f", "v": "\v"}
_UNICODE_ESCAPE = re.compile(r"u(?:\{([0-9a-fA-F]{1,6})\}|([0-9a-fA-F]{4}))")
_BYTE_ESCAPE = re.compile(r"x([0-9a-fA-F]{2})")


def _escape(body: str, i: int) -> tuple[str, int]:
    char = body[i]
    if char in "xu":
        pattern = _BYTE_ESCAPE if char == "x" else _UNICODE_ESCAPE
        match = pattern.match(body, i)
        if not match:
            raise ValueError("Invalid Dart character escape")
        return chr(int(match[match.lastindex], 16)), match.end()
    return _ESCAPES.get(char, char), i + 1


def _parts(lexeme: str) -> Iterator[tuple[bool, str | None]]:
    """Yield (is_interpolation, text_or_name). Complex expressions have no name."""
    raw, delimiter = _string_style(lexeme, 0)
    body = lexeme[int(raw) + len(delimiter) : -len(delimiter)]
    body = body.replace("\r\n", "\n").replace("\r", "\n")
    if len(delimiter) == 3:
        body = re.sub(r"^[ \t]*\n", "", body, count=1)
    if raw:
        yield False, body
        return
    i = 0
    for_special = re.compile(r"[\\$]")
    while match := for_special.search(body, i):
        pos = match.start()
        yield False, body[i:pos]
        if body[pos] == "\\":
            character, i = _escape(body, pos + 1)
            yield False, character
        elif body.startswith("${", pos):
            i = _interpolation_end(body, pos)
            name = body[pos + 2 : i - 1].strip()
            yield True, name if _IDENTIFIER.fullmatch(name) else None
        elif name_match := _SHORT_REFERENCE.match(body, pos + 1):
            i = name_match.end()
            yield True, name_match[0]
        else:
            i = pos + 1
            yield True, None
    yield False, body[i:]


def decode_strings(
    tokens: Sequence[Token], resolve: Callable[[str], str | None] | None = None
) -> str | None:
    if not tokens or any(token.kind != "string" for token in tokens):
        return None
    pieces = []
    try:
        for token in tokens:
            for reference, value in _parts(token.text):
                if reference and value is not None:
                    value = resolve(value) if resolve else None
                if value is None:
                    return None
                pieces.append(value)
    except (ValueError, IndexError):
        return None
    # Dart uses UTF-16. Adjacent surrogate escapes can encode a single emoji.
    units = "".join(pieces).encode("utf-16-le", errors="surrogatepass")
    return units.decode("utf-16-le", errors="surrogatepass")


def string_references(tokens: Sequence[Token]) -> tuple[str, ...]:
    names = {}
    for token in tokens:
        if token.kind == "string":
            for reference, value in _parts(token.text):
                if reference and value is not None:
                    names[value] = None
    return tuple(names)


def _literal_text(text: str, delimiter: str) -> str:
    escapes = {v: "\\" + k for k, v in _ESCAPES.items()}
    escapes.update({"$": r"\$", "\\": r"\\", delimiter[0]: "\\" + delimiter[0]})
    if len(delimiter) == 3:
        del escapes["\n"]
    result = []
    for char in text:
        if char in escapes:
            result.append(escapes[char])
        elif char != "\n" and (ord(char) < 32 or 0xD800 <= ord(char) <= 0xDFFF):
            result.append(f"\\u{ord(char):04x}")
        else:
            result.append(char)
    return "".join(result)


def encode_string(
    text: str,
    previous_tokens: Sequence[Token],
    references: Mapping[str, str] | None = None,
) -> str:
    raw, delimiter = False, "'"
    if previous_tokens and previous_tokens[0].kind == "string":
        raw, delimiter = _string_style(previous_tokens[0].text, 0)
    if "\n" in text:
        delimiter = delimiter[0] * 3
    opening = delimiter + ("\n" if len(delimiter) == 3 else "")
    names_by_value = {}
    if references:
        for name in string_references(previous_tokens):
            if value := references.get(name):
                names_by_value.setdefault(value, name)
    if (raw and delimiter not in text and not text.endswith(delimiter[0])
            and not names_by_value and all(c == "\n" or c.isprintable() for c in text)):
        return "r" + opening + text + delimiter

    body = []
    i = 0
    if names_by_value:
        # A longer retained value takes precedence when reference values overlap.
        values = sorted(names_by_value, key=len, reverse=True)
        for match in re.finditer("|".join(map(re.escape, values)), text):
            body.append(_literal_text(text[i:match.start()], delimiter))
            body.append("${" + names_by_value[match[0]] + "}")
            i = match.end()
    body.append(_literal_text(text[i:], delimiter))
    return opening + "".join(body) + delimiter
