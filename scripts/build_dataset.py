"""Step 5: build the full dataset.

Takes the human labels, adds the shoe and color for every other row,
and writes data/shoe_colors_full.csv.

Human labels are never overwritten.
"""
import datetime as dt
import gzip
import json
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

from common import CACHE, DATA, HUMAN_LABELS, RAW, name_key, read_csv, write_csv

ESPN = "https://site.api.espn.com/apis/site/v2/sports/basketball/wnba/"
MAIN_COLORS = {"Black", "Gray", "Blue", "Green", "Yellow", "Orange", "Red", "Pink",
               "Purple", "Brown", "Multicolor", "Other"}
BRANDS = {"nike": "Nike", "adidas": "adidas", "jordan": "Jordan", "air jordan": "Jordan", "puma": "Puma",
          "new balance": "New Balance", "eqlz": "EQLZ", "xero": "Xero", "under armour": "Under Armour",
          "reebok": "Reebok", "anta": "Anta", "skechers": "Skechers", "converse": "Converse",
          "curry": "Curry Brand", "holo": "HOLO"}


def espn(path, name):
    """Call the ESPN API, or reuse the saved answer from last time."""
    file = CACHE / "espn" / name
    if not file.exists():
        req = urllib.request.Request(ESPN + path, headers={"Accept-Encoding": "gzip"})
        raw = urllib.request.urlopen(req, timeout=20).read()
        file.write_bytes(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw)
    return json.loads(file.read_text())


def load_box_score(game_id):
    #Who played, who started, and for how long.
    data = espn(f"summary?event={game_id}", f"{game_id}.json")
    game = data["header"]["competitions"][0]
    teams = {t["homeAway"]: t["team"]["location"] for t in game["competitors"]}
    # a night game shows up as the next day for my timezone (ESPN times are in UTC). 5 hours back just incase to fix this
    start = dt.datetime.fromisoformat(game["date"].replace("Z", "+00:00")) - dt.timedelta(hours=5)

    players = {}
    for team in data["boxscore"]["players"]:
        for a in team["statistics"][0]["athletes"]:
            if a.get("stats") and not a.get("didNotPlay"):
                players[team["team"]["location"], name_key(a["athlete"]["displayName"])] = {
                    "id": a["athlete"]["id"], "starter": int(bool(a.get("starter"))), "minutes": a["stats"][0]}
    return (start.date().isoformat(), teams["away"], teams["home"]), {
        "id": game_id,
        "season_type": "regular" if data["header"]["season"]["type"] == 2 else "postseason",
        "players": players,
    }


def load_games(dates):
    (CACHE / "espn").mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(8) as pool:
        days = [d.replace("-", "") for d in dates]
        boards = pool.map(lambda d: espn("scoreboard?dates=" + d, f"sb{d}.json"), days)
        ids = {e["id"] for board in boards for e in board["events"] if e["status"]["type"]["completed"]}
        return dict(pool.map(load_box_score, sorted(ids)))


def load_shoes_worn():
    """date -> game page -> player -> shoe"""
    worn = defaultdict(lambda: defaultdict(dict))
    for r in read_csv(RAW / "shoes_worn_by_game.csv"):
        worn[r["date"]][r["game_url"]][name_key(r["player"])] = r["colorway_id"]
    return worn


def find_flags(row, color, main, shoe, date):
    """List anything about this row that deserves a second look."""
    flags = []
    human = bool(row["Shoe color"])
    image = shoe.get("labeled_by") == "image"
    if not color:
        flags.append("no_color")
    if color == "Not white" and not main:
        flags.append("missing_main_color")
    if main and main not in MAIN_COLORS:
        flags.append("nonstandard_main_color")
    if human and image:
        if (shoe["shoe_color"] == "Not white") != (color == "Not white"):
            flags.append("human_and_image_disagree_on_white")
        elif color == "Not white" and main and shoe["main_color"] != main:
            flags.append("human_and_image_disagree_on_main_color")
    if not human and image and shoe["confidence"] == "low":
        flags.append("borderline_white")
    if shoe.get("release_date", "") > date:
        flags.append("worn_before_listed_release")
    return ";".join(flags)


def main():
    form = [{k: (v or "").strip() for k, v in r.items()} for r in read_csv(HUMAN_LABELS)]
    iso_date = lambda r: dt.datetime.strptime(r["Date"], "%b %d, %Y").date().isoformat()
    games = load_games(sorted({iso_date(r) for r in form}))
    worn = load_shoes_worn()
    shoes = {r["colorway_id"]: r for r in read_csv(DATA / "shoe_reference.csv")}
    slug = lambda team: team.lower().replace(" ", "-")

    full = []
    for row in form:
        date, player = iso_date(row), name_key(row["Player"])
        away, home = row["Matchup"].split(" at ")
        game = games[date, away, home]
        stats = game["players"][row["Team"], player]
        # exactly one page should match, if not this line fails 
        [url] = [u for u in worn[date] if slug(away) in u and slug(home) in u]
        shoe = shoes.get(worn[date][url].get(player), {})

        # a human label always wins over the image label
        if row["Shoe color"]:
            color, main_color = row["Shoe color"], row["Main color"]
        else:
            color, main_color = shoe.get("shoe_color", ""), shoe.get("main_color", "")
        # some shoes were labeled by a person, and that label is reused in every game
        by_human = row["Shoe color"] or shoe.get("labeled_by") == "human"
        image = shoe if shoe.get("labeled_by") == "image" else {}

        name = shoe.get("shoe_name") or row["Shoe brand/model"]
        full.append({
            "game_number": row["Game #"],
            "espn_game_id": game["id"],
            "date": date,
            "season_type": game["season_type"],
            "away_team": away,
            "home_team": home,
            "team": row["Team"],
            "opponent": home if row["Team"] == away else away,
            "is_home": int(row["Team"] == home),
            "player": row["Player"],
            "espn_player_id": stats["id"],
            "starter": stats["starter"],
            "minutes": stats["minutes"],
            "shoe_color": color,
            "main_color": main_color,
            # one color per row
            "dominant_color": "White" if color in ("White", "Mostly white") else main_color,
            "label_source": "human" if by_human else "image" if color else "",
            "human_shoe_color": row["Shoe color"],
            "human_main_color": row["Main color"],
            "image_shoe_color": image.get("shoe_color", ""),
            "image_main_color": image.get("main_color", ""),
            "image_confidence": image.get("confidence", ""),
            "brand": next((b for start, b in BRANDS.items() if name.lower().startswith(start)), ""),
            "shoe_name": name,
            "colorway_id": shoe.get("colorway_id", ""),
            "sku": shoe.get("sku", ""),
            "listed_color": shoe.get("listed_color", ""),
            "release_date": shoe.get("release_date", ""),
            "game_url": url,
            "shoe_url": shoe.get("source_url", ""),
            "human_link": row["Photo or video link"],
            "human_shoe_text": row["Shoe brand/model"],
            "flags": find_flags(row, color, main_color, shoe, date),
        })

    # no duplicates; one row per player per game
    assert len({(r["espn_game_id"], r["espn_player_id"]) for r in full}) == len(form)
    write_csv(DATA / "shoe_colors_full.csv", full)

    print(len(full), "rows,", len(games), "games")
    for column in ("label_source", "shoe_color", "main_color", "brand"):
        print(column, dict(Counter(r[column] for r in full).most_common()))
    print("flags", dict(Counter(f for r in full for f in r["flags"].split(";") if f)))


if __name__ == "__main__":
    main()
