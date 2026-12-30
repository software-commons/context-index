"""Exercise the offline reader builder using the installed pinned distribution."""
from importlib.metadata import distribution
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from kit import GENERATED, INFO, READER_WHEEL, SOURCES, read_wheel
from validate import ENGINE


class ReaderBuildTests(unittest.TestCase):
    def test_archive_variation_preserves_payload(self):
        # Repack installed wheel members only, excluding installer-added files.
        reader = distribution("software-commons-engine")
        self.assertEqual(reader.version, "1.1.1")
        files = {str(item): item for item in reader.files}
        members = sorted(SOURCES | GENERATED)
        records = []
        for name in members:
            item = files[name]
            records.append(f"{name},{item.hash.mode}={item.hash.value},{item.size}")
        records.append(f"{INFO}RECORD,,")
        variants = []
        with tempfile.TemporaryDirectory() as folder:
            wheel = Path(folder) / READER_WHEEL
            for compression in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                with zipfile.ZipFile(wheel, "w", compression=compression) as archive:
                    for name in members:
                        archive.writestr(name, reader.locate_file(name).read_bytes())
                    archive.writestr(INFO + "RECORD", "\n".join(records) + "\n")
                payload = read_wheel(wheel, ENGINE)
                self.assertEqual(payload, wheel.read_bytes())
                variants.append(payload)
        self.assertNotEqual(*variants)

    def test_source_pin_must_move_with_build_manifest(self):
        with self.assertRaisesRegex(ValueError, "revision"):
            read_wheel(Path(READER_WHEEL), "unselected")
