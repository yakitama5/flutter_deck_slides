"""Run the workspace speaker notes editor on the loopback interface."""

import argparse
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from threading import Lock, Thread
from urllib.parse import quote, unquote, urlsplit

from .catalog import Deck, list_decks, load_slides
from .notes import EditorError, note_document


_WEB = Path(__file__).with_name("web")
_IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif", ".svg"}
_MAX_REQUEST_BYTES = 256 * 1024
_BASE = re.compile(r"<base\b[^>]*>", re.IGNORECASE)


def _file_under(base: Path, *parts: str) -> Path | None:
    if any(part in {"", ".", ".."} or any(char in part for char in "/\\\0") for part in parts):
        return None
    file = base.joinpath(*parts).resolve()
    return file if file.is_relative_to(base) and file.is_file() else None


def _art_file(deck: Deck, name: str) -> Path | None:
    parts = name.split("/")
    if parts[0] != "assets" or Path(name).suffix.lower() not in _IMAGES:
        return None
    return _file_under(deck.path, *parts)


def _app_base(deck: Deck) -> str:
    return f"/preview/{quote(deck.id, safe='')}/"


class Previews:
    def __init__(self, root: Path):
        self.root = root
        self.cache = root / ".dart_tool" / "speaker_notes_editor"
        self.lock = Lock()
        self.build_lock = Lock()
        self.jobs: dict[str, dict[str, str]] = {}

    def folder(self, deck: Deck) -> Path | None:
        local = (self.cache / deck.id).resolve()
        existing = (deck.path / "build" / "web").resolve()
        for directory, parent in ((local, self.root), (existing, deck.path)):
            if directory.is_relative_to(parent) and _file_under(directory, "index.html"):
                return directory
        return None

    def status(self, deck: Deck) -> dict[str, str]:
        with self.lock:
            return self._status(deck)

    def _status(self, deck: Deck) -> dict[str, str]:
        return self.jobs.get(deck.id) or {"state": "ready" if self.folder(deck) else "unbuilt"}

    def start(self, deck: Deck) -> dict[str, str]:
        with self.lock:
            status = self._status(deck)
            if status["state"] not in {"ready", "building"}:
                status = {"state": "building"}
                self.jobs[deck.id] = status
                Thread(target=self._build, args=(deck,), daemon=True).start()
            return status

    def _build(self, deck: Deck) -> None:
        outcome = None
        try:
            with self.build_lock:
                launcher = _flutter_launcher()
                if not launcher:
                    raise RuntimeError("Flutter SDKを見つけられません。READMEのセットアップを確認してください。")
                if not self.cache.resolve().is_relative_to(self.root):
                    raise RuntimeError("リポジトリ内にプレビューを保存できません。")
                self.cache.mkdir(parents=True, exist_ok=True)
                with tempfile.TemporaryDirectory(dir=self.cache) as temporary:
                    bundle = Path(temporary) / "web"
                    result = subprocess.run(
                        [*launcher, "--suppress-analytics", "build", "web", "--no-pub",
                         "--no-wasm-dry-run", "--no-web-resources-cdn",
                         "--base-href", _app_base(deck), "--output", str(bundle)],
                        cwd=deck.path,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        encoding="utf-8",
                        errors="replace",
                        timeout=600,
                    )
                    if result.returncode or not (bundle / "index.html").is_file():
                        lines = result.stdout.strip().splitlines()[-8:]
                        excerpt = "\n".join(lines)[-1600:]
                        raise RuntimeError("FlutterのWebビルドに失敗しました。\n" + excerpt)
                    bundle.rename(self.cache / deck.id)
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
            outcome = {"state": "error", "message": str(error)}
        finally:
            with self.lock:
                if outcome is None:
                    self.jobs.pop(deck.id, None)
                else:
                    self.jobs[deck.id] = outcome


def _flutter_launcher() -> list[str]:
    if flutter := shutil.which("flutter"):
        return [flutter]
    if mise := shutil.which("mise"):
        return [mise, "exec", "--", "flutter"]
    return []


class Editor:
    def __init__(self, root: Path):
        self.root = root.resolve()
        self.previews = Previews(self.root)
        self.write_lock = Lock()

    def decks(self) -> list[Deck]:
        return list_decks(self.root)

    def deck(self, deck_id: str) -> Deck:
        match = next((deck for deck in self.decks() if deck.id == deck_id), None)
        if match is None:
            raise EditorError(404, "デッキが見つかりません。")
        return match

    def describe(self, deck: Deck) -> dict:
        # Read Dart and its Markdown companion at the same point in a save.
        with self.write_lock:
            slides = load_slides(deck)
            preview = self.previews.folder(deck)
            items = []
            for index, slide in enumerate(slides):
                document = note_document(deck, slide, index)
                item = {
                    "id": slide.route,
                    "route": slide.route,
                    "title": slide.title,
                    "note": document.payload() if document else None,
                }
                if slide.asset and _art_file(deck, slide.asset):
                    item["imageUrl"] = f"/art/{quote(deck.id, safe='')}/{quote(slide.asset)}"
                if preview:
                    step = f"?step={slide.step}" if slide.step > 1 else ""
                    item["previewUrl"] = f"{_app_base(deck)}#{quote(slide.route)}{step}"
                else:
                    item["previewBuildable"] = True
                    item["previewMessage"] = "このページはFlutterで描画します。プレビュー用にビルドできます。"
                items.append(item)
        return {"id": deck.id, "title": deck.title, "slides": items}

    def save(self, deck: Deck, slide_id: str, payload: dict) -> dict:
        text, revision = payload.get("text"), payload.get("revision")
        if not isinstance(text, str) or not isinstance(revision, str):
            raise EditorError(400, "本文と編集時のバージョンを指定してください。")
        try:
            text.encode("utf-8")
        except UnicodeEncodeError as error:
            raise EditorError(400, "原稿に無効な文字が含まれています。") from error
        with self.write_lock:
            for index, slide in enumerate(load_slides(deck)):
                if slide.route != slide_id:
                    continue
                document = note_document(deck, slide, index)
                if document is None:
                    raise EditorError(409, "このページに編集できるノートがありません。")
                document.save(text, revision)
                updated = next(item for item in load_slides(deck) if item.route == slide_id)
                return note_document(deck, updated, index).payload()
        raise EditorError(404, "スライドが見つかりません。")


class Handler(BaseHTTPRequestHandler):
    def __init__(self, *args, editor: Editor, **kwargs):
        self.editor = editor
        super().__init__(*args, **kwargs)

    def do_GET(self) -> None:
        self._handle()

    def do_HEAD(self) -> None:
        self._handle()

    def do_PUT(self) -> None:
        self._handle()

    def do_POST(self) -> None:
        self._handle()

    def _handle(self) -> None:
        try:
            port = self.server.server_port
            host = self.headers.get("Host")
            if host not in {f"127.0.0.1:{port}", f"localhost:{port}"}:
                raise EditorError(403, "ローカルの編集画面からアクセスしてください。")
            reading = self.command in {"GET", "HEAD"}
            if not reading:
                origin = self.headers.get("Origin")
                if self.headers.get("X-Note-Editor") != "1" or origin not in {None, f"http://{host}"}:
                    raise EditorError(403, "ローカルの編集画面から保存してください。")
            parts = [unquote(part) for part in urlsplit(self.path).path.strip("/").split("/")]
            if parts[:2] == ["api", "decks"]:
                self._api(parts[2:], reading)
                return
            if reading and self._static(parts):
                return
            raise EditorError(404, "ページが見つかりません。")
        except EditorError as error:
            self._json(error.status, {"error": str(error)})
        except (BrokenPipeError, ConnectionResetError):
            # Browsers cancel a preview request when the slide changes.
            return
        except (OSError, ValueError) as error:
            self.log_error("%s", error)
            self._json(500, {"error": "ローカルのスライドファイルを読み込めませんでした。"})

    def _api(self, parts: list[str], reading: bool) -> None:
        if not parts and reading:
            self._json(200, {"decks": [{"id": deck.id, "title": deck.title} for deck in self.editor.decks()]})
            return
        if not parts:
            raise EditorError(404, "デッキが見つかりません。")
        deck = self.editor.deck(parts[0])
        if reading and len(parts) == 1:
            self._json(200, self.editor.describe(deck))
        elif parts[1:] == ["preview"] and self.command in {"GET", "POST"}:
            if reading:
                self._json(200, self.editor.previews.status(deck))
            else:
                self._request_json()
                self._json(202, self.editor.previews.start(deck))
        elif self.command == "PUT" and len(parts) == 4 and parts[1] == "slides" and parts[3] == "note":
            self._json(200, self.editor.save(deck, parts[2], self._request_json()))
        else:
            raise EditorError(404, "ページが見つかりません。")

    def _request_json(self) -> dict:
        if self.headers.get_content_type() != "application/json":
            raise EditorError(415, "JSON形式で送信してください。")
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= _MAX_REQUEST_BYTES:
                raise EditorError(413, "送信サイズが上限を超えています。")
            payload = json.loads(self.rfile.read(size))
        except (ValueError, UnicodeDecodeError) as error:
            raise EditorError(400, "送信内容を読み込めませんでした。") from error
        if not isinstance(payload, dict):
            raise EditorError(400, "送信内容を読み込めませんでした。")
        return payload

    def _static(self, parts: list[str]) -> bool:
        file = None
        if len(parts) == 1 and parts[0] in {"", "index.html", "styles.css", "app.js"}:
            file = _file_under(_WEB.resolve(), parts[0] or "index.html")
        elif len(parts) >= 2 and parts[0] in {"art", "preview"}:
            deck = self.editor.deck(parts[1])
            if parts[0] == "art":
                file = _art_file(deck, "/".join(parts[2:]))
            elif folder := self.editor.previews.folder(deck):
                file = _file_under(folder, *(parts[2:] or ["index.html"]))
                if file and file.name == "index.html":
                    index = file.read_text(encoding="utf-8")
                    html = _BASE.sub(f'<base href="{_app_base(deck)}">', index, count=1)
                    self._bytes(200, "text/html; charset=utf-8", html.encode("utf-8"))
                    return True
        if file is None:
            return False
        content_type = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
        if content_type.startswith("text/"):
            content_type += "; charset=utf-8"
        with file.open("rb") as stream:
            self._headers(200, content_type, stream.seek(0, 2))
            if self.command != "HEAD":
                stream.seek(0)
                shutil.copyfileobj(stream, self.wfile)
        return True

    def _json(self, status: int, data: dict) -> None:
        self._bytes(status, "application/json; charset=utf-8", json.dumps(data, ensure_ascii=False).encode("utf-8"))

    def _bytes(self, status: int, content_type: str, body: bytes) -> None:
        self._headers(status, content_type, len(body))
        if self.command != "HEAD":
            self.wfile.write(body)

    def _headers(self, status: int, content_type: str, length: int) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()

    def log_request(self, code="-", size="-") -> None:
        pass


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8768, help="Loopback port (default: 8768)")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2], help="FlutterDeck workspace")
    args = parser.parse_args()
    if not (args.root / "slides").is_dir():
        parser.error("スライドのリポジトリルートを指定してください。")
    editor = Editor(args.root)
    with ThreadingHTTPServer(("127.0.0.1", args.port), partial(Handler, editor=editor)) as server:
        print(f"ノート編集  http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
