"""Public brand assets and negative conformance fixtures; no native authority."""
import importlib.util
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("native_app_icons", ROOT/"scripts/native_app_icons.py")
icons = importlib.util.module_from_spec(spec)
spec.loader.exec_module(icons)


class NativeIconTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.pack = Path(self.temp.name)/"pack"
        shutil.copytree(icons.REFERENCE,self.pack)

    def test_reference_matches_public_mark_and_all_slots(self):
        self.assertEqual((self.pack/"logo.png").read_bytes(),
                         (ROOT/".codex/skills/fcis-go/assets/fountain-coach-logo-transparent.png").read_bytes())
        self.assertEqual(icons.verify(self.pack),11)

    def test_tampered_asset_refused(self):
        p=self.pack/"PadIcons.xcassets/AppIcon.appiconset/AppIcon-1024.png"
        p.write_bytes(p.read_bytes()+b"tamper")
        with self.assertRaises(ValueError):
            icons.verify(self.pack)

    def test_wrong_size_even_with_new_digest_refused(self):
        p=self.pack/"PadIcons.xcassets/AppIcon.appiconset/AppIcon-1024.png"
        p.write_bytes((self.pack/"MacIcons.xcassets/AppIcon.appiconset/AppIcon-16@1x.png").read_bytes())
        icons.write_json(self.pack/"brand.json",icons.manifest(self.pack,"#ffffff"))
        with self.assertRaisesRegex(ValueError,"incorrect icon size"):
            icons.verify(self.pack)

    def test_alpha_even_with_new_digest_refused(self):
        p=self.pack/"PadIcons.xcassets/AppIcon.appiconset/AppIcon-1024.png"
        p.write_bytes((self.pack/"logo.png").read_bytes())
        icons.write_json(self.pack/"brand.json",icons.manifest(self.pack,"#ffffff"))
        with self.assertRaisesRegex(ValueError,"opaque"):
            icons.verify(self.pack)

    def test_extra_file_refused(self):
        (self.pack/"unexpected.txt").write_text("extra")
        with self.assertRaises(ValueError):
            icons.verify(self.pack)

    def test_missing_slot_refused(self):
        (self.pack/"MacIcons.xcassets/AppIcon.appiconset/AppIcon-32@2x.png").unlink()
        with self.assertRaises(ValueError):
            icons.verify(self.pack)

    def test_rebranding_does_not_overwrite_existing_pack(self):
        with self.assertRaisesRegex(ValueError,"new output directory"):
            icons.generate(self.pack/"logo.png",self.pack,"#ffffff")
