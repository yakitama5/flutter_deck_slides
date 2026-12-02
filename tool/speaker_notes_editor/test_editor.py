"""End-to-end source saves against isolated copies of the actual Dart decks."""

from pathlib import Path
import shutil
import tempfile
import unittest

from .catalog import list_decks, load_slides
from .notes import EditorError
from .server import Editor


ROOT = Path(__file__).resolve().parents[2]
STORY = "202608_risukun_super_tenkomori_car"
LT = "20260919_flutterkaigi_mini_lt"
SURVEY = "20260919_flutterkaigi_mini_ed"
REASONS = "202609_technologychoice_reasons"


class SourceSaveTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.editor = Editor(self.root)

    def fixture(self, deck_id, *files):
        original = ROOT / "slides" / deck_id
        destination = self.root / "slides" / deck_id
        for filename in ("pubspec.yaml", "lib/main.dart", *files):
            target = destination / filename
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(original / filename, target)
        return self.editor.deck(deck_id)

    def published_notes(self, deck):
        return {s["id"]: s["note"] for s in self.editor.describe(deck)["slides"]}

    def save(self, deck, route, text, original):
        return self.editor.save(deck, route, {"text": text, "revision": original["revision"]})

    def test_story_literal_round_trip_changes_only_selected_source_span(self):
        deck = self.fixture(STORY, "lib/speaker_notes.dart")
        route = "/01-title"
        before = next(s.note for s in load_slides(deck) if s.route == route)
        self.assertEqual(before.path, deck.path / "lib/speaker_notes.dart")
        note = self.published_notes(deck)[route]
        self.assertTrue(note["writable"])
        text = "日本語の注釈 🐿️\n\n''' と \"\"\"、$料金と ${式}、パス C:\\tmp\n"
        result = self.save(deck, route, text, note)
        self.assertEqual(result["text"], text)
        self.assertNotEqual(result["revision"], note["revision"])
        after = next(s.note for s in load_slides(deck) if s.route == route)
        self.assertEqual(after.text, text)
        self.assertTrue(before.source[:before.tokens[0].start] == after.source[:after.tokens[0].start])
        self.assertTrue(before.source[before.tokens[-1].end:] == after.source[after.tokens[-1].end:])

    def test_rejects_stale_revision_after_another_save_to_same_note(self):
        deck = self.fixture(STORY, "lib/speaker_notes.dart")
        route = "/01-title"
        original = self.published_notes(deck)[route]
        self.save(deck, route, "先に保存した本文", original)
        with self.assertRaises(EditorError) as stale:
            self.save(deck, route, "古い画面の本文", original)
        self.assertEqual(stale.exception.status, 409)
        self.assertEqual(self.published_notes(deck)[route]["text"], "先に保存した本文")

    def test_saves_to_different_notes_in_same_file_keep_both_edits(self):
        deck = self.fixture(STORY, "lib/speaker_notes.dart")
        first, second = "/01-title", "/01a-race-announcement"
        initial = self.published_notes(deck)
        earlier = self.save(deck, first, "最初に編集したノート", initial[first])
        later = self.save(deck, second, "同じファイルにある次のノート", initial[second])
        saved = self.published_notes(deck)
        self.assertEqual(saved[first], earlier)
        self.assertEqual(saved[second], later)
        self.assertNotEqual(initial[second]["revision"], later["revision"])

    def test_lt_updates_manuscript_and_generated_literal(self):
        deck = self.fixture(LT, "lib/pages.dart", "lib/speaker_notes.dart", "SCRIPT.md")
        route = "/title"
        note = self.published_notes(deck)[route]
        self.assertTrue(note["writable"])
        script = deck.path / "SCRIPT.md"
        before = script.read_text(encoding="utf-8")
        self.assertEqual(before.count(note["text"]), 1)
        text = '新しい原稿\n\n「引用」と $金額、ダブルクォート " をテスト。'
        self.save(deck, route, text, note)
        self.assertTrue(script.read_text(encoding="utf-8") == before.replace(note["text"], text, 1))
        generated = next(s.note for s in load_slides(deck) if s.route == route)
        self.assertEqual(generated.path, deck.path / "lib/speaker_notes.dart")
        # sync_notes.dart terminates every generated page's note with a newline.
        self.assertEqual(generated.text, text + "\n")
        reloaded = self.published_notes(deck)[route]
        self.assertTrue(reloaded["writable"])
        self.assertEqual(reloaded["text"], text)

    def test_lt_rejects_marker_that_would_truncate_next_regeneration(self):
        deck = self.fixture(LT, "lib/pages.dart", "lib/speaker_notes.dart", "SCRIPT.md")
        note = self.published_notes(deck)["/title"]
        with self.assertRaises(EditorError) as refused:
            self.save(deck, "/title", "本文の途中で **話す** を使う", note)
        self.assertEqual(refused.exception.status, 422)
        self.assertTrue(self.published_notes(deck)["/title"] == note)

    def test_survey_retains_constant_reference_when_url_remains(self):
        deck = self.fixture(SURVEY)
        route = "/survey"
        original = next(s.note for s in load_slides(deck) if s.route == route)
        url = original.references["surveyUrl"]
        text = "ご回答はこちら\n" + url + "\n文例 ${unknown}"
        self.save(deck, route, text, self.published_notes(deck)[route])
        saved = next(s.note for s in load_slides(deck) if s.route == route)
        self.assertEqual(saved.text, text)
        self.assertEqual(saved.references, {"surveyUrl": url})
        self.assertFalse(any(url in token.text for token in saved.tokens))

    def test_inline_note_can_be_cleared_and_restored_without_losing_citations(self):
        deck = self.fixture(REASONS, "lib/pages.dart", "SCRIPT.md")
        route = "/references"
        script = deck.path / "SCRIPT.md"
        original_script = script.read_bytes()
        original = self.published_notes(deck)[route]
        blank = self.save(deck, route, "", original)
        self.assertTrue(blank["writable"])
        self.assertEqual(blank["text"], "")
        restored = self.save(deck, route, original["text"], blank)
        self.assertEqual(restored["text"], original["text"])
        self.assertEqual(script.read_bytes(), original_script)

    def test_actual_catalog_lists_story_lt_and_survey_decks(self):
        deck_ids = {deck.id for deck in list_decks(ROOT)}
        self.assertTrue({STORY, LT, SURVEY}.issubset(deck_ids))


if __name__ == "__main__":
    unittest.main()
