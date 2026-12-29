import base64
import gzip
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build_site


class PackedBytes(unittest.TestCase):
    def test_every_platform_packs_the_same_bytes(self):
        real, outputs = gzip.compress, set()
        for os_byte in (3, 10, 255):  # Linux, Windows, Python 3.13
            def compress(*args, **kwargs):
                raw = bytearray(real(*args, **kwargs))
                raw[9] = os_byte
                return bytes(raw)
            with mock.patch.object(build_site.gzip, "compress", compress):
                outputs.add(build_site.pack("Atlas ไทย"))
        self.assertEqual(len(outputs), 1)
        self.assertEqual(gzip.decompress(base64.b64decode(outputs.pop())).decode(), "Atlas ไทย")


if __name__ == "__main__":
    unittest.main()
