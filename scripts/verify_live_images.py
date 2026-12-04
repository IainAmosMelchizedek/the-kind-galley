"""Verify deployed displayed and structured-data images match their built files."""

import hashlib
import json
import mimetypes
from pathlib import Path
import re
import time
from urllib.error import URLError
from urllib.parse import unquote, urljoin, urlparse
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

ORIGIN = "https://iainamosmelchizedek.github.io"
BASE_PATH = "/the-kind-galley/"
SITE = Path("_site")
MAX_DISPLAY_BYTES = 400_000


class RecipeData(HTMLParser):
    """Extract image references and structured data from one rendered page."""

    def __init__(self):
        super().__init__()
        self.in_json = False
        self.in_site_header = False
        self.json = ""
        self.images = []
        self.background_images = []

    def handle_starttag(self, tag, attrs):
        if tag == "header" and dict(attrs).get("class") == "site-header":
            self.in_site_header = True
        style = dict(attrs).get("style", "")
        match = re.search(r"--hero-image:\s*url\(['\"]?([^'\")]+)", style)
        if match:
            self.background_images.append(match.group(1))
        if tag == "img" and not self.in_site_header:
            image = dict(attrs).get("src")
            if image:
                self.images.append(image)
        if tag == "script" and dict(attrs).get("type") == "application/ld+json":
            self.in_json = True

    def handle_data(self, data):
        if self.in_json:
            self.json += data

    def handle_endtag(self, tag):
        if tag == "header":
            self.in_site_header = False
        if tag == "script":
            self.in_json = False


def image_urls():
    """Collect displayed and structured-data images from every sitemap page."""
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
        for image in document.background_images + document.images:
            url = urljoin(page_url, image.replace(" ", "%20"))
            parsed = urlparse(url)
            if (parsed.scheme != "https" or parsed.netloc != urlparse(ORIGIN).netloc
                    or not parsed.path.startswith(BASE_PATH + "images/web/")
                    or not parsed.path.lower().endswith(".webp")):
                raise ValueError(f"Displayed photo is not a local WebP: {url}")
            path = SITE / unquote(parsed.path.removeprefix(BASE_PATH))
            if path.stat().st_size > MAX_DISPLAY_BYTES:
                raise ValueError(f"Displayed photo exceeds {MAX_DISPLAY_BYTES} bytes: {url}")
            urls.add(url)
            original_path = parsed.path.replace(BASE_PATH + "images/web/", BASE_PATH + "images/", 1).removesuffix(".webp")
            urls.add(ORIGIN + original_path)
        if document.json:
            structured_data = json.loads(document.json)
            if structured_data.get("@type") == "Recipe" and structured_data.get("image"):
                urls.add(structured_data["image"])
            if structured_data.get("@type") == "ProfilePage":
                image = structured_data.get("mainEntity", {}).get("image")
                if image:
                    urls.add(image)
    return sorted(urls)


def verify_image(url):
    """Fetch an image and compare its content and media type with the build."""
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.netloc != urlparse(ORIGIN).netloc or not parsed.path.startswith(BASE_PATH + "images/"):
        raise ValueError(f"Image URL outside the production image directory: {url}")
    path = SITE / unquote(urlparse(url).path.removeprefix(BASE_PATH))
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
