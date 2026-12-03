"""Verify rendered URLs, collections, and recipe structured data."""

from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
import unittest
import xml.etree.ElementTree as ET

SITE = Path("_site")
BASE = "https://iainamosmelchizedek.github.io/the-kind-galley"
SLUG = "/recipes/sweet-potato-cauliflower-white-bean-stew/"


class Document(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.canonical = None
        self.links = []
        self.json = ""
        self.in_json = False
        self.text = []
        self.list_name = None
        self.item = None
        self.lists = {"ingredient-list": [], "direction-list": []}
        self.feed(path.read_text())

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonical = attrs.get("href")
        if tag == "a":
            self.links.append(attrs.get("href"))
        if tag == "script" and attrs.get("type") == "application/ld+json":
            self.in_json = True
        if tag in ("ul", "ol") and attrs.get("class") in self.lists:
            self.list_name = attrs["class"]
        if tag == "li" and self.list_name:
            self.item = ""

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_json = False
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
            if self.item is not None:
                self.item += data


class SiteTests(unittest.TestCase):
    def test_sitemap_canonicals_and_footer_links(self):
        tree = ET.parse(SITE / "sitemap.xml")
        urls = [e.text for e in tree.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
        if Path("_recipes/sweet-potato-cauliflower-white-bean-stew.md").exists():
            self.assertIn(BASE + SLUG, urls)
        for url in urls:
            self.assertTrue(url.startswith(BASE + "/"), url)
            path = SITE / url.removeprefix(BASE + "/") / "index.html"
            document = Document(path)
            self.assertEqual(document.canonical, url)
            for link in ("/the-kind-galley/", "/the-kind-galley/recipes/", "/the-kind-galley/sitemap.xml"):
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
            self.assertIn(recipe["recipeYield"], visible)
            self.assertEqual(recipe["recipeIngredient"], document.lists["ingredient-list"])
            self.assertEqual([step["text"] for step in recipe["recipeInstructions"]], document.lists["direction-list"])
            for name in data["collections"]:
                listing = Document(SITE / "collections" / collection_paths[name] / "index.html")
                self.assertIn("/the-kind-galley" + permalink, listing.links)


if __name__ == "__main__":
    unittest.main()
