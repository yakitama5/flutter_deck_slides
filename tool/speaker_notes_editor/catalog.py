"""Read the deck's registered slides and bind notes to their Dart literals."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re

if __package__:
    from .dart_source import Token, decode_strings, string_references, tokenize
else:
    from dart_source import Token, decode_strings, string_references, tokenize


@dataclass(frozen=True)
class Deck:
    id: str
    title: str
    path: Path


@dataclass(frozen=True)
class NoteBinding:
    text: str
    path: Path | None
    source: str = ''
    tokens: tuple[Token, ...] = ()
    references: dict[str, str] = field(default_factory=dict)
    reason: str | None = None


@dataclass(frozen=True)
class Slide:
    route: str
    title: str
    asset: str | None
    note: NoteBinding | None
    step: int = 1


def _file_under(root: Path, relative: str | Path) -> Path | None:
    """All callers pass a trusted root. Reject symlink escapes and non-files."""
    path = (root / relative).resolve()
    return path if path.is_relative_to(root) and path.is_file() else None


def list_decks(root: Path) -> list[Deck]:
    slides = root.resolve() / 'slides'
    decks = []
    for path in sorted(slides.iterdir()):
        if path.is_symlink() or not path.is_dir() or (path / 'lib').is_symlink():
            continue
        manifest = _file_under(path, 'pubspec.yaml')
        main = _file_under(path / 'lib', 'main.dart')
        if not main or not manifest:
            continue
        if not re.search(r'\bFlutterDeckApp\s*\(', main.read_text(encoding='utf-8')):
            continue
        title = path.name
        readme = _file_under(path, 'README.md')
        if readme:
            heading = re.search(r'^#\s+(.+)$', readme.read_text(encoding='utf-8'), re.M)
            if heading:
                title = heading[1].strip()
        decks.append(Deck(path.name, title, path))
    return decks


# Each slice contains the scanner's original Token objects, including offsets.
_OPEN = {'(': ')', '[': ']', '{': '}'}


def _end(tokens, start):
    """Index of the bracket matching the opener at start."""
    stack = []
    for index in range(start, len(tokens)):
        value = tokens[index].text
        if value in _OPEN:
            stack.append(_OPEN[value])
        elif stack and value == stack[-1]:
            stack.pop()
            if not stack:
                return index
    raise ValueError('Dart のかっこが閉じていません。')


def _arguments(tokens):
    """Split call arguments or collection items at top-level commas."""
    start = index = 0
    while index < len(tokens):
        value = tokens[index].text
        if value in _OPEN:
            index = _end(tokens, index)
        elif value == ',':
            if index > start:
                yield tokens[start:index]
            start = index + 1
        index += 1
    if start < len(tokens):
        yield tokens[start:]


def _fields(arguments):
    return {
        arg[0].text: arg[2:]
        for arg in arguments
        if len(arg) >= 3 and arg[1].text == ':'
    }


def _call(tokens, name):
    for i in range(len(tokens) - 1):
        if tokens[i].text == name and tokens[i + 1].text == '(':
            return tokens[i + 2:_end(tokens, i + 1)]
    return None


def _array(tokens, name, separator):
    for i in range(len(tokens) - 2):
        if tokens[i].text == name and tokens[i + 1].text == separator:
            # An explicit element type can precede an initializer's '['.
            j = i + 2
            if tokens[j].text == '<':
                while j < len(tokens) and tokens[j].text != '>':
                    j += 1
                j += 1
            if j < len(tokens) and tokens[j].text == '[':
                return tokens[j + 1:_end(tokens, j)]
    return None


def _identifier(tokens):
    if len(tokens) == 1 and re.fullmatch(r'[a-zA-Z_$][\w$]*', tokens[0].text):
        return tokens[0].text
    return None


class _Source:
    def __init__(self, path):
        self.path = path
        self.text = path.read_bytes().decode('utf-8')
        self.tokens = tokenize(self.text)
        self.constants = {}
        self.builders = {}
        tokens = self.tokens
        for i in range(len(tokens) - 3):
            if tokens[i].text == 'const':
                name = i + 2 if tokens[i + 1].text == 'String' else i + 1
                if tokens[name + 1].text == '=':
                    end = name + 2
                    while end < len(tokens) and tokens[end].text != ';':
                        end += 1
                    self.constants[tokens[name].text] = tokens[name + 2:end]
            if tokens[i].text == 'FlutterDeckSlide' and tokens[i + 2].text == '(':
                end = _end(tokens, i + 2) + 1
                if end < len(tokens) and tokens[end].text == '{':
                    self.builders[tokens[i + 1].text] = tokens[end + 1:_end(tokens, end)]


class _Catalog:
    def __init__(self, deck):
        self.deck = deck
        self.lib = deck.path.resolve() / 'lib'
        if self.lib.is_symlink():
            raise ValueError('lib の参照先を確認してください。')
        self.sources = {}
        self.main = self.read('main.dart')
        self.pages = self.read('pages.dart')
        self.notes = self.read('speaker_notes.dart')
        self.support = self.read('sources.dart')
        self.widgets = self.read('widgets.dart')
        # ClaudeNotebookLM keeps each registered build function in its own file.
        # Follow explicit relative imports instead of guesses based on filenames.
        self.builders = {}
        imported = []
        if self.main:
            for i, token in enumerate(self.main.tokens[:-1]):
                if token.text == 'import':
                    name = decode_strings([self.main.tokens[i + 1]])
                    if name and name.startswith('slides/') and name.endswith('.dart'):
                        imported.append(self.read(name))
        for src in [self.main, *imported]:
            if src:
                self.builders.update({k: (src, v) for k, v in src.builders.items()})

    def read(self, name):
        if name not in self.sources:
            path = _file_under(self.lib, name)
            self.sources[name] = _Source(path) if path else None
        return self.sources[name]

    def value(self, tokens, source, seen=()):
        def resolve(key):
            if key in seen:
                return None
            for src in (source, self.pages, self.main, self.support, self.widgets):
                if src and key in src.constants:
                    return self.value(src.constants[key], src, seen + (key,))
            return None

        key = _identifier(tokens)
        if key is not None:
            return resolve(key)
        return decode_strings(tokens, resolve)

    def binding(self, tokens, src):
        if not tokens:
            return None
        if (
            len(tokens) == 3
            and tokens[1].text == '.'
            and tokens[0].text in ('SpeakerNotes', 'FestivalNotes')
        ):
            key = tokens[2].text
            if not self.notes or key not in self.notes.constants:
                return NoteBinding('', None, reason=f'lib/speaker_notes.dart の {key} が見つかりません。')
            src = self.notes
            tokens = src.constants[key]
        elif (key := _identifier(tokens)) in src.constants:
            tokens = src.constants[key]
        references = {}
        for key in string_references(tokens):
            for owner in (src, self.main, self.pages, self.support):
                if owner and key in owner.constants:
                    value = self.value(owner.constants[key], owner)
                    if value is not None:
                        references[key] = value
                    break
        value = decode_strings(tokens, references.get)
        if value is None:
            return NoteBinding('', None, reason='このノートは Dart の式から動的に生成されます。')
        if any(src.text[left.end:right.start].strip() for left, right in zip(tokens, tokens[1:])):
            return NoteBinding(value, None, reason='本文の途中に Dart のコメントがあります。')
        return NoteBinding(value, src.path, src.text, tuple(tokens), references)

    def asset(self, value):
        if not value or not value.startswith('assets/'):
            return None
        if Path(value).suffix.lower() not in ('.png', '.jpg', '.jpeg', '.webp', '.gif'):
            return None
        return value if _file_under(self.deck.path.resolve(), value) else None

    def slide(self, fields, src, route=None):
        def val(key):
            return self.value(fields.get(key, []), src)

        route = route or val('route')
        if not route:
            return None
        title = val('title') or route.strip('/').split('/')[-1]
        asset = val('assetPath') or val('asset')
        image_set = fields.get('preloadImages') or fields.get('images') or []
        if not asset and len(image_set) >= 3 and image_set[0].text == '{':
            items = list(_arguments(image_set[1:-1]))
            if len(items) == 1:
                image = items[0]
                if len(image) == 3 and image[1].text == '.' and self.widgets:
                    asset = self.value(self.widgets.constants.get(image[2].text, []), self.widgets)
                else:
                    asset = self.value(image, src)
        steps = fields.get('steps', [])
        step = int(steps[0].text) if len(steps) == 1 and steps[0].text.isdecimal() else 1
        notes = fields.get('speakerNotes') or fields.get('notes', [])
        return Slide(route, title.replace('\n', ' '), self.asset(asset), self.binding(notes, src), step)

    def page_rows(self, name):
        # These page lists are the ones iterated directly inside FlutterDeckApp.slides.
        for src in (self.pages, self.main):
            if not src:
                continue
            array = _array(src.tokens, name, '=')
            if array is None:
                continue
            for row in _arguments(array):
                start = next(i for i, token in enumerate(row) if token.text == '(')
                args = list(_arguments(row[start + 1:_end(row, start)]))
                fields = _fields(args)
                route = None
                if name == 'festivalPages':
                    # FestivalPage(slug, title, asset, notes, {revealOrigin})
                    route = '/story/' + self.value(args[0], src)
                    fields = dict(zip(('title', 'asset', 'notes'), args[1:4]))
                elif name == 'osoPages':
                    number = int(fields['number'][0].text)
                    route = f"/storybook/{number:02}-{self.value(fields['slug'], src)}"
                slide = self.slide(fields, src, route)
                if slide:
                    yield slide
            return

    def slides(self):
        if not self.main:
            return []
        entries = _array(self.main.tokens, 'slides', ':')
        result = []
        for entry in _arguments(entries or []):
            if entry[0].text == 'for':
                # The collection being iterated is named in the for(...) header.
                header = entry[2:_end(entry, 1)]
                name = next((t.text for t in header if t.text.endswith('Pages')), None)
                if name:
                    result.extend(self.page_rows(name))
                continue
            src = self.main
            if entry[0].text in self.builders:
                src, entry = self.builders[entry[0].text]
            for config in ('FlutterDeckSlideConfiguration', '_buildMaterialSlide', '_slide'):
                args = _call(entry, config)
                if args is not None:
                    slide = self.slide(_fields(_arguments(args)), src)
                    if slide:
                        result.append(slide)
                    break
        return result


def load_slides(deck: Deck) -> list[Slide]:
    return _Catalog(deck).slides()
