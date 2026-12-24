"""Drive real line input and output through a POSIX pseudo-terminal."""
import os
from pathlib import Path
import select
import subprocess
import sys
import tempfile
import unittest

import config
import game
import storage
from tests.test_game import pool

CLEAR = b"\x1b[2J\x1b[3J\x1b[H"


@unittest.skipIf(os.name == "nt", "requires a POSIX pseudo-terminal")
class TerminalTests(unittest.TestCase):
    def test_pass_and_quit(self):
        import pty
        with tempfile.TemporaryDirectory() as folder:
            state = game.create(2, "English", "test", "test", pool(2), 123)
            storage.save(Path(folder) / "123.json", state)
            master, slave = pty.openpty()
            self.addCleanup(os.close, master)
            self.addCleanup(os.close, slave)
            command = [
                sys.executable, "-c",
                "import config, main, sys; config.GAMES=config.Path(sys.argv.pop()); sys.exit(main.main())",
                "--resume", "123", folder,
            ]
            with subprocess.Popen(command, cwd=config.ROOT, stdin=slave, stdout=slave, stderr=slave,
                                  env={**os.environ, "TERM": "xterm-256color"}) as process:
                try:
                    def until(marker):
                        output = b""
                        while marker not in output:
                            self.assertTrue(select.select([master], [], [], 5)[0])
                            output += os.read(master, 8192)
                        return output
                    until(b"Enter your name:")
                    os.write(master, b"Alice\n")
                    reveal = until(b"accept all permanently")
                    self.assertIn(CLEAR + b"Your secret missions, Alice", reveal)
                    self.assertIn(b"HARD (3 points)", reveal)
                    os.write(master, b"\n")
                    hidden = until(b"Enter your name:")
                    self.assertIn(CLEAR + b"Players", hidden)
                    self.assertIn(b"Player 2 of 2", hidden)
                    self.assertIn(b"Alice", hidden)
                    self.assertNotIn(b"task", hidden)
                    os.write(master, b"/quit\n")
                    self.assertEqual(process.wait(timeout=5), 0)
                    self.assertTrue(until(CLEAR).endswith(CLEAR))
                finally:
                    if process.poll() is None:
                        process.kill()
