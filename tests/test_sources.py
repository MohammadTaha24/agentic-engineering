from pathlib import Path
import hashlib
import tarfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "third_party"


class Sources(unittest.TestCase):
    def test_archives(self):
        notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text()
        self.assertEqual({p.name for p in VENDOR.glob("*.gz")},
                         {s+".tar.gz" for s in ("maestro","claude-model-orchestrator","superpowers")})
        for archive in VENDOR.glob("*.gz"):
            name = archive.name.split(".")[0]
            self.assertIn(hashlib.sha256(archive.read_bytes()).hexdigest(), notices)
            expected = {}
            for line in (VENDOR / (name+".tree")).read_text().splitlines():
                mode, digest, path = line.split("\t")
                expected[path] = (mode, digest)
            with tarfile.open(archive) as tar:
                prefix = tar.next().name
                self.assertIn(prefix[len(name)+1:], notices)
                for member in tar:
                    if member.isdir():
                        continue
                    path = member.name[len(prefix)+1:]
                    self.assertTrue(member.name.startswith(prefix+"/"))
                    self.assertNotIn("..", Path(path).parts)
                    if member.issym():
                        data, mode = member.linkname.encode(), "120000"
                    else:
                        self.assertTrue(member.isfile())
                        data = tar.extractfile(member).read()
                        mode = "100755" if member.mode & 0o111 else "100644"
                    self.assertEqual(expected.pop(path), (mode, hashlib.sha1(
                        b"blob %d\0" % len(data) + data).hexdigest()), path)
            self.assertFalse(expected)
        for name in ("maestro", "superpowers"):
            self.assertIn((VENDOR / (name+".LICENSE")).read_text().strip(), notices)
        self.assertIn("END OF TERMS AND CONDITIONS", (VENDOR/"Apache-2.0.txt").read_text())
        self.assertIn("CC BY-SA 4.0", notices)
