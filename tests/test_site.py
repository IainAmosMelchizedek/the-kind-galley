"""Verify rendered URLs, collections, and recipe structured data."""

from html.parser import HTMLParser
import hashlib
import html
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from urllib.parse import quote, unquote
import xml.etree.ElementTree as ET

from PIL import Image

SITE = Path("_site")
BASE = "https://iainamosmelchizedek.github.io/the-kind-galley"
GOOGLE_FILENAME = "google5462567198b330d1.html"
GOOGLE_META = '<meta name="google-site-verification" content="zaZms79SdYBxMzrCkqqgAqxLsBOt6brNUbDQh0c5QlU" />'


class Document(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.canonical = None
        self.title = ""
        self.in_title = False
        self.links = []
        self.hrefs = []
        self.in_head = False
        self.head_links = []
        self.head_meta = []
        self.images = []
        self.in_header = False
        self.header_logo_images = []
        self.link_class = None
        self.in_byline = False
        self.byline_text = ""
        self.byline_links = []
        self.card_images = {}
        self.current_link = None
        self.link_texts = []
        self.nav_links = {}
        self.active_nav = None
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
        if attrs.get("href"):
            self.hrefs.append(attrs["href"])
        if tag == "header" and attrs.get("class") == "site-header":
            self.in_header = True
        if self.in_header and tag == "p" and attrs.get("class") == "site-byline":
            self.in_byline = True
        if tag == "head":
            self.in_head = True
        if self.in_head and tag == "link":
            self.head_links.append(attrs)
        if self.in_head and tag == "meta":
            self.head_meta.append(attrs)
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonical = attrs.get("href")
        if tag == "title":
            self.in_title = True
        if tag == "nav":
            self.active_nav = attrs.get("aria-label", "")
            self.nav_links.setdefault(self.active_nav, [])
        if tag == "a":
            self.links.append(attrs.get("href"))
            self.anchor_href = attrs.get("href")
            self.anchor_text = ""
            self.current_link = attrs.get("href")
            self.link_class = attrs.get("class")
        if tag == "img":
            if self.in_header:
                self.header_logo_images.append((self.current_link, self.link_class, attrs))
            else:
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
        if tag == "header" and self.in_header:
            self.in_header = False
        if tag == "p" and self.in_byline:
            self.in_byline = False
        if tag == "head":
            self.in_head = False
        if tag == "script":
            self.in_json = False
        if tag == "title":
            self.in_title = False
        if tag == "a" and self.anchor_href is not None:
            self.link_texts.append((self.anchor_text.strip(), self.anchor_href))
            if self.in_byline:
                self.byline_links.append((self.anchor_text.strip(), self.anchor_href))
            if self.active_nav is not None:
                self.nav_links[self.active_nav].append((self.anchor_text.strip(), self.anchor_href))
            self.anchor_href = None
            self.current_link = None
            self.link_class = None
        if tag == "nav":
            self.active_nav = None
        if tag == "li" and self.item is not None:
            self.lists[self.list_name].append(self.item.strip())
            self.item = None
        if tag in ("ul", "ol") and self.list_name:
            self.list_name = None

    def handle_data(self, data):
        if self.in_byline:
            self.byline_text += data
        if self.in_json:
            self.json += data
        else:
            if self.in_title:
                self.title += data
            self.text.append(data)
            if self.anchor_href is not None:
                self.anchor_text += data
            if self.item is not None:
                self.item += data


class SiteTests(unittest.TestCase):
    def test_smoky_black_bean_bowl_preserves_recipe_and_search_content(self):
        slug = "smoky-black-bean-zucchini-bowl"
        title = "Smoky Black Bean and Zucchini Bowls with Fried Eggs and Avocado"
        description = ("Smoky black beans and two kinds of zucchini cook down with fresh tomato "
                       "in the Instant Pot, then go over jasmine rice with a fried egg and mashed "
                       "avocado. It comes together while the rice cooks.")
        ingredients = [
            "Oil, as needed for sautéing and frying",
            "½ green zucchini, diced",
            "½ yellow zucchini, diced",
            "1 small yellow onion, diced",
            "1 red bell pepper, diced",
            "½ jalapeño, finely diced",
            "1 can black beans, drained and rinsed",
            "1 large fresh tomato, chopped",
            "1 tablespoon smoked paprika",
            "½ tablespoon ground cumin",
            "Salt, to taste",
            "Jasmine rice, cooked, for serving",
            "2 eggs",
            "1 avocado",
            "Green pepper, finely chopped, to taste",
        ]
        directions = [
            "Start cooking the jasmine rice according to the package instructions.",
            "Set the Instant Pot to Sauté and add enough oil to lightly coat the bottom. Add the yellow onion, red bell pepper, jalapeño, and both zucchini varieties. Cook, stirring occasionally, until the vegetables soften and begin to brown.",
            "Stir in the smoked paprika, cumin, and salt. Cook for about 30 seconds, stirring, then add the black beans and chopped fresh tomato.",
            "Continue cooking on Sauté, stirring occasionally, until the beans are heated through and the tomato softens into the filling. If the mixture starts sticking, add a small splash of water. Taste and adjust the salt.",
            "While the filling cooks, heat a little oil in a separate skillet and fry the two eggs to your preferred doneness.",
            "Mash the avocado in a small bowl. Stir in the finely chopped green pepper and season with salt to taste.",
            "Spoon jasmine rice into serving bowls. Add the smoky bean and vegetable filling, place a fried egg on top, and finish with the mashed avocado mixture.",
        ]
        recipe_html = (SITE / "recipes" / slug / "index.html").read_text()
        document = Document(recipe_html)
        schema = json.loads(document.json)
        self.assertIn(f"<h1>{title}</h1>", recipe_html)
        self.assertIn(f'<p class="recipe-description">{description}</p>', recipe_html)
        self.assertLess(recipe_html.index(f"<h1>{title}</h1>"), recipe_html.index(description))
        self.assertNotIn('class="equipment-note"', recipe_html)
        self.assertNotIn("<strong>", recipe_html)
        self.assertNotIn("recipeYield", schema)
        self.assertNotIn("totalTime", schema)
        self.assertEqual(document.lists["ingredient-list"], ingredients)
        self.assertEqual(document.lists["direction-list"], directions)
        self.assertEqual(schema["description"], description)
        self.assertEqual(schema["recipeIngredient"], ingredients)
        self.assertEqual([step["text"] for step in schema["recipeInstructions"]], directions)
        self.assertIn(("Tell me how it went", "mailto:kindgalley@gmail.com?subject=" +
                       quote("The Kind Galley: " + title, safe="")), document.link_texts)
        image = SITE / "images" / "web" / f"{slug}.png.webp"
        self.assertLess(image.stat().st_size, 400_000)
        with Image.open(image) as photo:
            self.assertEqual(photo.format, "WEBP")
        search_html = (SITE / "recipes" / "index.html").read_text()
        self.assertIn('data-search="smoky black bean and zucchini bowls with fried eggs and avocado ', search_html)
        self.assertIn("1 can black beans, drained and rinsed", search_html)

    def test_wonton_soup_renders_grouped_ingredients_and_searches_them(self):
        recipe_path = SITE / "recipes" / "vegetable-wonton-soup" / "index.html"
        recipe_html = recipe_path.read_text()
        document = Document(recipe_path)
        structured_data = json.loads(document.json)
        ingredients = document.lists["ingredient-list"]
        directions = document.lists["direction-list"]

        self.assertIn(
            "<p class=\"recipe-description\">These wontons have a tender cabbage and carrot filling with sweet red bell pepper, green onions, and little bites of crisp water chestnut. Dry sherry goes into both the filling and the ginger broth.</p>",
            recipe_html,
        )
        equipment_note = '<p class="equipment-note">Made on the stovetop, not the Instant Pot.</p>'
        self.assertIn(equipment_note, recipe_html)
        self.assertLess(recipe_html.index("</h1>"), recipe_html.index(equipment_note))
        self.assertIn("<h3>For the wontons</h3>", recipe_html)
        self.assertIn("<h3>For the broth</h3>", recipe_html)
        self.assertEqual(len(ingredients), 17)
        self.assertEqual(structured_data["recipeIngredient"], ingredients)
        self.assertEqual(len(directions), 6)
        self.assertEqual(directions[0].split(".")[0], "Cook the vegetables")
        for label in (
            "Cook the vegetables.",
            "Finish and cool the filling.",
            "Start the broth.",
            "Fold the wontons.",
            "Cook the wontons.",
            "Add the sherry and serve.",
        ):
            self.assertIn(f"<strong>{label}</strong>", recipe_html)

        search_html = (SITE / "recipes" / "index.html").read_text()
        self.assertIn('data-search="vegetable wonton soup with ginger and dry sherry 24 square wonton wrappers', search_html)
        self.assertIn("1 to 2 tablespoons dry sherry, to taste", search_html)

    def test_header_logo_and_byline_on_every_page(self):
        prefix = "/the-kind-galley/"
        logo = "assets/logo/kind-galley-header.svg"
        self.assertTrue((SITE / logo).is_file())
        pages = [path for path in SITE.rglob("*.html") if path.name != GOOGLE_FILENAME]
        self.assertTrue(pages)
        for page in pages:
            with self.subTest(page=str(page)):
                document = Document(page)
                self.assertEqual(document.header_logo_images, [
                    (prefix, "site-logo", {
                        "src": prefix + logo, "alt": "The Kind Galley",
                        "width": "1047", "height": "164",
                    }),
                ])
                self.assertEqual(document.byline_text, "Vegetarian recipes by Iain Melchizedek")
                self.assertEqual(document.byline_links, [
                    ("Iain Melchizedek", prefix + "about-the-cook/"),
                ])

    def test_favicons_and_manifest_on_every_page(self):
        prefix = "/the-kind-galley/"
        expected_links = [
            {"rel": "icon", "href": prefix + "assets/favicon/favicon.ico", "sizes": "48x48"},
            {"rel": "icon", "type": "image/svg+xml", "href": prefix + "assets/favicon/favicon.svg"},
            {"rel": "icon", "type": "image/png", "sizes": "32x32",
             "href": prefix + "assets/favicon/favicon-32.png"},
            {"rel": "icon", "type": "image/png", "sizes": "16x16",
             "href": prefix + "assets/favicon/favicon-16.png"},
            {"rel": "apple-touch-icon", "sizes": "180x180",
             "href": prefix + "assets/favicon/apple-touch-icon.png"},
            {"rel": "manifest", "href": prefix + "site.webmanifest"},
        ]
        pages = [path for path in SITE.rglob("*.html") if path.name != GOOGLE_FILENAME]
        self.assertTrue(pages)
        for page in pages:
            with self.subTest(page=str(page)):
                document = Document(page)
                for link in expected_links:
                    self.assertIn(link, document.head_links, str(page))
                    self.assertTrue((SITE / link["href"].removeprefix(prefix)).is_file(), link["href"])
                self.assertIn({"name": "theme-color", "content": "#182b35"}, document.head_meta)

        manifest = json.loads((SITE / "site.webmanifest").read_text())
        self.assertEqual(manifest, {
            "name": "The Kind Galley",
            "short_name": "Kind Galley",
            "start_url": prefix,
            "scope": prefix,
            "display": "browser",
            "background_color": "#faf6ee",
            "theme_color": "#182b35",
            "icons": [
                {"src": prefix + "assets/favicon/icon-192.png", "sizes": "192x192", "type": "image/png"},
                {"src": prefix + "assets/favicon/icon-512.png", "sizes": "512x512", "type": "image/png"},
            ],
        })
        for icon in manifest["icons"]:
            self.assertTrue((SITE / icon["src"].removeprefix(prefix)).is_file(), icon["src"])

    def test_all_rendered_pages_use_content_versioned_stylesheet(self):
        css = Path("assets/style.css").read_bytes()
        self.assertEqual((SITE / "assets" / "style.css").read_bytes(), css)
        version = hashlib.sha256(css).hexdigest()[:16]
        link = f'<link rel="stylesheet" href="/the-kind-galley/assets/style.css?v={version}">'
        tree = ET.parse(SITE / "sitemap.xml")
        urls = tree.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")
        self.assertTrue(urls)
        for element in urls:
            url = element.text
            self.assertTrue(url.startswith(BASE + "/"), url)
            page = SITE / url.removeprefix(BASE + "/") / "index.html"
            self.assertEqual(page.read_text().count(link), 1, url)

    def test_uploaded_photos_are_matched_to_the_correct_dishes(self):
        expected = {
            "roasted-sweet-potato-mushroom-goat-cheese-quiche":
                "/images/roasted-sweet-potato-mushroom-goat-cheese-quiche.png",
            "smoky-butternut-squash-soup": "/images/smoky-butternut-squash-soup.png",
            "zucchini-mushroom-feta-quiche": "/images/zucchini-mushroom-feta-quiche.png",
            "sweet-potato-cauliflower-white-bean-stew": "/images/Vegetable Stew with Dill.png",
            "creamy-ginger-red-lentil-soup-with-gala-apple":
                "/images/Steaming Golden Lentil Soup with Ginger.png",
        }
        for slug, image in expected.items():
            document = Document(SITE / "recipes" / slug / "index.html")
            display_image = image.replace("/images/", "/images/web/", 1) + ".webp"
            self.assertEqual(document.images[0]["src"], f"/the-kind-galley{quote(display_image, safe='/')}")
            self.assertEqual(json.loads(document.json)["image"], f"{BASE}{quote(image, safe='/')}")

    def test_sitemap_canonicals_and_footer_links(self):
        tree = ET.parse(SITE / "sitemap.xml")
        urls = [e.text for e in tree.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
        expected = {
            "/recipes/sweet-potato-cauliflower-white-bean-stew/",
            "/recipes/roasted-sweet-potato-mushroom-goat-cheese-quiche/",
            "/recipes/smoky-butternut-squash-soup/",
            "/recipes/zucchini-mushroom-feta-quiche/",
            "/disclaimer/",
            "/privacy/",
            "/about-the-cook/",
            "/recipe-site-setup/",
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
                         "/the-kind-galley/about-the-cook/", "/the-kind-galley/recipe-site-setup/",
                         "/the-kind-galley/disclaimer/", "/the-kind-galley/privacy/",
                         "/the-kind-galley/sitemap.xml"):
                self.assertIn(link, document.links)
            self.assertEqual(document.links.count("/the-kind-galley/privacy/"), 1)
            self.assertIn(
                ("Privacy", "/the-kind-galley/privacy/"),
                document.nav_links["Footer navigation"],
            )
            self.assertEqual(
                document.nav_links["Main navigation"],
                [("Home", "/the-kind-galley/"),
                 ("Recipes", "/the-kind-galley/recipes/"),
                 ("About the Cook", "/the-kind-galley/about-the-cook/"),
                 ("Recipe Site Setup", "/the-kind-galley/recipe-site-setup/")],
            )

    def test_recipe_json_matches_visible_content_and_collection_membership(self):
        collection_paths = {"Quiches": "quiches", "Soups & Stews": "soups-and-stews",
                            "Indian-Inspired": "indian-inspired", "Bowls": "bowls",
                            "Beyond the Pot": "beyond-the-pot"}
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
            self.assertEqual(recipe["author"]["@type"], "Person")
            self.assertEqual(recipe["author"]["@id"], f"{BASE}/about-the-cook/#person")
            self.assertEqual(recipe["author"]["url"], f"{BASE}/about-the-cook/")
            self.assertEqual(recipe["author"]["sameAs"], ["https://iainmelchizedek.link/", "https://livedhistory.org/", "https://livedhistory.org/about/"])
            self.assertIn(("Iain Melchizedek", "/the-kind-galley/about-the-cook/"), document.link_texts)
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
                self.assertEqual(recipe["image"], BASE + quote(image, safe="/"), str(path))
                self.assertEqual(len(document.images), 1, str(path))
                encoded_image = quote(image.replace("/images/", "/images/web/", 1) + ".webp", safe="/")
                self.assertEqual(document.images[0]["src"], "/the-kind-galley" + encoded_image, str(path))
                self.assertEqual(document.images[0]["alt"], data["image_alt"], str(path))
                self.assertEqual((SITE / image.lstrip("/")).read_bytes(), Path(image.lstrip("/")).read_bytes(), str(path))
                for listing_path in (SITE / "index.html", SITE / "recipes" / "index.html",
                                     *(SITE / "collections" / collection_paths[name] / "index.html"
                                       for name in data["collections"])):
                    card = Document(listing_path).card_images.get("/the-kind-galley" + permalink)
                    self.assertIsNotNone(card, str(listing_path))
                    self.assertEqual(card["src"], "/the-kind-galley" + encoded_image, str(listing_path))
                    self.assertEqual(card["alt"], data["image_alt"], str(listing_path))
            else:
                self.assertNotIn("image", recipe)
                self.assertEqual(document.images, [], str(path))
            if "equipment" in data:
                self.assertIn(f'<p class="equipment-note">{data["equipment"]}</p>', (SITE / permalink.strip("/") / "index.html").read_text())
            else:
                self.assertNotIn('class="equipment-note"', (SITE / permalink.strip("/") / "index.html").read_text())
            for name in data["collections"]:
                listing = Document(SITE / "collections" / collection_paths[name] / "index.html")
                self.assertIn("/the-kind-galley" + permalink, listing.links)

    def test_collection_pages_match_recipe_front_matter_and_removed_collection_is_absent(self):
        collection_paths = {
            "Quiches": "quiches",
            "Soups & Stews": "soups-and-stews",
            "Indian-Inspired": "indian-inspired",
            "Bowls": "bowls",
            "Beyond the Pot": "beyond-the-pot",
        }
        expected = {slug: set() for slug in collection_paths.values()}
        for path in Path("_recipes").glob("*.md"):
            source = subprocess.check_output(
                ["ruby", "-ryaml", "-rjson", "-e",
                 'puts JSON.generate(YAML.safe_load(File.read(ARGV[0]).split("---", 3)[1]))', str(path)],
                text=True,
            )
            recipe = json.loads(source)
            recipe_url = "/the-kind-galley" + recipe["permalink"]
            for name in recipe["collections"]:
                expected[collection_paths[name]].add(recipe_url)

        self.assertIn(
            "/the-kind-galley/recipes/creamy-ginger-red-lentil-soup-with-gala-apple/",
            expected["indian-inspired"],
        )
        self.assertIn(
            "/the-kind-galley/recipes/sweet-potato-cauliflower-white-bean-stew/",
            expected["soups-and-stews"],
        )
        for slug, recipe_urls in expected.items():
            listing = Document(SITE / "collections" / slug / "index.html")
            self.assertEqual(set(listing.card_images), recipe_urls, slug)

        self.assertFalse((SITE / "collections" / "pressure-cooker").exists())
        self.assertFalse((SITE / "pressure.html").exists())
        self.assertIn(
            "/the-kind-galley/recipes/crispy-roasted-sweet-potato-and-black-bean-enchiladas/",
            expected["beyond-the-pot"],
        )
        self.assertTrue((SITE / "collections" / "beyond-the-pot" / "index.html").is_file())
        sitemap = ET.parse(SITE / "sitemap.xml")
        sitemap_urls = [
            node.text for node in sitemap.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")
        ]
        self.assertFalse(any("pressure-cooker" in url for url in sitemap_urls))
        self.assertIn(
            "https://iainamosmelchizedek.github.io/the-kind-galley/collections/beyond-the-pot/",
            sitemap_urls,
        )
        recipes_page = SITE / "recipes" / "index.html"
        self.assertIn("Beyond the Pot", recipes_page.read_text())
        recipes_document = Document(recipes_page)
        bowls_route = "/the-kind-galley/collections/bowls/"
        self.assertIn(("Bowls →", bowls_route), recipes_document.link_texts)
        self.assertLess(recipes_document.hrefs.index("/the-kind-galley/collections/indian-inspired/"),
                        recipes_document.hrefs.index(bowls_route))
        self.assertIn("Built in layers, eaten from one bowl.",
                      " ".join(Document(SITE / "collections" / "bowls" / "index.html").text))
        self.assertIn(BASE + "/collections/bowls/", sitemap_urls)
        for path in SITE.rglob("*.html"):
            with self.subTest(page=str(path)):
                text = path.read_text()
                document = Document(text)
                self.assertNotIn("Pressure Cooker", text)
                self.assertFalse(any("pressure-cooker" in unquote(href) for href in document.hrefs))
                if path == recipes_page:
                    self.assertIn("/the-kind-galley/collections/beyond-the-pot/", document.hrefs)

    def test_beyond_the_pot_builds_collection_page_card_and_sitemap_when_populated(self):
        repository = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary)
            for directory in ("_includes", "_layouts", "_plugins", "assets"):
                shutil.copytree(repository / directory, source / directory,
                                ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copy2(repository / "recipes.html", source / "recipes.html")
            (source / "scripts").mkdir()
            shutil.copy2(repository / "scripts" / "build_web_images.py", source / "scripts")
            (source / "images").mkdir()
            (source / "_config.yml").write_text(
                "title: Test Galley\nurl: https://example.test\nbaseurl: /galley\n"
                "markdown: kramdown\nplugins: [jekyll-sitemap]\n"
                "collections:\n  recipes:\n    output: true\n"
                "defaults:\n  - scope:\n      path: ''\n      type: recipes\n    values:\n      layout: recipe\n",
                encoding="utf-8",
            )
            recipes = source / "_recipes"
            recipes.mkdir()
            (recipes / "oven-loaf.md").write_text(
                "---\ntitle: Oven Loaf\npermalink: /recipes/oven-loaf/\n"
                "collections: [Beyond the Pot]\n"
                "equipment: Made in the oven, not the Instant Pot.\n"
                "ingredients: [flour]\ndirections: [Bake it.]\n---\n",
                encoding="utf-8",
            )
            (recipes / "pot-soup.md").write_text(
                "---\ntitle: Pot Soup\npermalink: /recipes/pot-soup/\n"
                "collections: [Soups & Stews]\ningredients: [beans]\n"
                "directions: [Cook them.]\n---\n",
                encoding="utf-8",
            )
            output = source / "_site"
            build = subprocess.run(
                ["bundle", "exec", "jekyll", "build", "--source", str(source),
                 "--destination", str(output), "--config", str(source / "_config.yml")],
                check=False, capture_output=True, text=True,
            )
            self.assertEqual(build.returncode, 0, build.stderr)

            recipes_document = Document(output / "recipes" / "index.html")
            route = "/galley/collections/beyond-the-pot/"
            self.assertIn(route, recipes_document.links)
            collection = output / "collections" / "beyond-the-pot" / "index.html"
            self.assertTrue(collection.is_file())
            collection_document = Document(collection)
            self.assertIn("Recipes that leave the pot behind.", " ".join(collection_document.text))
            self.assertEqual(
                {href for _, href in collection_document.link_texts
                 if href.startswith("/galley/recipes/") and href != "/galley/recipes/"},
                {"/galley/recipes/oven-loaf/"},
            )
            sitemap = ET.parse(output / "sitemap.xml")
            urls = [node.text for node in sitemap.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
            self.assertIn("https://example.test/galley/collections/beyond-the-pot/", urls)

            oven_recipe = (output / "recipes" / "oven-loaf" / "index.html").read_text()
            self.assertIn('<h1>Oven Loaf</h1>', oven_recipe)
            self.assertIn('<p class="equipment-note">Made in the oven, not the Instant Pot.</p>', oven_recipe)
            self.assertLess(oven_recipe.index("</h1>"), oven_recipe.index('class="equipment-note"'))
            self.assertLess(oven_recipe.index('class="equipment-note"'), oven_recipe.index("Ingredients"))
            pot_recipe = (output / "recipes" / "pot-soup" / "index.html").read_text()
            self.assertNotIn('class="equipment-note"', pot_recipe)

    def test_feedback_link_only_on_recipe_pages(self):
        pages = list(SITE.rglob("*.html"))
        self.assertTrue(pages)
        recipes = 0
        for path in pages:
            with self.subTest(page=str(path)):
                document = Document(path)
                schema = json.loads(document.json) if document.json else {}
                links = [(text, href) for text, href in document.link_texts
                         if text == "Tell me how it went" or
                         (href and href.lower().startswith("mailto:kindgalley@gmail.com"))]
                if schema.get("@type") == "Recipe":
                    recipes += 1
                    subject = quote("The Kind Galley: " + schema["name"], safe="")
                    href = "mailto:kindgalley@gmail.com?subject=" + subject
                    self.assertEqual(links, [("Tell me how it went", href)])
                    self.assertIn(f'Made this? <a href="{href}">Tell me how it went</a>.', path.read_text())
                    self.assertNotIn("aggregateRating", schema)
                    self.assertNotIn("review", schema)
                else:
                    self.assertEqual(links, [])
        self.assertGreater(recipes, 0)

    def test_ginger_lentil_soup_is_published_everywhere_with_exact_content(self):
        url = f"{BASE}/recipes/creamy-ginger-red-lentil-soup-with-gala-apple/"
        ingredients = [
            "1 tablespoon olive oil",
            "2 medium carrots, chopped",
            "1 small yellow onion, chopped",
            "1 shallot, chopped",
            "1 orange bell pepper, seeded and chopped",
            "2 tablespoons fresh ginger, finely grated, divided",
            "1 teaspoon curry powder",
            "1 teaspoon ground turmeric",
            "½ teaspoon ground cumin",
            "4 cups vegetable broth",
            "1 cup dry split red lentils, rinsed and drained",
            "1 medium Gala apple, cored and chopped",
            "½ to 1 cup unsweetened coconut milk, to taste",
            "Salt to taste",
            "Cooked jasmine rice, for serving",
        ]
        directions = [
            "Set the Instant Pot to Sauté and warm the olive oil. Add the carrots and cook for 2–3 minutes, stirring occasionally. Add the onion, shallot, and orange bell pepper. Cook for another 3–4 minutes, until the onion softens.",
            "Reserve 1 teaspoon of the grated ginger for the finish. Stir the remaining ginger, curry powder, turmeric, and cumin into the vegetables. Cook for about 30 seconds, until fragrant.",
            "Press Cancel. Pour in a splash of vegetable broth and scrape up any browned bits from the bottom of the pot. Add the remaining broth, red lentils, and Gala apple. Stir, close the lid, and set the valve to Sealing.",
            "Cook on High Pressure for 5 minutes, then let the pressure release naturally. Once the pressure indicator drops, open the lid.",
            "Stir in ½ cup of coconut milk and purée with an immersion blender until smooth. Taste and add the reserved ginger a little at a time for a brighter ginger flavor. Blend in more coconut milk if you like, then season with salt.",
            "Ladle the soup over a bed of warm jasmine rice, or serve it on its own.",
        ]
        recipe_path = SITE / "recipes" / "creamy-ginger-red-lentil-soup-with-gala-apple" / "index.html"
        document = Document(recipe_path)
        structured_data = json.loads(document.json)
        self.assertEqual(document.title, "Creamy Ginger Red Lentil Soup with Gala Apple | The Kind Galley")
        self.assertEqual(document.canonical, url)
        self.assertEqual(document.lists["ingredient-list"], ingredients)
        self.assertEqual(document.lists["direction-list"], directions)
        self.assertEqual(structured_data["url"], url)
        self.assertEqual(structured_data["name"], "Creamy Ginger Red Lentil Soup with Gala Apple")
        self.assertEqual(structured_data["recipeIngredient"], ingredients)
        self.assertEqual([step["text"] for step in structured_data["recipeInstructions"]], directions)
        self.assertNotIn("recipeYield", structured_data)
        self.assertEqual(
            structured_data["image"],
            f"{BASE}/images/Steaming%20Golden%20Lentil%20Soup%20with%20Ginger.png",
        )
        self.assertEqual(document.images[0]["src"],
                         "/the-kind-galley/images/web/Steaming%20Golden%20Lentil%20Soup%20with%20Ginger.png.webp")
        sitemap = ET.parse(SITE / "sitemap.xml")
        sitemap_urls = [
            element.text
            for element in sitemap.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")
        ]
        self.assertEqual(sitemap_urls.count(url), 1)

        recipe_href = "/the-kind-galley/recipes/creamy-ginger-red-lentil-soup-with-gala-apple/"
        indian_collection = Document(SITE / "collections" / "indian-inspired" / "index.html")
        soups_collection = Document(SITE / "collections" / "soups-and-stews" / "index.html")
        self.assertTrue(any("Creamy Ginger Red Lentil Soup with Gala Apple" in text and href == recipe_href
                            for text, href in indian_collection.link_texts))
        stew_href = "/the-kind-galley/recipes/sweet-potato-cauliflower-white-bean-stew/"
        self.assertTrue(any("Sweet Potato, Cauliflower & White Bean Stew with Fresh Dill" in text and href == stew_href
                            for text, href in soups_collection.link_texts))
        search_html = (SITE / "recipes" / "index.html").read_text()
        self.assertIn('data-search="creamy ginger red lentil soup with gala apple', search_html)
        self.assertIn(f'href="{recipe_href}"', search_html)

    def test_google_verification_and_searchable_recipe_pages(self):
        source = Path(GOOGLE_FILENAME).read_bytes()
        self.assertEqual(source, (SITE / GOOGLE_FILENAME).read_bytes())
        homepage = (SITE / "index.html").read_text()
        self.assertEqual(homepage.count(GOOGLE_META), 1)
        homepage_document = Document(homepage)
        self.assertEqual(homepage_document.title, "The Kind Galley | Vegetarian Recipes by Iain Melchizedek")
        self.assertEqual(homepage_document.canonical, f"{BASE}/")
        self.assertEqual(homepage.count('<meta name="description" content="The Kind Galley: vegetarian recipes by Iain Melchizedek.">'), 1)
        self.assertEqual(homepage.count('<meta name="author" content="Iain Melchizedek">'), 1)
        self.assertNotIn("noindex", homepage.casefold())
        self.assertIn(("Iain Melchizedek", "/the-kind-galley/about-the-cook/"), homepage_document.link_texts)
        search_page = (SITE / "recipes" / "index.html").read_text()
        self.assertIn('for="recipe-search">Search recipes and ingredients', search_page)
        self.assertEqual(search_page.count('class="recipe-card"'), 9)
        search_html = html.unescape(search_page)
        for title in ("Smoky Black Bean and Zucchini Bowls with Fried Eggs and Avocado",
                      "Vegetable Wonton Soup with Ginger and Dry Sherry",
                      "Roasted Sweet Potato, Mushroom, and Goat Cheese Quiche",
                      "Smoky Butternut Squash Soup",
                      "Sweet Potato, Cauliflower & White Bean Stew with Fresh Dill",
                      "Zucchini, Mushroom, and Feta Quiche",
                      "Creamy Ginger Red Lentil Soup with Gala Apple",
                      "Crispy Roasted Sweet Potato and Black Bean Enchiladas",
                      "Instant Pot Green Lentil Masala with Carrots and Peppers"):
            self.assertIn(title, search_html)
        self.assertNotIn(GOOGLE_FILENAME, search_page)

    def test_green_lentil_masala_renders_exact_recipe_and_discovery_content(self):
        slug = "instant-pot-green-lentil-masala-with-carrots-and-peppers"
        title = "Instant Pot Green Lentil Masala with Carrots and Peppers"
        description = (
            "This vegetarian, Indian-inspired masala serves 4 over jasmine rice. The carrots cook "
            "with the lentils until tender, while the red, orange, and yellow peppers are browned "
            "separately so they keep a little bite."
        )
        ingredients = [
            "1 cup dry whole green lentils, rinsed",
            "2 medium carrots, cut into ½-inch chunks",
            "½ red bell pepper, ½ orange bell pepper, and ½ yellow bell pepper, cut into bite-size pieces",
            "1 medium onion, finely diced",
            "1 large ripe tomato, finely chopped, with its juices",
            "4 garlic cloves, minced",
            "1 tablespoon finely grated fresh ginger",
            "½ to 1 serrano pepper, finely chopped, optional for heat",
            "2 tablespoons ghee or neutral oil, divided",
            "1 teaspoon cumin seeds or ground cumin",
            "1½ teaspoons ground coriander",
            "½ teaspoon ground turmeric",
            "¾ teaspoon fine salt, plus more to taste",
            "2½ cups water",
            "1 teaspoon garam masala",
            "½ lemon, for squeezing",
            "Chopped fresh cilantro, optional",
            "Cooked jasmine rice, for serving",
        ]
        directions = [
            "Brown the bell peppers. Set the Instant Pot to Sauté and heat 1 tablespoon of the ghee or oil. Add the bell peppers and cook for 4–5 minutes, stirring occasionally, until lightly browned at the edges and still firm in the center. Transfer them to a bowl.",
            "Cook the onion and aromatics. Add the remaining tablespoon of ghee or oil. If using cumin seeds, stir them into the hot oil for about 20 seconds, until fragrant. Add the onion and cook for 5–7 minutes, stirring occasionally, until golden at the edges. Stir in the garlic, ginger, and optional serrano. Cook for 30 seconds.",
            "Build the tomato masala. Stir in the coriander, turmeric, and ground cumin if you're using it in place of seeds. Immediately add the tomato and its juices. Cook for 3–4 minutes, stirring and pressing the tomato against the side of the pot until it breaks down.",
            "Pressure-cook the lentils and carrots. Pour in the water and scrape up any browned bits from the bottom of the pot. Stir in the green lentils, carrots, and salt. Press Cancel, close the lid, and set the valve to Sealing. Cook on High Pressure for 10 minutes. Let the pressure release naturally for 10 minutes, then release the remaining pressure.",
            "Finish the masala. Taste a lentil. If the center is still firm, simmer on Sauté until tender, adding a splash of water if needed. Mash a spoonful of lentils and a few carrot pieces against the side of the pot, then stir them back in to thicken the sauce. Fold in the browned peppers and garam masala. Simmer for 2 minutes.",
            "Add lemon and serve. Turn off the heat and stir in 2 teaspoons of lemon juice. Taste and add more lemon or salt to your liking. Spoon the masala over warm jasmine rice and finish with cilantro if you have it.",
        ]
        recipe_path = SITE / "recipes" / slug / "index.html"
        recipe_html = recipe_path.read_text()
        document = Document(recipe_html)
        schema = json.loads(document.json)
        self.assertIn(f"<h1>{title}</h1>", recipe_html)
        self.assertIn(f'<p class="recipe-description">{description}</p>', recipe_html)
        self.assertLess(recipe_html.index(f"<h1>{title}</h1>"), recipe_html.index(description))
        self.assertNotIn('class="equipment-note"', recipe_html)
        self.assertEqual(document.lists["ingredient-list"], ingredients)
        self.assertEqual(document.lists["direction-list"], directions)
        self.assertEqual(schema["name"], title)
        self.assertEqual(schema["description"], description)
        self.assertEqual(schema["recipeYield"], "4 servings")
        self.assertNotIn("totalTime", schema)
        self.assertEqual(schema["recipeIngredient"], ingredients)
        self.assertEqual([step["text"] for step in schema["recipeInstructions"]], directions)
        for label in (
            "Brown the bell peppers.",
            "Cook the onion and aromatics.",
            "Build the tomato masala.",
            "Pressure-cook the lentils and carrots.",
            "Finish the masala.",
            "Add lemon and serve.",
        ):
            self.assertIn(f"<strong>{label}</strong>", recipe_html)
        self.assertIn(
            ("Tell me how it went", "mailto:kindgalley@gmail.com?subject=" + quote("The Kind Galley: " + title, safe="")),
            document.link_texts,
        )
        self.assertEqual(
            document.images[0]["src"],
            "/the-kind-galley/images/web/green-lentil-masala.png.webp",
        )
        web_image = SITE / "images" / "web" / "green-lentil-masala.png.webp"
        self.assertLess(web_image.stat().st_size, 400_000)
        with Image.open(web_image) as photo:
            self.assertEqual(photo.format, "WEBP")

        recipe_href = f"/the-kind-galley/recipes/{slug}/"
        indian_collection = Document(SITE / "collections" / "indian-inspired" / "index.html")
        self.assertTrue(any(title in text and href == recipe_href for text, href in indian_collection.link_texts))
        search_html = (SITE / "recipes" / "index.html").read_text()
        self.assertIn(f'href="{recipe_href}"', search_html)
        self.assertIn('data-search="instant pot green lentil masala with carrots and peppers', search_html)

    def test_homepage_photographic_cover_keeps_live_text_and_fallback(self):
        homepage = (SITE / "index.html").read_text()
        document = Document(homepage)
        hero = homepage.split('<section class="hero"', 1)[1].split("</section>", 1)[0]
        self.assertIn("--hero-image: url('/the-kind-galley/images/web/cover.png.webp')", homepage)
        self.assertIn({"rel": "preload", "as": "image", "href": "/the-kind-galley/images/web/cover.png.webp",
                       "fetchpriority": "high"}, document.head_links)
        self.assertTrue(Path("images/cover.png").is_file())
        self.assertIn("A collection for the table", hero)
        self.assertIn("<h1>The Kind Galley</h1>", hero)
        self.assertIn("Vegetarian recipes from Iain’s kitchen.", hero)
        self.assertIn(
            '<p class="hero-author">By <a href="/the-kind-galley/about-the-cook/">Iain Melchizedek</a>, '
            'who also publishes <a href="https://livedhistory.org/">LivedHistory</a>.</p>',
            hero,
        )
        self.assertIn(('Explore the recipes', '/the-kind-galley/recipes/'), document.link_texts)
        self.assertIn(("Iain Melchizedek", "/the-kind-galley/about-the-cook/"), document.link_texts)
        self.assertIn(("LivedHistory", "https://livedhistory.org/"), document.link_texts)
        website = json.loads(document.json)
        self.assertEqual(website["@type"], "WebSite")
        self.assertEqual(website["name"], "The Kind Galley")
        self.assertEqual(website["url"], f"{BASE}/")
        self.assertEqual(website["description"], "Vegetarian recipes by Iain Melchizedek.")
        self.assertEqual(website["author"]["@type"], "Person")
        self.assertEqual(website["author"]["@id"], f"{BASE}/about-the-cook/#person")
        self.assertEqual(website["author"]["name"], "Iain Melchizedek")
        self.assertEqual(website["author"]["url"], f"{BASE}/about-the-cook/")
        self.assertEqual(website["author"]["sameAs"], ["https://iainmelchizedek.link/", "https://livedhistory.org/", "https://livedhistory.org/about/"])
        css = Path("assets/style.css").read_text()
        self.assertIn("background-color: var(--sea-glass)", css)
        self.assertIn("background-size: cover", css)
        self.assertIn("background-repeat: no-repeat", css)
        self.assertIn(".hero { background: white !important; }", css)
        self.assertNotIn("<img", hero)

    def test_informational_pages_and_footer_copy(self):
        footer = [
            "Original writing © 2027 Iain Melchizedek.",
            'Designed and deployed by <a href="https://safe-passage-strategies.com/">Safe Passage Strategies</a>.',
            'Built with <a href="https://github.com/clarklab/chowdown">Chowdown</a> · <a href="https://github.com/clarklab/chowdown/blob/gh-pages/LICENSE">Chowdown license</a>',
        ]
        homepage = (SITE / "index.html").read_text()
        recipe = next(SITE.glob("recipes/*/index.html")).read_text()
        for document in (homepage, recipe):
            for line in footer:
                self.assertIn(line, document)
            self.assertNotIn("All rights reserved", document)
            parsed = Document(document)
            self.assertIn(("Disclaimer", "/the-kind-galley/disclaimer/"), parsed.link_texts)
        pages = list(SITE.rglob("*.html"))
        self.assertTrue(pages)
        for page in pages:
            with self.subTest(page=str(page)):
                text = page.read_text()
                parsed = Document(text)
                if page.name != GOOGLE_FILENAME:
                    self.assertEqual(parsed.hrefs.count("/the-kind-galley/privacy/"), 1)
                for href in parsed.hrefs:
                    self.assertNotIn("utm_source", unquote(href).casefold())
                if page.name != GOOGLE_FILENAME:
                    footer_text = text.split('<footer class="site-footer">', 1)[1].split("</footer>", 1)[0]
                    positions = [footer_text.index(line) for line in footer]
                    self.assertEqual(positions, sorted(positions))
        disclaimer = (SITE / "disclaimer" / "index.html").read_text()
        about = (SITE / "about-the-cook" / "index.html").read_text()
        disclaimer_paragraphs = [
            "The Kind Galley publishes vegetarian recipes for home cooks. Whether to make one, and whom to serve it to, is your decision.",
            "Nearly every recipe here was made in an Instant Pot, under pressure or on its slow-cook setting. Cooking times and yields are estimates. Your pot, your altitude and your vegetables may each hold a different opinion, and none of them will consult you first. If you adapt a recipe to a stovetop or an oven, the times no longer apply, and the adaptation is yours.",
            "If anyone eating the dish has a food allergy or dietary restriction, check every ingredient label, including those for substitutions, and take precautions against allergen cross-contact. You are responsible for handling, cooking, and storing food safely.",
            "Follow the manufacturer's instructions for your appliance. The steam leaving the valve during a release has no interest in your hand. Open the lid only after the pressure has fully released; the lid will usually insist.",
            "You prepare these recipes at your own risk. To the extent permitted by law, Iain Melchizedek disclaims liability for injury, illness, property damage, or other loss arising from the preparation or use of any recipe published on The Kind Galley.",
        ]
        disclaimer_source = [
            paragraph.replace("\\'", "'")
            for paragraph in Path("disclaimer.md").read_text().split("---", 2)[2].strip().split("\n\n")
        ]
        self.assertEqual(disclaimer_source, disclaimer_paragraphs)
        self.assertEqual(
            [paragraph for paragraph in disclaimer_paragraphs if "oven" in paragraph.casefold()],
            [disclaimer_paragraphs[1]],
        )
        disclaimer_text = " ".join(" ".join(Document(disclaimer).text).split())
        position = -1
        for paragraph in disclaimer_paragraphs:
            next_position = disclaimer_text.find(paragraph, position + 1)
            self.assertGreater(next_position, position, paragraph)
            position = next_position
        self.assertIn("An appetite will suffice.", about)
        about_document = Document(about)
        self.assertEqual(about_document.title, "About Iain Melchizedek | The Kind Galley")
        self.assertEqual(about_document.canonical, f"{BASE}/about-the-cook/")
        self.assertIn(("LivedHistory", "https://livedhistory.org/"), about_document.link_texts)
        self.assertIn(
            "Should you want a galley of your own, I can help you set one up. Details are on the Recipe Site Setup.",
            " ".join(" ".join(about_document.text).split()).replace(" .", "."),
        )
        self.assertIn(("Recipe Site Setup", "/the-kind-galley/recipe-site-setup/"), about_document.link_texts)
        self.assertNotIn(("Author profile", "https://iainmelchizedek.link/"), about_document.link_texts)
        self.assertEqual(about.count('<meta name="description" content="Vegetarian recipes from Iain’s kitchen.">'), 1)
        self.assertIn("<em>koans, short stories, and creative pieces drawn from real encounters and lived experience</em>", about)
        self.assertEqual(len(about_document.images), 1)
        self.assertEqual(about_document.images[0]["src"], "/the-kind-galley/images/web/portrait.png.webp")
        self.assertEqual(about_document.images[0]["alt"], "Iain Melchizedek holding a small dog.")
        image = about_document.images[0]
        with Image.open(SITE / image["src"].removeprefix("/the-kind-galley/")) as portrait:
            self.assertEqual((int(image["width"]), int(image["height"])), portrait.size)
            self.assertEqual(portrait.format, "WEBP")
        self.assertEqual(image["loading"], "eager")
        self.assertEqual(image["fetchpriority"], "high")
        preload = {"rel": "preload", "as": "image", "href": image["src"], "fetchpriority": "high"}
        self.assertIn(preload, about_document.head_links)
        css = Path("assets/profile.css").read_bytes()
        self.assertEqual((SITE / "assets/profile.css").read_bytes(), css)
        version = hashlib.sha256(css).hexdigest()[:16]
        profile_stylesheet = {"rel": "stylesheet", "href": f"/the-kind-galley/assets/profile.css?v={version}"}
        self.assertIn(profile_stylesheet, about_document.head_links)
        for page in SITE.rglob("*.html"):
            if page != SITE / "about-the-cook" / "index.html":
                self.assertNotIn(preload, Document(page).head_links, str(page))
                self.assertNotIn(profile_stylesheet, Document(page).head_links, str(page))
        profile = json.loads(about_document.json)
        self.assertEqual(profile["@type"], "ProfilePage")
        self.assertEqual(profile["url"], f"{BASE}/about-the-cook/")
        self.assertEqual(profile["mainEntity"]["@type"], "Person")
        self.assertEqual(profile["mainEntity"]["@id"], f"{BASE}/about-the-cook/#person")
        self.assertEqual(profile["mainEntity"]["url"], f"{BASE}/about-the-cook/")
        self.assertEqual(profile["mainEntity"]["sameAs"], ["https://iainmelchizedek.link/", "https://livedhistory.org/", "https://livedhistory.org/about/"])
        self.assertEqual(profile["mainEntity"]["image"], f"{BASE}/images/portrait.png")
        self.assertNotIn("noindex", about.casefold())

        setup = (SITE / "recipe-site-setup" / "index.html").read_text()
        setup_document = Document(setup)
        self.assertIn("<h1>Set up your own recipe website</h1>", setup)
        self.assertIn("Would you like a place to publish your own recipes? I offer technical consulting on setting up Chowdown and deploying a recipe website to GitHub Pages. I can help you organize your recipes, connect the site to your own repository, and publish it so you can maintain it yourself.", setup)
        self.assertIn('For setup and deployment inquiries, email me at <a href="mailto:iain@iainconsulting.com">iain@iainconsulting.com</a>.', setup)
        self.assertIn(("iain@iainconsulting.com", "mailto:iain@iainconsulting.com"), setup_document.link_texts)
        self.assertNotIn("managed hosting", setup.casefold())
        self.assertNotIn("price", setup.casefold())
        footer_nav = Document(homepage).nav_links["Footer navigation"]
        self.assertIn(("Disclaimer", "/the-kind-galley/disclaimer/"), footer_nav)
        self.assertIn(("Privacy", "/the-kind-galley/privacy/"), footer_nav)
        self.assertNotIn(("About the Cook", "/the-kind-galley/about-the-cook/"), footer_nav)
        privacy = (SITE / "privacy" / "index.html").read_text()
        privacy_document = Document(privacy)
        privacy_text = " ".join(" ".join(privacy_document.text).split()).replace(" .", ".")
        self.assertIn("<h1>Privacy</h1>", privacy)
        self.assertEqual(
            [href for text, href in privacy_document.link_texts if text in (
                "Google Privacy Policy", "Microsoft Privacy Statement"
            )],
            ["https://policies.google.com/privacy", "https://privacy.microsoft.com/privacystatement"],
        )
        for paragraph in [
            "The Kind Galley is a recipe site. It has no accounts, no comments and nothing to sign up for. It does measure how the site is used.",
            "When you visit, Google Analytics and Microsoft Clarity may record how you use the site: pages viewed, how you arrived, approximate location (such as city or region), device and browser type, and on-page activity such as scrolling and clicks. Clarity may also record session replays, with text you type and other sensitive content masked by default. These services use cookies or similar technologies.",
            "To understand which recipes people read and how the site can be improved.",
            "Google and Microsoft process this data under their own privacy policies: Google Privacy Policy and Microsoft Privacy Statement. GitHub, which hosts the site, may keep standard server logs.",
            "You can turn analytics off for this site with the switch below. Your choice is saved in your browser; if you clear your browser data, you may need to set it again. If your browser sends a Global Privacy Control signal, analytics stay off automatically.",
            "If you email kindgalley@gmail.com, your message and address are used to read and reply to it.",
            "This page may be updated. The date below shows the current version.",
            "Effective December 4, 2026.",
        ]:
            self.assertIn(paragraph, privacy_text)
        self.assertIn("Analytics on this site", privacy)
        self.assertIn('role="switch"', privacy)
        for heading in ("What is collected", "Why", "Who processes it", "Your choices", "Email", "Changes"):
            self.assertIn(f">{heading}</h2>", privacy)

    def test_about_cook_paragraphs_are_inserted_without_changing_existing_copy(self):
        source = Path("about-the-cook.md").read_text().split("---", 2)[2].strip().split("\n\n")
        self.assertEqual(source, [
            "I am Iain Melchizedek. I eat vegetarian meals. The distinction between what I do and who I am is intentional.",
            "For much of my life, I went back and forth between eating meat and abstaining from it. About two years ago, following a period of profound conscious transformation, my heightened sensory awareness changed my relationship with food. When eating meat, I began to perceive what I could only describe as the fear of the animal. Eventually, my body refused to entertain the matter further.",
            "This is neither a moral judgment of those who eat meat nor an invitation to debate their dinner.",
            "My study of Hindu philosophy and my relationships with people of Indian culture introduced me to an extraordinary variety of vegetarian cuisine. These influences, combined with the ingredients and culinary traditions I grew up with within the American system, became the foundation of my own cooking.",
            "I cook for one, and nearly everything here is made in an Instant Pot, either under pressure or on its slow-cook setting. A household of one, run without codependency, turns out to be well served by a single pot with a lid that locks.",
            "The prep is still mine to do. What the pot teaches is time. Much like grilling, you can't control the heat as you go, so you learn how each vegetable answers to the minutes. A sweet potato and a zucchini do not keep the same schedule. Getting to know the pot has become part science and, admittedly, part fun.",
            "The Kind Galley emerged from necessity, curiosity, experimentation, and the occasional need to rescue vegetables from an uncertain future.",
            "These are the meals I make, enjoy, and consider worth sharing. No dietary allegiance, philosophical conversion, or declaration of identity is required.",
            "An appetite will suffice.",
            "I also publish [LivedHistory](https://livedhistory.org/), where I share *koans, short stories, and creative pieces drawn from real encounters and lived experience*.",
            "Away from the pot, I keep a daily practice of breath and meditation, and I record it in the [Yoga Sadhana Tracker](https://iainamosmelchizedek.github.io/yoga-sadhana-tracker-v2/), an app I designed to hold it.",
            "Should you want a galley of your own, I can help you set one up. Details are on the [Recipe Site Setup]({{ '/recipe-site-setup/' | relative_url }}).",
        ])


if __name__ == "__main__":
    unittest.main()
