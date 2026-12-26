# Method

How the colors were decided, how well that worked, and what to watch out for. For an overview, see the [README](README.md).

## Color rules

The sole, laces and socks are ignored only the upper part of the shoe is considered.

| Shoe color | Rule |
|---|---|
| White | At least 90% of the upper is white or off-white. Small logos are fine |
| Mostly white | White is the biggest color, 50 to 90% |
| Not white | Less than 50% white |

- **Main color** is the biggest color that isn't white.
- **Silver and metallic** count as Gray.
- **Coral** goes under Pink or Orange, whichever is closer.
- **Multicolor** is only for shoes where no color covers 40% of the upper.

Human labels were made before these rules existed and were left as they are, so a few don't follow them exactly.

## Steps

1. **Rows.** Each row is a player who appeared in a game. All 353 games were checked against ESPN box scores.
2. **Shoes.** Each game was matched to its Colendri page, and each player to the shoe listed there.
3. **Colors.** An AI model (Claude Opus 5.6) labeled 722 shoes from numbered product photos, without seeing the shoe names or the human labels next to them.
4. **Second opinion.** A script measured the share of each color in the photo. It doesn't change labels, it only sets the confidence.
5. **Final table.** 507 rows use human labels, kept as they are. The other 6,514 use the image labels.

## Accuracy

Games 1 and 3 were used while working out the method, so they're left out. That leaves 128 rows from seven games that have both a human label and an image label:

| Compared on | Agreement |
|---|---|
| White or mostly white vs. not white | 121/128 (95%) |
| White vs. mostly white vs. not white | 118/128 (92%) |
| Main color, when both say not white | 76/94 (81%) |

`scripts/evaluate.py` reproduces these numbers.

As another check, Colendri lists its own color for 388 of the image labeled shoes. The two agree on white vs. not white for 367 of them (95%).

## Limits

- **Humans get it wrong sometimes too.** The scores above show how often the AI and humans agreed, not how often the AI was right. I also didn't pick the seven games at random, so other games could score a bit differently.
- **Rows that use the AI's color weren't checked against game video.** Those colors come from product photos only.
- **A wrong shoe means a wrong color.** If Colendri lists the wrong shoe for a player, the color will probably be off too. Custom paint jobs and mid-game shoe changes don't show up either.
- **Low confidence doesn't always mean wrong.** The pixel script often mistakes shadows or cream on a white shoe for gray, so a lot of those shoes are probably labeled fine.

## Confidence and flags

**Confidence** tells you how well the AI and the pixel script agreed on a shoe. It's in the `image_confidence` column, and it's blank when the AI didn't label the shoe.

| Confidence | What it means |
|---|---|
| `high` | They agree on whether the shoe is white, and on the main color if it isn't |
| `medium` | They agree on whether it's white, but not on the main color (or there was no photo to measure) |
| `low` | They don't agree on whether it's white |

**Flags** mark rows that are worth a second look. Most rows don't have any, and a row can have more than one.

| Flag | What it means |
|---|---|
| `borderline_white` | The AI and the pixel script don't agree on whether the shoe is white, and no human labeled the row |
| `human_and_image_disagree_on_white` | A human and the AI don't agree on whether it's white. The human's answer is used |
| `human_and_image_disagree_on_main_color` | They agree it isn't white, but picked different main colors. The human's answer is used |
| `worn_before_listed_release` | The player wore it before its release date. It could be an early pair, or the wrong shoe |
| `missing_main_color` | The shoe isn't white, but nobody wrote down its main color |
| `nonstandard_main_color` | The main color isn't on the usual list, like Coral |
| `no_color` | No shoe was found for this player, so there's no color |
