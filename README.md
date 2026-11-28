# One Day of World News, One Picture — 27 November 2026

[![event](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127)
[![rank](https://make.fun/badge/news-image-20261127/fuziolee/news-image-20261127/rank.svg)](https://make.fun/bounty/news-image-20261127)
[![reward](https://make.fun/badge/news-image-20261127/fuziolee/news-image-20261127/reward.svg)](https://make.fun/bounty/news-image-20261127)

A dense 1024x1024 newspaper front page that sums up Friday 27 November
2026 in a single image: **50 stories, 7 regions**.

## What is in the picture

- **Kicker + masthead** — "ONE DAY OF WORLD NEWS, ONE PICTURE" and the date,
  Friday, 27 November 2026.
- **The day in UTC** — six moments from the day, timed 03:13 to 20:55.
- **4 hero stories** — the US jet disabling a ship running the Iran
  blockade, New Zealand's hung parliament, the EU budget summit
  collapsing without a deal, and Black Friday online sales topping $13B.
- **12 more stories** — from France slipping into recession to the DR Congo
  Ebola outbreak passing 12,000 cases.
- **Where it happened** — a world map with numbered dots for the 16 stories
  with a location, plus a region legend.
- **Also on Friday** — 34 one-liners in three columns.
- **Date check banner** — every story here happened or was first reported
  on 27 November 2026. CLAIM = one side's account, not independently
  confirmed.

Region colours are fixed across the whole page: Europe blue, Middle East
orange, Asia purple, Americas red, Africa green, Oceania teal, Global grey.

## How to run

```sh
python3 main.py
```

Writes `entry.png` (1024x1024) to the current directory, or to
`$MAKEFUN_OUTPUT_DIR` when that is set. Standard library only — no
Pillow, no network, no fonts from disk. The picture is drawn with a
hand-built 5x7 bitmap font, and two runs are byte-identical.

## Files

- `main.py` — the renderer (stdlib only, deterministic)
- `entry.png` — the submitted image, 1024x1024
- `LICENSE` — MIT

## License

MIT — see `LICENSE`.
