"""Step 2: get the details of every shoe that was worn (SKU, listed color, release date).

Writes data/raw/shoe_details.csv. Not every shoe has every field.
"""
import html
import re

from common import RAW, read_csv, write_csv
from fetch_games import PAGES, SITE, fetch_all


def page_lines(text):
    """Turn a page into its visible lines of text."""
    text = re.sub(r"<(script|style).*?</\1>", " ", text, flags=re.S)
    text = html.unescape(re.sub(r"<[^>]+>", "\n", text))
    return [line.strip() for line in text.split("\n") if line.strip()]


def value_after(lines, label):
    # on the page each value sits right under its label
    return next((value for name, value in zip(lines, lines[1:]) if name == label), "")


def main():
    (PAGES / "shoes").mkdir(parents=True, exist_ok=True)
    names = {r["colorway_id"]: r["shoe_name"] for r in read_csv(RAW / "shoes_worn_by_game.csv") if r["colorway_id"]}
    pages = {shoe: PAGES / "shoes" / (shoe + ".html") for shoe in sorted(names)}
    fetch_all([(f"{SITE}/shoes/{shoe}/", page) for shoe, page in pages.items()])

    rows = []
    for shoe, page in pages.items():
        if not page.exists():
            continue
        text = page.read_text(encoding="utf-8")
        lines = page_lines(text)
        image = re.search(r'src="(/media/shoes/\d+/[^"]+)"', text)
        rows.append({
            "colorway_id": shoe,
            "shoe_name": names[shoe],
            "sku": value_after(lines, "SKU"),
            "listed_color": value_after(lines, "Color"),
            "release_date": value_after(lines, "Release"),
            "image": image[1] if image else "",
        })
    write_csv(RAW / "shoe_details.csv", rows)
    print(len(rows), "shoes")


if __name__ == "__main__":
    main()
