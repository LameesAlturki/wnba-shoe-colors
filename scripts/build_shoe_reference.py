"""Step 4: put everything about each shoe in one table, data/shoe_reference.csv."""
from collections import Counter

from common import DATA, RAW, read_csv, write_csv


def confidence(label, pixels):
    """How well the color label and the pixel measurement agree.

    high   = same answer on white vs. not white, and same main color if it's not white
    medium = same on white vs. not white only (or there was no thumbnail to measure)
    low    = they disagree on white vs. not white
    """
    if not pixels:
        return "medium"
    not_white = label["shoe_color"] == "Not white"
    if not_white != (pixels["pixel_shoe_color"] == "Not white"):
        return "low"
    if not_white and label["main_color"] != pixels["pixel_main_color"]:
        return "medium"
    return "high"


def main():
    by_shoe = lambda name: {r["colorway_id"]: r for r in read_csv(RAW / name)}
    labels = by_shoe("shoe_color_labels.csv")
    measured = by_shoe("shoe_pixel_colors.csv")
    details = by_shoe("shoe_details.csv")
    worn = read_csv(RAW / "shoes_worn_by_game.csv")
    times_worn = Counter(r["colorway_id"] for r in worn)
    names = {r["colorway_id"]: r["shoe_name"] for r in worn}
    assert set(names) == set(labels), "every shoe that was worn needs a color label"

    rows = []
    for shoe, label in labels.items():
        pixels, info = measured.get(shoe, {}), details.get(shoe, {})
        rows.append({
            "colorway_id": shoe,
            "shoe_name": names[shoe],
            "shoe_color": label["shoe_color"],
            "main_color": label["main_color"],
            "labeled_by": label["labeled_by"],
            "confidence": confidence(label, pixels),
            "pixel_shoe_color": pixels.get("pixel_shoe_color", ""),
            "pixel_main_color": pixels.get("pixel_main_color", ""),
            "white_share": pixels.get("white_share", ""),
            "listed_color": info.get("listed_color", ""),
            "sku": info.get("sku", ""),
            "release_date": info.get("release_date", ""),
            "player_games": times_worn[shoe],
            "source_url": f"https://www.colendri.com/shoes/{shoe}/",
        })
    write_csv(DATA / "shoe_reference.csv", rows)
    print(len(rows), "shoes,", dict(Counter(r["confidence"] for r in rows)))


if __name__ == "__main__":
    main()
