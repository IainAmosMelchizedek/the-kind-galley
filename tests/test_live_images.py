"""Exercise production image verification without network access."""

import importlib.util
from pathlib import Path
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

    def test_build_discovers_all_recipe_and_profile_images(self):
        urls = module.image_urls()
        self.assertEqual(len(urls), 7)
        for name in ("cover.png",
                     "Vegetable Stew with Dill.png",
                     "portrait.png",
                     "roasted-sweet-potato-mushroom-goat-cheese-quiche.png",
                     "smoky-butternut-squash-soup.png",
                     "zucchini-mushroom-feta-quiche.png",
                     "Steaming Golden Lentil Soup with Ginger.png"):
            self.assertIn(f"{module.ORIGIN}{module.BASE_PATH}images/{name.replace(' ', '%20')}", urls)

    def test_verify_requires_original_bytes_and_correct_content_type(self):
        url = module.image_urls()[0]
        content = (module.SITE / unquote(url.split(module.BASE_PATH, 1)[1])).read_bytes()
        with patch.object(module, "urlopen", return_value=Response(content, "image/png")):
            module.verify_image(url)
        for body, content_type in ((b"incorrect", "image/png"), (content, "image/webp")):
            with self.subTest(content_type=content_type, correct_bytes=body == content), \
                 patch.object(module, "urlopen", return_value=Response(body, content_type)), \
                 patch.object(module.time, "sleep"):
                with self.assertRaisesRegex(RuntimeError, "Live image verification failed"):
                    module.verify_image(url)


if __name__ == "__main__":
    unittest.main()
