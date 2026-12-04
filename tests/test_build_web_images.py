"""Test conversion of newly added photos and colliding source names."""

import importlib.util
from pathlib import Path
import tempfile
import unittest

from PIL import Image

spec = importlib.util.spec_from_file_location("build_web_images", Path("scripts/build_web_images.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class WebImageTests(unittest.TestCase):
    def test_build_contains_a_small_webp_for_each_source_photo(self):
        for source in Path("images").rglob("*"):
            if not source.is_file() or source.suffix.lower() not in module.EXTENSIONS:
                continue
            relative = source.relative_to("images")
            if relative.parts[0] == "web":
                continue
            result = Path("_site/images/web") / (str(relative) + ".webp")
            with self.subTest(source=source):
                self.assertLessEqual(result.stat().st_size, module.MAX_BYTES)
                with Image.open(result) as image:
                    self.assertEqual(image.format, "WEBP")
                    self.assertLessEqual(image.width, 1600)

    def test_new_photos_are_converted_without_changing_originals(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            images = root / "source" / "images"
            images.mkdir(parents=True)
            original = images / "new photo.png"
            Image.effect_noise((2200, 1100), 100).convert("RGB").save(original)
            other = images / "new photo.webp"
            Image.new("RGB", (20, 10), "red").save(other, format="PNG")
            before = {path: path.read_bytes() for path in (original, other)}
            module.build_images(root / "source", root / "site")
            for path, content in before.items():
                self.assertEqual(path.read_bytes(), content)
                result = root / "site" / "images" / "web" / (path.name + ".webp")
                self.assertLessEqual(result.stat().st_size, module.MAX_BYTES)
                with Image.open(result) as image:
                    self.assertEqual(image.format, "WEBP")
                    self.assertLessEqual(image.width, 1600)
                    self.assertAlmostEqual(image.width / image.height, 2, delta=0.01)


if __name__ == "__main__":
    unittest.main()
