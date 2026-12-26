# WNBA Shoe Colors 2026

What color shoes did every player wear in every game of the 2026 WNBA season?

This repo turns that question into data: 353 games, 7,022 player appearances and 725 different shoes. It's meant for questions like: how common are white shoes? Do some teams match more than others? Who changes pairs every night?

Inspired by the [WNBA Data](https://wnbadata.beehiiv.com/bio) bounties from [madbro206](https://github.com/madbro206).

```mermaid
---
config:
  theme: base
  themeVariables:
    pie1: "#2563eb"
    pie2: "#93c5fd"
    pie3: "#e2e8f0"
    pieOpacity: "1"
    pieTitleTextColor: "#6b7280"
    pieSectionTextColor: "#000000"
    pieLegendTextColor: "#6b7280"
---
pie showData
    title Shoes worn in 2026, by player appearance
    "Not white" : 5424
    "Mostly white" : 919
    "White" : 678
```

## Data Sources

- [Colendri](https://www.colendri.com) for the shoe each player wore, plus the product photos and shoe details
- ESPN box scores for who played, who started and for how long ([games by date](https://site.api.espn.com/apis/site/v2/sports/basketball/wnba/scoreboard?dates=20260924), [box score for one game](https://site.api.espn.com/apis/site/v2/sports/basketball/wnba/summary?event=401857218))
- [WNBA Stats](https://stats.wnba.com) and WNBA.com for game replays, plus published game photos, for the labels made by humans
- Human labels collected through the [WNBA Data](https://wnbadata.beehiiv.com/bio) bounty

## Method

Luckily players wear the same shoes again and again, and there are many commonly worn shoes, so instead of judging 7,022 blurry player-in-game-shoe, I identify the shoe first, then label each of the 725 shoes once from a clear product photo.

```mermaid
flowchart TD
    A[Who played in each game] --> C[Shoe worn by each player in each game]
    B[Shoe listed for each player] --> C
    C --> D[725 different shoes]
    D --> E[Label the color once from the product photo]
    D --> F[Measure the colors in the photo pixels]
    E --> G{Do they agree on white?}
    F --> G
    G -->|Yes| H[Use the label]
    G -->|No| I[Use the label but with a confidence flag]
    H --> J[Apply to every game the shoe was worn in]
    I --> J
    J --> K[Compare with labels made by humans]
    classDef default stroke:#2563eb
```

The photo were labeled by an AI model (Claude Opus 5.6) looking at numbered photos without the shoe names. The pixel measurement is a separate script that acts as a second opinion to flag confidence and call for human verification.

### What counts as white?

```mermaid
flowchart LR
    A[How much of the upper is white?] -->|90% or more| B[White]
    A -->|50 to 90%| C[Mostly white]
    A -->|Less than 50%| D[Not white]
    C --> E[Main color]
    D --> E
    classDef default stroke:#2563eb
```
Only the upper part of the shoe counts withoud considering the sole or the laces. Also a shoe is considered "multicolor" when no single color covers 40% of it.

## Human labels vs methodology

The last step is checking the methodology against humans. The methodology gives a color by having the AI model look at the shoe's product photo. Separately, 507 rows have a human label. Comparing the two on 128 of those rows, from seven games that weren't used to work out the methodology, shows:

| Question | How often they gave the same answer |
|---|---|
| Is the shoe white? (mostly white counts as white) | 121 of 128 (95%) |
| Is it white, mostly white or not white? | 118 of 128 (92%) |
| If both said not white, what is its main color? | 76 of 94 (81%) |

so, the methodology is good at telling white shoes from the rest. However, it matches humans less often on the exact color of a shoe that isn't white, such as one side saying blue and the other green, or a human calling a shoe multicolor when the AI considers it mostly gray.

When the AI model and the pixel measurement disagree on whether a shoe is white, the row keeps the AI's answer and is marked `borderline_white` in the `flags` column, so it can be checked by hand. Rows labeled by a human keep the human's answer instead.

[METHOD.md](METHOD.md) has the full rules, limits and flags.

## Use

Everything is in one table, `data/shoe_colors_full.csv`, with one row per player per game:

```python
import pandas as pd

df = pd.read_csv("data/shoe_colors_full.csv")

# which teams wear the most white?
print(pd.crosstab(df["team"], df["shoe_color"], normalize="index").round(2))
```
## Rebuild

```bash
pip install -r requirements.txt
cd scripts

# download the pages and photos, and measure the colors (up to an hour the first time)
python fetch_games.py
python fetch_shoes.py
python measure_shoe_colors.py

# build the table and test it (about a minute, works without the steps above)
python build_shoe_reference.py
python build_dataset.py
python evaluate.py
```
