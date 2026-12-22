import importlib.util
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("pack", "scripts/empaquetar_hostinger_git.py")
pack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pack)


class PackageTest(unittest.TestCase):
    def setUp(self):
        self.workspace = tempfile.TemporaryDirectory()
        self.addCleanup(self.workspace.cleanup)
        self.root = Path(self.workspace.name)
        self.source = self.root / "source"
        self.source.mkdir()
        self.dest = self.root / "dest"
        for name in pack.REQUIRED:
            self.put(name, "test content")

    def put(self, name, text):
        path = self.source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_excludes_operational_files_and_reproducible(self):
        for name in (".gitignore", "docs/migration.md", "AGENTS.md", "CLAUDE.md", "scripts/secret.txt", "instagram/cola.json"):
            self.put(name, "outside publication")
        a = pack.prepare(self.source, self.dest, "b" * 40)
        b = pack.prepare(self.source, self.root / "other", "b" * 40)
        self.assertEqual(a, b)
        self.assertEqual(set(a["checks"]), set(pack.REQUIRED))
        self.assertEqual(a["files"], len(pack.REQUIRED))
        self.assertFalse((self.dest / "docs").exists())
        self.assertFalse((self.dest / ".gitignore").exists())

    def test_rejects_symlinks(self):
        (self.source / "escape.txt").symlink_to(self.source / "index.html")
        with self.assertRaisesRegex(ValueError, "enlace"):
            pack.prepare(self.source, self.dest, "b" * 40)

    def test_rejects_unexpected_php(self):
        self.put("unknown.php", "outside publication")
        with self.assertRaisesRegex(ValueError, "PHP"):
            pack.prepare(self.source, self.dest, "b" * 40)

    def test_requires_critical_files(self):
        (self.source / "en/index.html").unlink()
        with self.assertRaisesRegex(ValueError, "en/index.html"):
            pack.prepare(self.source, self.dest, "b" * 40)

    def test_refuses_hidden_files(self):
        self.put(".env", "outside publication")
        with self.assertRaisesRegex(ValueError, "oculto"):
            pack.prepare(self.source, self.dest, "b" * 40)


if __name__ == "__main__":
    unittest.main()
