from copy import deepcopy
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
from string import Formatter
import tempfile
import unittest
from unittest.mock import patch

import config
import game
import generator
import main
import novelty
import storage
from tests.test_game import pool
import ui
import validation


def trial():
    state = game.create(2, "English", "saved-model", "C1", pool(2), 123)
    return game.register(game.register(state, "Alice"), "Björn")


def response(**slots):
    return {level: [slots[level]] if level in slots else [] for level in validation.LEVELS}


class ReviewTests(unittest.TestCase):
    def test_batch_keeps_others_and_tiers(self):
        original = trial()
        snapshot = deepcopy(original)
        revised = game.review(original, "alice", {"easy": "Say hello", "hard": "Find a common interest"})
        game.validate(revised, 123)
        self.assertEqual(original, snapshot)
        self.assertEqual(revised["players"][1], original["players"][1])
        self.assertEqual(revised["missions"]["medium"], original["missions"]["medium"])
        first = original["players"][0]["missions"]
        after = revised["players"][0]["missions"]
        self.assertEqual(first["medium"], after["medium"])
        self.assertEqual({m["id"] for m in revised["rejected"]}, {first["hard"], first["easy"]})
        for level in ("easy", "hard"):
            self.assertNotEqual(first[level], after[level])
            self.assertIn(after[level], [m["id"] for m in revised["missions"][level]])
        accepted = game.review(revised, "Alice")
        self.assertTrue(accepted["players"][0]["accepted"])
        with self.assertRaises(ValueError):
            game.review(accepted, "Alice", {"easy": "Another"})

    @patch("generator.attempt")
    def test_model_privacy_and_history(self, attempt):
        state = trial()
        state = game.review(state, "Alice", {"easy": "Never repeat this objective"})
        state = game.review(state, "Alice", {"easy": "Think of a word"})
        attempt.side_effect = [response(easy="NEVER repeat THIS objective!!"),
                               response(easy="Think of a word."),
                               response(easy="Give someone a compliment")]
        self.assertEqual(generator.replacements(state, {"easy": "harder"}),
                         {"easy": "Give someone a compliment"})
        self.assertEqual(attempt.call_count, 3)
        for call in attempt.call_args_list:
            prompt, model = call.args[:2]
            self.assertEqual(model, "saved-model")
            self.assertIn("easy: exactly 1 mission, harder", prompt)
            self.assertIn("English first", prompt)
            for private in ("Alice", "Björn", "Never repeat", "Think of a word", "task 0"):
                self.assertNotIn(private, prompt)

    def test_similar_mechanics_across_languages(self):
        pairs = [
            ("Finish my sentence", "Get another player to complete your sentence"),
            ("Érd el, hogy valaki befejezze a mondatodat.", "Kezdj egy mondatot, a társad folytassa."),
            ("Amène l’autre à terminer une phrase.", "Arrête-toi avant le dernier mot d’une phrase pour que l’autre la termine."),
            ("Lass jemanden einen Fehler berichtigen.", "Erzähl ein Märchen mit einem Fehler, den jemand verbessert."),
            ("Laat iemand je zin afmaken", "Laat de ander een zin voltooien"),
            ("Get someone to say the word blue", "Get someone to say the word red"),
        ]
        for old, new in pairs:
            with self.subTest(new=new):
                self.assertEqual(novelty.distinct_replacements(response(easy=new), {"easy"}, {old}), {})

    @patch("generator.attempt")
    def test_retry_only_duplicate_slot(self, attempt):
        attempt.side_effect = [
            response(easy="Give a compliment", hard="MEDIUM task 0"),
            response(hard="Start a conversation and bring it back later"),
        ]
        changes = {"easy": "harder", "hard": "easier"}
        result = generator.replacements(trial(), changes)
        self.assertEqual(result, {"easy": "Give a compliment", "hard": "Start a conversation and bring it back later"})
        first, retry = (call.args[0] for call in attempt.call_args_list)
        self.assertIn("easy: exactly 1 mission, harder", first)
        self.assertIn("easy: empty array", retry)
        for prompt in (first, retry):
            self.assertIn("medium: empty array", prompt)
            self.assertIn("hard: exactly 1 mission, easier", prompt)

    def test_no_spare_replacements(self):
        for bad in (response(), response(easy="One", hard="Two"),
                    dict(response(), easy=["One", "Two"])):
            with self.assertRaises(ValueError):
                novelty.distinct_replacements(bad, {"easy"}, set())

    def test_invalid_history(self):
        state = game.review(trial(), "Alice", {"easy": "New objective"})
        for key, value in [("id", "H01"), ("text", "NEW objective!"), ("text", "bad\r")]:
            bad = deepcopy(state)
            bad["rejected"][0][key] = value
            with self.assertRaises(ValueError):
                game.validate(bad, 123)
        state["players"][0]["accepted"] = 1
        with self.assertRaises(ValueError):
            game.validate(state, 123)

    def test_legacy_migration(self):
        state = trial()
        state["schema_version"] = 2
        state["generation"]["reasoning_effort"] = "high"
        for level, items in state["missions"].items():
            items.extend({"id": f"{level}{i}", "text": f"{level} old {i}"} for i in [3, 4])
        original = deepcopy(state)
        self.assertEqual(game.validate(state, 123), original)
        updated = game.review(state, "Alice", {"easy": "Say hello"})
        self.assertEqual(game.validate(updated, 123)["generation"], original["generation"])
        with self.assertRaises(ValueError):
            game.validate(dict(state, schema_version=3), 123)
        state["schema_version"] = 1
        state.pop("rejected")
        for player in state["players"]:
            player.pop("accepted")
        self.assertEqual(game.validate(state, 123), original)
        self.assertEqual(state["schema_version"], 1)
        state["language"] = "Spanish (Mexico)"
        self.assertEqual(game.validate(state, 123)["language"], "Spanish (Mexico)")
        self.assertEqual(ui.messages(state["language"]), ui.messages("English"))

    def test_translation_coverage(self):
        for key, values in ui.MESSAGES.items():
            self.assertEqual(len(values), len(config.LANGUAGES), key)
            fields = [{field for _, field, _, _ in Formatter().parse(v) if field} for v in values]
            self.assertTrue(all(v and f == fields[0] for v, f in zip(values, fields)), key)
        for i, (name, label) in enumerate(config.LANGUAGES.items(), 1):
            self.assertEqual(validation.selection(str(i)), name)
            self.assertEqual(validation.selection(label.lower()), name)
            self.assertEqual(validation.selection(name.upper()), name)
        self.assertEqual(validation.selection(""), "Hungarian")
        with self.assertRaises(ValueError):
            validation.selection("Spanish")


class ConsoleTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "123.json"
        self.enterContext(patch.object(config, "GAMES", self.path.parent))
        self.enterContext(patch.object(main, "terminal_ready", return_value=True))
        self.enterContext(patch.object(generator, "preflight"))
        self.replace = self.enterContext(patch.object(generator, "replacements"))
        storage.save(self.path, trial())

    def session(self, inputs, exit_code=0, args=("--resume", "123")):
        stream = io.StringIO()
        replies = iter(inputs)

        def reply(prompt):
            print(prompt)
            value = next(replies)
            if isinstance(value, BaseException):
                raise value
            return value
        with patch("sys.argv", ["main.py", *args]), patch("builtins.input", reply), redirect_stdout(stream):
            self.assertEqual(main.main(), exit_code)
        return stream.getvalue()

    def test_restart_review_and_read_only_lookup(self):
        self.replace.side_effect = [{"easy": "First change", "hard": "Second change"},
                                    {"hard": "Third change"}]
        out = self.session(["Alice", "4", "1, 3", "3", "1", KeyboardInterrupt()], 130)
        self.assertIn("First change", out)
        self.assertEqual(self.replace.call_args.args[1], {"easy": "harder", "hard": "easier"})
        self.assertFalse(json.loads(self.path.read_text())["players"][0]["accepted"])
        out = self.session(["Alice", "3", "2", "", "/quit"])
        self.assertIn("Third change", out)
        saved = self.path.read_bytes()
        self.assertEqual(len(json.loads(saved)["rejected"]), 3)
        out = self.session(["Alice", "", "/quit"])
        self.assertNotIn("Second change", out)
        self.assertNotIn("accept all", out)
        self.assertIn("Third change", out)
        self.assertEqual(self.path.read_bytes(), saved)
        self.assertEqual(self.replace.call_count, 2)

    def test_failure_does_not_change_assignments(self):
        self.replace.side_effect = generator.GenerationError("sensitive diagnostic")
        before = self.path.read_bytes()
        out = self.session(["Alice", "1", "0", "2", "2", KeyboardInterrupt()], 130)
        self.assertIn("No missions changed", out)
        self.assertNotIn("sensitive diagnostic", out)
        self.replace.assert_called_once()
        self.assertEqual(self.path.read_bytes(), before)

    def test_replacement_save_failure_never_reveals(self):
        self.replace.return_value = {"hard": "Never printed"}
        before = self.path.read_bytes()
        with patch("os.replace", side_effect=OSError):
            out = self.session(["Alice", "3", "3"], 1)
        self.assertNotIn("Never printed", out)
        self.assertEqual(self.path.read_bytes(), before)

    def test_localized_menu_and_roster(self):
        for language in config.LANGUAGES:
            state = trial()
            state["language"] = language
            storage.save(self.path, state)
            strings = ui.messages(language)
            out = self.session([language, "123", "Alice", "", "/quit"], args=())
            for key in ("saved", "lookup", "roster", "name", "easy", "medium", "hard", "review", "private"):
                self.assertIn(strings[key], out)
            self.assertIn("Alice · Björn", out)
            menu = next(part for part in out.split("\033[H") if "Alice · Björn" in part)
            self.assertNotIn("task", menu)
