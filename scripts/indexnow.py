"""Notify IndexNow of changed deployed pages and persist only successful batches."""

import base64
import hashlib
import json
import os
from pathlib import Path
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

ORIGIN = "https://iainamosmelchizedek.github.io"
BASE = "/the-kind-galley"
KEY = "bd3af498dc5dbf2874dd956fe8af1ece"
KEY_URL = f"{ORIGIN}{BASE}/{KEY}.txt"
GOOGLE_FILENAME = "google5462567198b330d1.html"
GOOGLE_URL = f"{ORIGIN}{BASE}/{GOOGLE_FILENAME}"
GOOGLE_DIGEST = "928611e5a1dfe210a310b77248be2645f16c4b408905c5fe83608c0db2ce1489"
API = "https://api.github.com"
STATE_PATH = ".indexnow/state.json"
STATE_BRANCH = "indexnow-state"


def request(url, method="GET", data=None, headers=None):
    """Return HTTP status and bytes, raising on HTTP or network failure."""
    payload = None if data is None else json.dumps(data).encode()
    request_headers = {"Accept": "application/vnd.github+json", "User-Agent": "The-Kind-Galley"}
    if payload is not None:
        request_headers["Content-Type"] = "application/json"
    request_headers.update(headers or {})
    with urllib.request.urlopen(urllib.request.Request(url, data=payload, headers=request_headers, method=method), timeout=30) as response:
        return response.status, response.read()


def page_hashes(site):
    """Map sitemap URLs to hashes of the corresponding rendered HTML files."""
    root = ET.parse(site / "sitemap.xml").getroot()
    result = {}
    for element in root.findall("{http://www.sitemaps.org/schemas/sitemap/0.9}url/{http://www.sitemaps.org/schemas/sitemap/0.9}loc"):
        url = element.text
        prefix = ORIGIN + BASE + "/"
        if not url or not url.startswith(prefix):
            raise ValueError(f"Sitemap URL outside production site: {url}")
        relative = url[len(prefix):]
        path = site / relative / "index.html" if not relative or relative.endswith("/") else site / relative
        if not path.is_file() or path.suffix != ".html":
            raise ValueError(f"Sitemap URL has no rendered HTML: {url}")
        result[url] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def changed_urls(previous, current):
    """Return new, changed, and removed URLs in deterministic order."""
    return sorted(url for url in previous.keys() | current.keys() if previous.get(url) != current.get(url))


def verify_public_pages(current):
    """Wait for each deployed page to match its rendered artifact before notifying."""
    for url, expected in current.items():
        last_error = "content differs"
        for attempt in range(8):
            try:
                status, content = request(url)
                if status == 200 and hashlib.sha256(content).hexdigest() == expected:
                    break
                last_error = f"HTTP {status} or content differs"
            except (urllib.error.HTTPError, urllib.error.URLError, OSError) as error:
                last_error = str(error)
            if attempt < 7:
                time.sleep(10)
        else:
            raise RuntimeError(f"Deployed page does not match the build: {url}: {last_error}")


def log_summary(text):
    """Write a status and submitted URLs to the workflow summary when available."""
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as file:
            file.write("```\n" + text + "\n```\n")


def github(method, path, data=None):
    """Call the repository API with the workflow token."""
    token = os.environ["GITHUB_TOKEN"]
    repo = os.environ["GITHUB_REPOSITORY"]
    return request(f"{API}/repos/{repo}/{path}", method, data, {"Authorization": f"Bearer {token}"})


def read_state():
    """Read the last successful state, or return an empty state for first publication."""
    try:
        _, body = github("GET", f"contents/{STATE_PATH}?ref={STATE_BRANCH}")
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return {}, None
        raise
    file = json.loads(body)
    return json.loads(base64.b64decode(file["content"])), file["sha"]


def save_state(current, sha):
    """Save a successfully notified state on a branch that does not trigger deployment."""
    if sha is None:
        try:
            github("POST", "git/refs", {"ref": f"refs/heads/{STATE_BRANCH}", "sha": os.environ["GITHUB_SHA"]})
        except urllib.error.HTTPError as error:
            if error.code != 422:
                raise
    data = {"message": "Record successful IndexNow notification", "branch": STATE_BRANCH,
            "content": base64.b64encode(json.dumps(current, sort_keys=True, indent=2).encode()).decode()}
    if sha is not None:
        data["sha"] = sha
    github("PUT", f"contents/{STATE_PATH}", data)


def notify(site):
    """Verify the public key, submit changes, and retain prior state on failure."""
    status, content = request(GOOGLE_URL)
    if status != 200 or hashlib.sha256(content).hexdigest() != GOOGLE_DIGEST:
        raise ValueError(f"Google verification file failed public check: {GOOGLE_URL} returned {status} or altered content")
    log_summary(f"Google verification file: HTTP {status}; original contents verified.")
    status, content = request(KEY_URL)
    if status != 200 or content.decode().strip() != KEY:
        raise ValueError(f"IndexNow key verification failed: {KEY_URL} returned {status} or incorrect content")
    current = page_hashes(site)
    verify_public_pages(current)
    previous, sha = read_state()
    urls = changed_urls(previous, current)
    if not urls:
        return "IndexNow: no changed URLs.\n"
    try:
        status, _ = request("https://api.indexnow.org/indexnow", "POST",
                            {"host": "iainamosmelchizedek.github.io", "key": KEY, "keyLocation": KEY_URL, "urlList": urls})
    except urllib.error.HTTPError as error:
        log_summary(f"IndexNow: HTTP {error.code}\n" + "\n".join(urls))
        raise
    if status not in (200, 202):
        log_summary(f"IndexNow: HTTP {status}\n" + "\n".join(urls))
        raise ValueError(f"IndexNow returned unexpected status {status}")
    label = "Submitted" if status == 200 else "Received — key validation pending"
    summary = f"IndexNow: {status} {label}\n" + "\n".join(urls) + "\n"
    log_summary(summary)
    save_state(current, sha)
    return None


if __name__ == "__main__":
    try:
        summary = notify(Path("_site"))
    except Exception as error:
        message = f"IndexNow failed; the prior state remains available for retry: {error}\n"
        log_summary(message)
        raise
    if summary:
        log_summary(summary)
