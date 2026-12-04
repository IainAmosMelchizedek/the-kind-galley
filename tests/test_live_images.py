"""Exercise production image verification without network access."""

import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import unquote

spec = importlib.util.spec_from_file_location("verify_live_images", Path("scripts/verify_live_images.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class Response:
    def __init__(self, content, content_type):
        self.content = content
        self.status = 200
        self.headers = self
        self.content_type = content_type

    def get_content_type(self):
        return self.content_type

    def read(self):
        return self.content

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


class LiveImageTests(unittest.TestCase):
    def test_header_logo_is_not_treated_as_a_recipe_image(self):
        document = module.RecipeData()
        document.feed(
            '<header class="site-header"><img src="/assets/logo/logo.svg"></header>'
            '<main><img src="/images/recipe.png"></main>'
        )
        self.assertEqual(document.images, ["/images/recipe.png"])

    def test_build_discovers_all_displayed_and_structured_data_images(self):
        urls = module.image_urls()
        self.assertGreaterEqual(len(urls), 14)
        for name in ("cover.png",
                     "Vegetable Stew with Dill.png",
                     "portrait.png",
                     "roasted-sweet-potato-mushroom-goat-cheese-quiche.png",
                     "smoky-butternut-squash-soup.png",
                     "zucchini-mushroom-feta-quiche.png",
                     "Steaming Golden Lentil Soup with Ginger.png"):
            self.assertIn(f"{module.ORIGIN}{module.BASE_PATH}images/{name.replace(' ', '%20')}", urls)
            self.assertIn(f"{module.ORIGIN}{module.BASE_PATH}images/web/{name.replace(' ', '%20')}.webp", urls)

    def test_verify_requires_original_bytes_and_correct_content_type(self):
        for url in (module.image_urls()[0], next(u for u in module.image_urls() if "/images/web/" in u)):
            content = (module.SITE / unquote(url.split(module.BASE_PATH, 1)[1])).read_bytes()
            expected_type = "image/webp" if url.endswith(".webp") else "image/png"
            with patch.object(module, "urlopen", return_value=Response(content, expected_type)):
                module.verify_image(url)
            for body, content_type in ((b"incorrect", expected_type), (content, "text/plain")):
                with self.subTest(url=url, content_type=content_type, correct_bytes=body == content), \
                     patch.object(module, "urlopen", return_value=Response(body, content_type)), \
                     patch.object(module.time, "sleep"):
                    with self.assertRaisesRegex(RuntimeError, "Live image verification failed"):
                        module.verify_image(url)
            response = Response(content, expected_type)
            response.status = 404
            with patch.object(module, "urlopen", return_value=response), patch.object(module.time, "sleep"):
                with self.assertRaisesRegex(RuntimeError, "HTTP 404"):
                    module.verify_image(url)

    def test_displayed_photo_must_be_a_small_existing_webp(self):
        with tempfile.TemporaryDirectory() as directory:
            site = Path(directory)
            (site / "sitemap.xml").write_text(
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                f'<url><loc>{module.ORIGIN}{module.BASE_PATH}</loc></url></urlset>')
            page = site / "index.html"
            image = site / "images/web/photo.png.webp"
            image.parent.mkdir(parents=True)
            with patch.object(module, "SITE", site):
                page.write_text(f'<img src="{module.BASE_PATH}images/photo.png">')
                with self.assertRaisesRegex(ValueError, "not a local WebP"):
                    module.image_urls()
                page.write_text(f'<img src="{module.BASE_PATH}images/web/photo.png.webp">')
                with self.assertRaises(FileNotFoundError):
                    module.image_urls()
                image.write_bytes(b"x" * (module.MAX_DISPLAY_BYTES + 1))
                with self.assertRaisesRegex(ValueError, "exceeds"):
                    module.image_urls()


if __name__ == "__main__":
    unittest.main()
