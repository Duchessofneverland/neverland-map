import json
import re
import time
from pathlib import Path
from html.parser import HTMLParser
from urllib.request import Request, urlopen
from urllib.parse import urlsplit, urlencode
from xml.etree import ElementTree as ET
from datetime import datetime, timedelta, timezone

SITE = "https://www.duchessofneverland.com"
OUTPUT = Path("navigation/excerpts.json")


class ExcerptParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        if tag in ("p", "br", "div", "li"):
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag in ("p", "div", "li"):
            self.parts.append(" ")


def clean_excerpt(value):
    if not isinstance(value, str):
        return ""

    parser = ExcerptParser()
    parser.feed(value)
    return re.sub(r"\s+", " ", "".join(parser.parts)).strip()


def fetch(url):
    request = Request(
        url,
        headers={
            "User-Agent": "DuchessOfNeverland-ContentSync/1.0"
        }
    )

    time.sleep(0.5)

    with urlopen(request, timeout=45) as response:
        return response.read()


def fetch_json(url):
    return json.loads(fetch(url))


def normalize_path(url):
    return urlsplit(url).path.rstrip("/")


def get_articles():
    root = ET.fromstring(fetch(SITE + "/sitemap.xml"))
    articles = {}

    for entry in root.findall(".//{*}url"):
        url = entry.findtext("{*}loc", "")
        modified = entry.findtext("{*}lastmod", "")
        path = normalize_path(url)

        if not path.startswith("/home/"):
            continue

        if path.startswith((
            "/home/tag/",
            "/home/category/",
            "/home/author/"
        )):
            continue

        if modified:
            articles[path] = modified

    if not articles:
        raise RuntimeError("No articles found in sitemap")

    return articles


def save_item(item, articles, records):
    path = normalize_path(item.get("fullUrl", ""))

    if path not in articles:
        return

    records[path] = {
        "excerpt": clean_excerpt(item.get("excerpt", "")),
        "lastmod": articles[path]
    }


def collect_blog(articles, records):
    offset = None
    seen = set()

    for page in range(200):
        params = {"format": "json"}

        if offset is not None:
            params["offset"] = offset

        url = SITE + "/home?" + urlencode(params)
        data = fetch_json(url)

        items = data.get("items")

        if not isinstance(items, list):
            raise RuntimeError("Blog items unavailable")

        for item in items:
            save_item(item, articles, records)

        print(
            f"Page {page + 1}: "
            f"{len(records)} articles collected"
        )

        pagination = data.get("pagination", {})

        if not pagination.get("nextPage"):
            return

        offset = pagination.get("nextPageOffset")

        if offset is None or offset in seen:
            raise RuntimeError("Invalid pagination offset")

        seen.add(offset)

    raise RuntimeError("Pagination limit reached")


def refresh_article(path, articles, records):
    data = fetch_json(
        SITE + path + "?format=json"
    )

    candidates = []

    if isinstance(data.get("item"), dict):
        candidates.append(data["item"])

    if isinstance(data.get("items"), list):
        candidates.extend(data["items"])

    if data.get("fullUrl"):
        candidates.append(data)

    for item in candidates:
        if normalize_path(item.get("fullUrl", "")) == path:
            save_item(item, articles, records)
            return True

    return False


def main():
    articles = get_articles()
    records = {}

    if OUTPUT.exists():
        previous = json.loads(
            OUTPUT.read_text(encoding="utf-8")
        )
        records = previous.get("items", {})

    if not records:
        # First run: collect the blog in batches.
        collect_blog(articles, records)

    else:
        # Later runs: refresh new or recently updated articles.
        recent = (
            datetime.now(timezone.utc) - timedelta(days=2)
        ).date().isoformat()

        for path, modified in articles.items():
            previous = records.get(path, {})

            needs_update = (
                path not in records
                or previous.get("lastmod") != modified
                or modified[:10] >= recent
            )

            if needs_update:
                try:
                    if refresh_article(path, articles, records):
                        print(f"Updated: {path}")
                    else:
                        print(f"Excerpt unavailable: {path}")

                except Exception as error:
                    print(f"Could not update {path}: {error}")

    # Remove articles that no longer appear in the sitemap.
    records = {
        path: record
        for path, record in records.items()
        if path in articles
    }

    if not records:
        raise RuntimeError("No excerpt records collected")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    temporary = OUTPUT.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(
            {"items": records},
            ensure_ascii=False,
            indent=2,
            sort_keys=True
        ) + "\n",
        encoding="utf-8"
    )

    temporary.replace(OUTPUT)

    print(f"Saved {len(records)} article records")


if __name__ == "__main__":
    main()
