"""Verify rendered URLs, collections, and recipe structured data."""

from html.parser import HTMLParser
import html
import json
from pathlib import Path
import subprocess
import unittest
import xml.etree.ElementTree as ET

SITE = Path("_site")
BASE = "https://iainamosmelchizedek.github.io/the-kind-galley"
GOOGLE_FILENAME = "google5462567198b330d1.html"
GOOGLE_META = '<meta name="google-site-verification" content="zaZms79SdYBxMzrCkqqgAqxLsBOt6brNUbDQh0c5QlU" />'


class Document(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.canonical = None
        self.links = []
        self.images = []
        self.card_images = {}
        self.current_link = None
        self.link_texts = []
        self.anchor_href = None
        self.anchor_text = ""
        self.json = ""
        self.in_json = False
        self.text = []
        self.list_name = None
        self.item = None
        self.lists = {"ingredient-list": [], "direction-list": []}
        self.feed(path.read_text() if isinstance(path, Path) else path)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonical = attrs.get("href")
        if tag == "a":
            self.links.append(attrs.get("href"))
            self.anchor_href = attrs.get("href")
            self.anchor_text = ""
            self.current_link = attrs.get("href")
        if tag == "img":
            self.images.append(attrs)
            if self.current_link and attrs.get("class") == "recipe-card-image":
                self.card_images[self.current_link] = attrs
        if tag == "script" and attrs.get("type") == "application/ld+json":
            self.in_json = True
        if tag in ("ul", "ol") and attrs.get("class") in self.lists:
            self.list_name = attrs["class"]
        if tag == "li" and self.list_name:
            self.item = ""

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_json = False
        if tag == "a" and self.anchor_href is not None:
            self.link_texts.append((self.anchor_text.strip(), self.anchor_href))
            self.anchor_href = None
            self.current_link = None
        if tag == "li" and self.item is not None:
            self.lists[self.list_name].append(self.item.strip())
            self.item = None
        if tag in ("ul", "ol") and self.list_name:
            self.list_name = None

    def handle_data(self, data):
        if self.in_json:
            self.json += data
        else:
            self.text.append(data)
            if self.anchor_href is not None:
                self.anchor_text += data
            if self.item is not None:
                self.item += data


class SiteTests(unittest.TestCase):
    def test_uploaded_photos_are_matched_to_the_correct_dishes(self):
        for slug in ("roasted-sweet-potato-mushroom-goat-cheese-quiche",
                     "smoky-butternut-squash-soup", "zucchini-mushroom-feta-quiche"):
            document = Document(SITE / "recipes" / slug / "index.html")
            self.assertEqual(document.images[0]["src"], f"/the-kind-galley/images/{slug}.png")
            self.assertEqual(json.loads(document.json)["image"], f"{BASE}/images/{slug}.png")

    def test_sitemap_canonicals_and_footer_links(self):
        tree = ET.parse(SITE / "sitemap.xml")
        urls = [e.text for e in tree.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
        expected = {
            "/recipes/sweet-potato-cauliflower-white-bean-stew/",
            "/recipes/roasted-sweet-potato-mushroom-goat-cheese-quiche/",
            "/recipes/smoky-butternut-squash-soup/",
            "/recipes/zucchini-mushroom-feta-quiche/",
            "/disclaimer/",
            "/about-the-cook/",
        }
        for path in expected:
            self.assertIn(BASE + path, urls)
        self.assertNotIn(BASE + "/" + GOOGLE_FILENAME, urls)
        for url in urls:
            self.assertTrue(url.startswith(BASE + "/"), url)
            path = SITE / url.removeprefix(BASE + "/") / "index.html"
            document = Document(path)
            self.assertEqual(document.canonical, url)
            for link in ("/the-kind-galley/", "/the-kind-galley/recipes/",
                         "/the-kind-galley/disclaimer/", "/the-kind-galley/about-the-cook/",
                         "/the-kind-galley/sitemap.xml"):
                self.assertIn(link, document.links)

    def test_recipe_json_matches_visible_content_and_collection_membership(self):
        collection_paths = {"Quiches": "quiches", "Soups & Stews": "soups-and-stews",
                            "Indian-Inspired": "indian-inspired", "Pressure Cooker": "pressure-cooker"}
        for path in Path("_recipes").glob("*.md"):
            source = subprocess.check_output(
                ["ruby", "-ryaml", "-rjson", "-e",
                 'puts JSON.generate(YAML.safe_load(File.read(ARGV[0]).split("---", 3)[1]))', str(path)],
                text=True)
            data = json.loads(source)
            permalink = data["permalink"]
            document = Document(SITE / permalink.strip("/") / "index.html")
            recipe = json.loads(document.json)
            visible = " ".join(document.text)
            self.assertEqual(recipe["url"], BASE + permalink)
            self.assertEqual(recipe["author"]["name"], "Iain Melchizedek")
            self.assertIn(recipe["name"], visible)
            if "yield" in data:
                self.assertEqual(recipe["recipeYield"], data["yield"])
                self.assertIn(data["yield"], visible)
            else:
                self.assertNotIn("recipeYield", recipe)
            self.assertEqual(recipe["recipeIngredient"], document.lists["ingredient-list"])
            self.assertEqual([step["text"] for step in recipe["recipeInstructions"]], document.lists["direction-list"])
            image = data.get("image")
            if image:
                self.assertEqual(recipe["image"], BASE + image, str(path))
                self.assertEqual(len(document.images), 1, str(path))
                self.assertEqual(document.images[0]["src"], "/the-kind-galley" + image, str(path))
                self.assertEqual(document.images[0]["alt"], data["image_alt"], str(path))
                self.assertEqual((SITE / image.lstrip("/")).read_bytes(), Path(image.lstrip("/")).read_bytes(), str(path))
                for listing_path in (SITE / "index.html", SITE / "recipes" / "index.html",
                                     *(SITE / "collections" / collection_paths[name] / "index.html"
                                       for name in data["collections"])):
                    card = Document(listing_path).card_images.get("/the-kind-galley" + permalink)
                    self.assertIsNotNone(card, str(listing_path))
                    self.assertEqual(card["src"], "/the-kind-galley" + image, str(listing_path))
                    self.assertEqual(card["alt"], data["image_alt"], str(listing_path))
            else:
                self.assertNotIn("image", recipe)
                self.assertEqual(document.images, [], str(path))
            for name in data["collections"]:
                listing = Document(SITE / "collections" / collection_paths[name] / "index.html")
                self.assertIn("/the-kind-galley" + permalink, listing.links)

    def test_google_verification_and_searchable_recipe_pages(self):
        source = Path(GOOGLE_FILENAME).read_bytes()
        self.assertEqual(source, (SITE / GOOGLE_FILENAME).read_bytes())
        homepage = (SITE / "index.html").read_text()
        self.assertEqual(homepage.count(GOOGLE_META), 1)
        search_page = (SITE / "recipes" / "index.html").read_text()
        self.assertIn('for="recipe-search">Search recipes and ingredients', search_page)
        self.assertEqual(search_page.count('class="recipe-card"'), 4)
        search_html = html.unescape(search_page)
        for title in ("Roasted Sweet Potato, Mushroom, and Goat Cheese Quiche",
                      "Smoky Butternut Squash Soup",
                      "Sweet Potato, Cauliflower & White Bean Stew with Fresh Dill",
                      "Zucchini, Mushroom, and Feta Quiche"):
            self.assertIn(title, search_html)
        self.assertNotIn(GOOGLE_FILENAME, search_page)

    def test_informational_pages_and_footer_copy(self):
        footer = [
            "Original writing © 2027 Iain Melchizedek.",
            'Built with <a href="https://github.com/clarklab/chowdown?utm_source=chatgpt.com">Chowdown</a> · <a href="https://github.com/clarklab/chowdown/blob/gh-pages/LICENSE?utm_source=chatgpt.com">Chowdown license</a>',
        ]
        homepage = (SITE / "index.html").read_text()
        recipe = next(SITE.glob("recipes/*/index.html")).read_text()
        for document in (homepage, recipe):
            for line in footer:
                self.assertIn(line, document)
            self.assertNotIn("All rights reserved", document)
            parsed = Document(document)
            self.assertIn(("Disclaimer", "/the-kind-galley/disclaimer/"), parsed.link_texts)
            self.assertIn(("About the Cook", "/the-kind-galley/about-the-cook/"), parsed.link_texts)
        disclaimer = (SITE / "disclaimer" / "index.html").read_text()
        about = (SITE / "about-the-cook" / "index.html").read_text()
        self.assertIn("Your oven has its own opinion.", disclaimer)
        self.assertIn("This includes the pressure cooker.", disclaimer)
        self.assertIn("An appetite will suffice.", about)


if __name__ == "__main__":
    unittest.main()
