import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import haptics_gui as gui


class InstallerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.game = Path(tmp.name).resolve() / "Jogo á"
        self.enterContext(patch.object(gui, "DATA", self.game.parent / "private"))
        self.enterContext(patch.object(gui, "require_closed"))
        self.profile = gui.defaults()
        self.files = [b"a", b"b", b"c", b"MZ"]
        self.builder = self.enterContext(patch.object(gui, "build", return_value=self.files))
        gui.save(self.game / gui.RELATIVE, b"steam")
        gui.save(self.game / "PlagueProject.exe", b"steam")
        self.pt = self.game / gui.PAKS / "Thymesia_PTBR_999_P.pak"
        gui.save(self.pt, b"legendas")

    def test_fresh(self):
        gui.change(self.game, self.profile)
        self.assertEqual(gui.snapshot(self.game), self.files)
        gui.change(self.game, None, True)
        self.assertEqual(gui.snapshot(self.game), [None]*4)
        self.assertEqual(self.pt.read_bytes(), b"legendas")

    def test_update_and_restore(self):
        gui.save(self.game / gui.FILES[0], b"old")
        gui.change(self.game, self.profile)
        self.builder.return_value = [b"x"]*4
        gui.change(self.game, self.profile)
        gui.change(self.game, None, True)
        self.assertEqual(gui.snapshot(self.game), [b"old", None, None, None])

    def test_external_change(self):
        gui.change(self.game, self.profile)
        gui.save(self.game / gui.FILES[0], b"unknown")
        self.assertTrue(gui.inspect(self.game)["changed"])
        with self.assertRaises(ValueError):
            gui.change(self.game, None, True)

    def test_rollback(self):
        real = gui.save
        def fail(path, data):
            if path == self.game / gui.FILES[2]:
                raise OSError()
            real(path, data)
        with patch.object(gui, "save", fail), self.assertRaises(OSError):
            gui.change(self.game, self.profile)
        self.assertEqual(gui.snapshot(self.game), [None]*4)
        self.assertIsNone(gui.state(self.game))

    def test_missing_game(self):
        with self.assertRaises(FileNotFoundError):
            gui.change(self.game / 'missing', self.profile)

    def test_no_foreign_launcher(self):
        gui.save(self.game / gui.FILES[-1], b"unknown")
        with self.assertRaises(ValueError):
            gui.change(self.game, self.profile)
