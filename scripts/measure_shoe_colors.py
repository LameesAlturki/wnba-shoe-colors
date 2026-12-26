"""Step 3: measure how much of each color is on a shoe, straight from the pixels.

This doesn't decide the final color. It's a second opinion on the labels in
shoe_color_labels.csv, to know which ones to double check
Writes data/raw/shoe_pixel_colors.csv.
"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw

from common import CACHE, RAW, write_csv

IMAGES = CACHE / "colendri/img"
COLORS = ["White", "Gray", "Black", "Red", "Orange", "Yellow", "Green", "Blue", "Purple", "Pink", "Brown"]
BACKGROUND = (255, 0, 254)  # a color no shoe will have

# hue ranges in degrees
HUES = [(0, 14, "Red"), (14, 42, "Orange"), (42, 72, "Yellow"), (72, 172, "Green"), (172, 252, "Blue"),
        (252, 292, "Purple"), (292, 345, "Pink"), (345, 361, "Red")]


def upper_mask(shoe):
    """Keep only the upper: in each column, drop the bottom 25% of the shoe height (the sole)."""
    rows = np.where(shoe)[0]
    top, bottom = np.percentile(rows, [1, 99])
    sole = 0.25 * (bottom - top)
    upper = np.zeros_like(shoe)
    for x in range(shoe.shape[1]):
        column = np.where(shoe[:, x])[0]
        if len(column):
            upper[column[0]:max(column[0] + 1, int(column[-1] - sole)), x] = True
    return upper & shoe


def color_shares(path):
    image = Image.open(path).convert("RGBA")
    # Just removing white pixels would erase white shoes too so filling the background from the corner in
    canvas = Image.new("RGB", (image.width + 4, image.height + 4), "white")
    canvas.paste(image, (2, 2), image)
    ImageDraw.floodfill(canvas, (0, 0), BACKGROUND, thresh=14)

    shoe = ~(np.asarray(canvas) == BACKGROUND).all(2)
    if shoe.sum() < 500:
        return None
    hsv = np.asarray(canvas.convert("HSV")).astype(float)[upper_mask(shoe)]
    hue, sat, val = hsv[:, 0] * 360 / 255, hsv[:, 1] / 255, hsv[:, 2] / 255

    # cutoffs were picked by eye on these product photos
    label = np.full(hue.shape, "", dtype="<U6")
    for low, high, name in HUES:
        label[(hue >= low) & (hue < high)] = name
    label[(label == "Red") & (sat < .62) & (val > .65)] = "Pink"
    label[(label == "Orange") & (val < .60)] = "Brown"
    label[sat < .13] = "Gray"
    label[(sat < .13) & (val >= .80)] = "White"
    label[val < .27] = "Black"
    return {color: float((label == color).mean()) for color in COLORS}


def main():
    files = sorted(IMAGES.glob("*.webp"))
    with ProcessPoolExecutor(4) as pool:
        results = list(pool.map(color_shares, files, chunksize=20))

    rows = []
    for file, shares in zip(files, results):
        if shares is None:
            continue
        white = shares["White"]
        rows.append({
            "colorway_id": file.stem,
            "pixel_shoe_color": "White" if white >= .9 else "Mostly white" if white >= .5 else "Not white",
            "pixel_main_color": max(COLORS[1:], key=shares.get),
            **{color.lower() + "_share": round(share, 3) for color, share in shares.items()},
        })
    write_csv(RAW / "shoe_pixel_colors.csv", rows)
    print(len(rows), "shoes measured")


if __name__ == "__main__":
    main()
