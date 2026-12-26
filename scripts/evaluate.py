"""Step 6: compare the image labels with the human labels.

Games 1 and 3 are left out because they were used to work out the method
"""
from common import DATA, read_csv

SETUP_GAMES = {"1", "3"}

def main():
    rows = [r for r in read_csv(DATA / "shoe_colors_full.csv")
            if r["label_source"] == "human" and r["game_number"] not in SETUP_GAMES]
    white_split = three_way = with_main = 0
    for r in rows:
        human, image = r["human_shoe_color"], r["image_shoe_color"]
        same_split = (human == "Not white") == (image == "Not white")
        white_split += same_split
        three_way += human == image
        with_main += same_split and (human != "Not white" or r["human_main_color"] == r["image_main_color"])

    print(len(rows), "human labeled rows")
    for name, hits in [("white or mostly white vs. not white", white_split),
                       ("white / mostly white / not white", three_way),
                       ("white split + main color if not white", with_main)]:
        print(f"{name}: {hits}/{len(rows)} ({hits / len(rows):.0%})")

if __name__ == "__main__":
    main()
