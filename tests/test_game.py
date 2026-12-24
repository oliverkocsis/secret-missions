from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
import os
from pathlib import Path
import random
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import config
import game
import generator
import main
import prompts
import storage
import ui
import validation


def pool(n):
    return {level: [f"{level} task {i}!" for i in range(n)] for level in validation.LEVELS}


def state():
    return game.create(2, "Dutch", "test", "C1", pool(2), 123)


class GameTests(unittest.TestCase):
    def test_counts_and_random_allocations(self):
        for n in range(2, config.MAX_PLAYERS + 1):
            data = game.create(n, "", "test", "C1", pool(n), 123)
            self.assertEqual(data["generation"]["reasoning_effort"], "medium")
            self.assertEqual(data["schema_version"], 3)
            self.assertEqual(sum(map(len, data["missions"].values())), 3*n)
            rand = random.Random(n)
            for i in range(n):
                data = game.register(data, str(i), rand)
                game.validate(data, 123)
            self.assertEqual(len(data["players"]), n)
            self.assertEqual(len({mid for p in data["players"] for mid in p["missions"].values()}), 3*n)
            self.assertEqual({m["id"] for items in data["missions"].values() for m in items},
                             {mid for p in data["players"] for mid in p["missions"].values()})
            with self.assertRaises(ValueError):
                game.register(data, "extra")
        for n in [True, 1, 21, 2.0, "4"]:
            with self.assertRaises(ValueError):
                validation.count(n)

    def test_names_and_lookup(self):
        data = game.register(state(), "  Árvíz  ")
        player = data["players"][0]
        self.assertEqual(player["name"], "Árvíz")
        self.assertIs(game.lookup(data, "A\u0301RVÍZ"), player)
        self.assertIsNone(game.lookup(data, "unknown"))
        for bad in [" ", "/QUIT", "／ｑｕｉｔ", "\tAnna", "Alice\x1b", "ÁRVÍZ", "a\u202eb"]:
            with self.assertRaises(ValueError):
                game.register(data, bad)
        self.assertEqual(data["players"], [player])

    def test_malformed_saves(self):
        full = game.register(game.register(state(), "Anna"), "Béla")
        for key, value in [
            ("schema_version", True), ("player_count", 3), ("language", "\0"),
            ("generation", {}), ("missions.easy", []), ("players.1.name", "anna"),
            ("players.1.missions.easy", full["players"][0]["missions"]["easy"]),
            ("players.1.missions.easy", "H01"), ("players.0.missions.hard", None),
            ("missions.hard.0.id", "E01"), ("missions.medium.1.text", "easy TASK 0"),
            ("missions.easy.1", None), ("players.0.missions", {"easy": "E01"}),
        ]:
            data = deepcopy(full)
            target = data
            *fields, field = key.split(".")
            for part in fields:
                target = target[int(part) if part.isdigit() else part]
            target[int(field) if field.isdigit() else field] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                game.validate(data, 123)

    def test_bad_pools(self):
        for item in [" ", 3, "a\r", "x\x9b", "EAsY- TＡSK… 0", "MEDIUM TASK 1", "x"*501]:
            bad = pool(2)
            bad["easy"][1] = item
            with self.assertRaises(ValueError):
                validation.validate_pool(bad, 2)
        for obj in [[], {}, pool(3), pool(4), dict(pool(2), extra=[]), dict(pool(2), hard="abcd")]:
            with self.assertRaises(ValueError):
                validation.validate_pool(obj, 2)


class GenerationTests(unittest.TestCase):
    def test_templates(self):
        target = 'Spanish (Mexico) "Hé" {players} \\'
        for version in prompts.TEMPLATES:
            prompt = prompts.render(version, 4, target)
            self.assertIn(json.dumps(target, ensure_ascii=False), prompt)
            self.assertIn("review the missions in English first", prompt)
            self.assertIn("return the English missions unchanged", prompt)
            self.assertIn("exactly 4", prompt)
            if version != "A1":
                self.assertIn("12 total", prompt)
            self.assertNotIn("{count}", prompt)
        for bad in ["a"*101, "x\ny", "\tz"]:
            with self.assertRaises(ValueError):
                validation.language(bad)
        self.assertEqual(validation.language("  "), "Hungarian")

    @patch("generator.subprocess.run")
    def test_private_invocation_and_retry(self, run):
        paths = []

        def fake(cmd, **kwargs):
            path = Path(cmd[cmd.index("--output-last-message")+1])
            paths.append(path)
            self.assertEqual(path.parent, Path(kwargs["cwd"]))
            self.assertTrue(kwargs["capture_output"])
            self.assertFalse(kwargs["shell"])
            self.assertEqual(kwargs["encoding"], "utf-8")
            self.assertEqual(kwargs["timeout"], 33)
            self.assertEqual(cmd[-1], "-")
            self.assertIn("read-only", cmd)
            self.assertIn('model_reasoning_effort="medium"', cmd)
            self.assertIn("the-model", cmd)
            self.assertNotIn("Magyar", cmd)
            self.assertIn('"Magyar"', kwargs["input"])
            if len(paths) == 1:
                path.write_text('{"easy":[], "easy":[]}')
            elif len(paths) == 2:
                path.write_text(json.dumps(pool(4)))
            else:
                self.assertIn("incorrect mission count", kwargs["input"])
                path.write_text(json.dumps(pool(2)))
            return subprocess.CompletedProcess(cmd, 0, "ignored", "ignored")
        run.side_effect = fake
        trace = []
        self.assertEqual(generator.generate(2, " Magyar ", "the-model", "B1",
                                            timeout=33, trace=trace), pool(2))
        self.assertEqual(len(set(paths)), 3)
        self.assertFalse(any(path.parent.exists() for path in paths))
        self.assertEqual(trace[0]["error"], "invalid JSON")

    @patch("generator.subprocess.run")
    def test_failed_calls(self, run):
        for result in [FileNotFoundError(), subprocess.TimeoutExpired("codex", 1),
                       subprocess.CompletedProcess([], 1, "secret", "secret"),
                       subprocess.CompletedProcess([], 0, json.dumps(pool(2)), "")]:
            run.reset_mock()
            run.side_effect = [result]*3
            with self.assertRaises(generator.GenerationError) as err:
                generator.generate(2, "", "m", "A1")
            self.assertNotIn("secret", str(err.exception))
            self.assertEqual(run.call_count, 3)

    @patch("generator.subprocess.run")
    def test_preflight(self, run):
        run.side_effect = FileNotFoundError
        with self.assertRaisesRegex(generator.GenerationError, "installed"):
            generator.preflight()
        run.side_effect = [subprocess.CompletedProcess([], 0, "--ephemeral --skip-git-repo-check "
                           "--sandbox --color --model --output-schema --output-last-message --json"),
                           subprocess.CompletedProcess([], 1)]
        with self.assertRaisesRegex(generator.GenerationError, "login"):
            generator.preflight()


class SessionTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.games = Path(folder.name) / "games"
        self.enterContext(patch.object(config, "GAMES", self.games))
        self.enterContext(patch.object(main, "terminal_ready", return_value=True))
        self.preflight = self.enterContext(patch.object(generator, "preflight"))
        self.generate = self.enterContext(patch.object(generator, "generate", side_effect=lambda n,*a: pool(n)))

    def session(self, args, responses, expected=0):
        stream = StringIO()
        with patch("sys.argv", ["main.py", *args]), patch("builtins.input", side_effect=responses), redirect_stdout(stream):
            self.assertEqual(main.main(), expected)
        self.assertIn("\033[2J\033[3J\033[H", stream.getvalue())
        return stream.getvalue()

    def test_restart_registration_lookup_and_privacy(self):
        for n in (2, 4, 8):
            args = ["--new"] if n == 2 else ["--new", "--language", " Dutch "]
            output = self.session(args, ([""] if n == 2 else []) + ["bad", "1", "21", str(n)]
                                  + ["", "Anna", "", "anna", "", "", "ANNA", "n", KeyboardInterrupt], 130)
            timestamp = storage.saved_ids()[0]
            path = self.games / f"{timestamp}.json"
            initial = json.loads(path.read_text())
            self.assertEqual(initial["language"], "Hungarian" if n == 2 else "Dutch")
            self.assertEqual(len(initial["players"]), 1)
            strings = ui.messages(initial["language"])
            self.assertEqual(output.count(strings["title"].format(name="Anna")), 2)
            self.session(["--resume", str(timestamp)], [v for i in range(1, n)
                         for v in (f"Player{i}", "")] + ["/quit"])
            saved = path.read_bytes()
            full = json.loads(saved)
            self.assertEqual(full["players"][:1], initial["players"])
            self.assertEqual(len(full["players"]), n)
            output = self.session([], ["English", str(timestamp), "unknown", "anna", "", "Anna", "", "/quit"])
            self.assertIn(strings["unknown"], output)
            self.assertIn(strings["roster"] + " · Anna · Player1", output)
            for level in validation.LEVELS:
                for m in full["missions"][level]:
                    expected = 2 if m["id"] in full["players"][0]["missions"].values() else 0
                    self.assertEqual(output.count(m["text"]), expected)
            self.assertEqual(path.read_bytes(), saved)
        self.assertEqual(self.generate.call_count, 3)
        self.assertEqual(self.preflight.call_count, 3)
        self.assertEqual(len(list(self.games.iterdir())), 3)

    def test_invalid_file(self):
        self.games.mkdir()
        path = self.games / "123.json"
        path.write_text("hidden data")
        output = self.session(["--resume", "123"], [], 1)
        self.assertNotIn("hidden", output)
        self.assertEqual(path.read_text(), "hidden data")
        self.generate.assert_not_called()

    def test_interrupted_write_before_reveal(self):
        with storage.new(2, "", "m", "A1", pool(2)) as (path, data):
            with self.assertRaises(storage.InUse), storage.resume(data["game_id"]):
                self.fail()
        with patch("os.replace", side_effect=OSError("private")):
            output = self.session(["--resume", path.stem], ["Anna"], 1)
        self.assertNotIn("Your secret", output)
        self.assertEqual(list(self.games.iterdir()), [path])
        self.assertEqual(json.loads(path.read_text()), data)
        if os.name != "nt":
            self.assertEqual(path.stat().st_mode & 0o077, 0)

    @patch("time.time_ns", return_value=123000000)
    def test_collision(self, clock):
        for expected in [123, 124]:
            with storage.new(2, "", "m", "A1", pool(2)) as (path, data):
                self.assertEqual(data["game_id"], expected)
        self.assertEqual(storage.saved_ids(), [124, 123])

    def test_generation_failure_and_language_correction(self):
        self.generate.side_effect = generator.GenerationError("timeout")
        self.session([], ["", "2", ""])
        self.assertFalse(self.games.exists())
        self.generate.side_effect = [generator.GenerationError("unrecognized language"), pool(2)]
        self.session([], ["??", "x"*101, " Magyar ", "2", "1", "/quit"])
        self.assertEqual(self.generate.call_args.args[1], "Hungarian")


class EdgeCases(unittest.TestCase):
    def test_bad_language_response(self):
        with patch.object(generator, "attempt", return_value=dict.fromkeys(validation.LEVELS, [])) as call:
            with self.assertRaisesRegex(generator.GenerationError, "unrecognized language"):
                generator.generate(2, "???", "test", "C1")
            call.assert_called_once()

    def test_eventual_failure_is_traced(self):
        attempts = []
        bad = pool(2)
        bad["medium"][0] = bad["hard"][0]
        with patch.object(generator, "attempt", side_effect=[bad, {}, bad]):
            with self.assertRaises(generator.GenerationError):
                generator.generate(2, "English", "test", "C1", trace=attempts)
        self.assertEqual(len(attempts), 3)
        self.assertIn("duplicate", attempts[-1]["error"])
        self.assertTrue(all("seconds" in a for a in attempts))

    def test_reject_noninteractive(self):
        with patch("sys.argv", ["main.py"]), patch("sys.stdin.isatty", return_value=False), \
                patch("sys.stderr", new_callable=StringIO) as error, patch("main.start") as start:
            self.assertEqual(main.main(), 1)
            self.assertIn("interactive terminal", error.getvalue())
            start.assert_not_called()

    def test_review_scores_and_flags(self):
        import report
        scores = dict.fromkeys(report.WEIGHTS, 5)
        scores["playability"] = 1
        flags = {k: [] for k in report.FLAGS}
        review = dict(scores=scores, flags=flags)
        self.assertEqual(report.quality(review, 2), 4)
        flags["unsafe"].append("M3")
        with self.assertRaises(ValueError):
            report.quality(review, 2)

    def test_selected_configuration(self):
        self.assertIn(config.PROMPT_VERSION, prompts.TEMPLATES)
        self.assertTrue(config.MODEL)
        self.assertEqual(config.EFFORT, "medium")
        self.assertEqual(config.generation_timeout(8), config.TIMEOUT)
        self.assertGreater(config.generation_timeout(20), config.TIMEOUT)
