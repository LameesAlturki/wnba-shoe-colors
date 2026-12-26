"""Step 1: get the shoe each player wore in each 2026 WNBA game.

Downloads the Colendri game pages and shoe thumbnails into .cache/,
then writes data/raw/shoes_worn_by_game.csv.
"""
import html
import re
import threading
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from common import CACHE, RAW, write_csv

SITE = "https://www.colendri.com"
PAGES = CACHE / "colendri"
WORKERS = 3  # keep this low, it's a small site
stop = threading.Event()


def fetch(url, path):
    """Download url to path unless we already have it. Returns an error message, or None if all good."""
    if path.exists() and path.stat().st_size:
        return None
    if stop.is_set():
        return f"skipped {url}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "open-source-shoe-color-research"})
        path.write_bytes(urllib.request.urlopen(req, timeout=20).read())
    except urllib.error.HTTPError as e:
        #stop everything instead of hammering the website
        if e.code in (403, 429, 503):
            stop.set()
        return f"{e.code} {url}"
    except OSError as e:
        return f"{e} {url}"


def fetch_all(jobs):
    with ThreadPoolExecutor(WORKERS) as pool:
        errors = [e for e in pool.map(lambda job: fetch(*job), jobs) if e]
    print(f"{len(jobs)} files, {len(errors)} errors", errors[:5])


def parse_player(block):
    """Pull the player, shoe and thumbnail out of one player row on a game page."""
    player = re.search(r'game-player-row-name"\s*>\s*([^<]+?)\s*<', block)[1]
    row = {"player": html.unescape(player), "colorway_id": "", "shoe_name": ""}
    link = re.search(r'<a\s+href="/shoes/([^"]+?)/"\s+class="game-player-row-shoe"\s*>(.*?)</a>', block, re.S)
    if not link:
        return row, None
    row["colorway_id"] = link[1]
    name = re.search(r"<strong>\s*(.*?)\s*</strong>", link[2], re.S)
    if name:
        row["shoe_name"] = html.unescape(name[1])
    image = re.search(r'src="([^"]+)"', link[2])
    return row, image and image[1]


def main():
    for folder in ("games", "img"):
        (PAGES / folder).mkdir(parents=True, exist_ok=True)

    # get only WNBA 2026 from sitemap
    sitemap = PAGES / "sitemap-games.xml"
    fetch_all([(SITE + "/sitemap-games.xml", sitemap)])
    urls = sorted(set(re.findall(r"<loc>([^<]+/games/wnba-[^<]+-2026-\d\d-\d\d-\d+/)</loc>", sitemap.read_text())))
    pages = {url: PAGES / "games" / (url.strip("/").split("/")[-1] + ".html") for url in urls}
    fetch_all(list(pages.items()))

    rows, thumbnails = [], {}
    for url, page in pages.items():
        if not page.exists():
            continue
        date = re.search(r"-(2026-\d\d-\d\d)-\d+/$", url)[1]
        blocks = re.findall(r'<article class="game-player-row">(.*?)</article>', page.read_text(encoding="utf-8"), re.S)
        for block in blocks:
            row, image = parse_player(block)
            if image:
                thumbnails[row["colorway_id"]] = image
            rows.append({"date": date, "game_url": url, **row})
    write_csv(RAW / "shoes_worn_by_game.csv", rows)

    fetch_all([(SITE + src, PAGES / "img" / (shoe + ".webp")) for shoe, src in thumbnails.items()])
    print(len(rows), "player rows,", len({r["colorway_id"] for r in rows}), "different shoes")


if __name__ == "__main__":
    main()
