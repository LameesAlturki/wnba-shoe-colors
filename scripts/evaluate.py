"""Step 6: compare the image labels with the human labels.

Games 1 and 3 are left out because they were used to work out the method
"""
from common import DATA, read_csv

SETUP_GAMES = {"1", "3"}

def main():
    # only rows with both a human label and an image label
    rows = [r for r in read_csv(DATA / "shoe_colors_full.csv")
            if r["human_shoe_color"] and r["image_shoe_color"] and r["game_number"] not in SETUP_GAMES]
    white_split = three_way = both_not_white = same_main = 0
    for r in rows:
        human, image = r["human_shoe_color"], r["image_shoe_color"]
        white_split += (human == "Not white") == (image == "Not white")
        three_way += human == image
        # main color only matters when both say the shoe isn't white
        if human == image == "Not white":
            both_not_white += 1
            same_main += r["human_main_color"] == r["image_main_color"]

    print(len(rows), "human labeled rows")
    for name, hits, total in [("white or mostly white vs. not white", white_split, len(rows)),
                              ("white / mostly white / not white", three_way, len(rows)),
                              ("main color when both say not white", same_main, both_not_white)]:
        print(f"{name}: {hits}/{total} ({hits / total:.0%})")

if __name__ == "__main__":
    main()
