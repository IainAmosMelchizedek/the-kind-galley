"""Verify deployed recipe images match their built files."""

import hashlib
import json
import mimetypes
from pathlib import Path
import time
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

ORIGIN = "https://iainamosmelchizedek.github.io"
BASE_PATH = "/the-kind-galley/"
SITE = Path("_site")


class RecipeData(HTMLParser):
    """Extract Recipe JSON-LD from one rendered HTML document."""

    def __init__(self):
        super().__init__()
        self.in_json = False
        self.json = ""

    def handle_starttag(self, tag, attrs):
        if tag == "script" and dict(attrs).get("type") == "application/ld+json":
            self.in_json = True

    def handle_data(self, data):
        if self.in_json:
            self.json += data

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_json = False


def image_urls():
    """Yield distinct image URLs referenced by rendered recipe JSON-LD."""
    namespace = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    root = ET.parse(SITE / "sitemap.xml").getroot()
    urls = set()
    for location in root.findall(f"{namespace}url/{namespace}loc"):
        page_url = location.text
        prefix = ORIGIN + BASE_PATH
        if not page_url or not page_url.startswith(prefix):
            raise ValueError(f"Sitemap URL outside the production site: {page_url}")
        local_page = SITE / page_url[len(prefix):] / "index.html"
        document = RecipeData()
        document.feed(local_page.read_text(encoding="utf-8"))
        if document.json:
            recipe = json.loads(document.json)
            if recipe.get("@type") == "Recipe" and recipe.get("image"):
                urls.add(recipe["image"])
    return sorted(urls)


def verify_image(url):
    """Fetch an image and compare its content and media type with the build."""
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.netloc != urlparse(ORIGIN).netloc or not parsed.path.startswith(BASE_PATH + "images/"):
        raise ValueError(f"Image URL outside the production image directory: {url}")
    path = SITE / parsed.path.removeprefix(BASE_PATH)
    expected_hash = hashlib.sha256(path.read_bytes()).digest()
    expected_type, _ = mimetypes.guess_type(path.name)
    if not expected_type or not expected_type.startswith("image/"):
        raise ValueError(f"Unrecognized image type: {path}")
    last_error = "no response"
    for attempt in range(8):
        try:
            request = Request(url, headers={"User-Agent": "The-Kind-Galley"})
            with urlopen(request, timeout=30) as response:
                body = response.read()
                content_type = response.headers.get_content_type()
                if response.status == 200 and content_type == expected_type and hashlib.sha256(body).digest() == expected_hash:
                    return
                last_error = f"HTTP {response.status}, content type {content_type}, or bytes differ"
        except (URLError, OSError) as error:
            last_error = str(error)
        if attempt < 7:
            time.sleep(10)
    raise RuntimeError(f"Live image verification failed for {url}: {last_error}")


if __name__ == "__main__":
    for image_url in image_urls():
        verify_image(image_url)
        print(f"Verified live image: {image_url}")
