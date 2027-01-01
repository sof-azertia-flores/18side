import io
import sys
import tempfile
import time
from pathlib import Path
from unittest import TestCase, main
from unittest.mock import patch
from zipfile import ZipFile

import clock
from supervise import supervise


class Deadline(TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        fp = io.BytesIO()
        with ZipFile(fp, "w") as z:
            z.writestr("bot.cpp", "void act(){}")
            z.writestr("bot.wasm", b"\0asm\1\0\0\0")
        self.data = fp.getvalue()

    def test_boundary(self):
        clock.start(self.root)
        with self.assertRaises(FileExistsError):
            clock.start(self.root)
        end = clock.deadline(self.root)
        self.assertEqual(end - int((self.root / "start").read_text()), 5400 * 10**9)
        with patch("time.time_ns", return_value=end - 1):
            clock.accept(self.root, self.data)
        with patch("time.time_ns", return_value=end):
            with self.assertRaises(ValueError):
                clock.accept(self.root, self.data)
            self.assertTrue(clock.status(self.root)["closed"])
        self.assertEqual(len(list(self.root.glob("entry-*"))), 1)

    def test_runner(self):
        sub = self.root / "entry.zip"
        cmd = [
            sys.executable,
            "-c",
            f"from pathlib import Path;Path({str(sub)!r}).write_bytes({self.data!r})",
        ]
        self.assertTrue(supervise(self.root, sub, cmd)["selected"])

    def test_stop(self):
        t = time.monotonic()
        with patch.object(clock, "DURATION", 0.3):
            result = supervise(
                self.root,
                self.root / "absent",
                [sys.executable, "-c", "import time;time.sleep(20)"],
            )
        self.assertLess(time.monotonic() - t, 3)
        self.assertIsNone(result["selected"])
        self.assertLess(result["launcher_exit"], 0)


if __name__ == "__main__":
    main()
