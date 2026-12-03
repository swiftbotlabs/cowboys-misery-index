# The Cowboys Misery Index

How miserable has it been to be a Dallas Cowboys fan since 2000? Every NFL game since 2000, measured, and compared with the other 31 franchises.

**Live:** https://apps.swiftbotlab.workers.dev/cowboys-misery/

- **56 regular-season wins for every playoff win** (224 and 4, 2000-2025), fifth-worst of all 32 franchises, and the worst of any team with a winning regular-season record.
- **The playoff graveyard:** all 10 playoff losses, 7 by one score, 4 at home, 4 as the betting favourite; six 12-win seasons, four ended in the first playoff game. Each links to its box score.
- **False hope, then the crash:** win-share curves of every season; 5 started 5-2 or better and ended without a playoff win.
- **Blown leads** (nflverse play-by-play win probability): 36 losses after holding 80%+ for 3+ plays (13 at 90%+), 21st of 32: Dallas doesn't collapse more often than most, it collapses at the worst moments (all 13 listed with box scores).
- **The December fade:** 55% before December, 49% after; only Denver fades more.
- **0 conference title games** since the 1995 season; 28 of 32 franchises have reached one since 2000.
- **The Misery Index:** four parts (expectation, payoff, heartbreak, false hope), each a percentile across all 32 franchises. Dallas is #1 (77/100, ahead of the Packers 70 and Colts 69); re-ranked under 81 different weightings it is #1 in 56 and never below #6.
- Other sports: Red Sox, Cubs, Knicks, Maple Leafs.

## Data
- Game results, playoff rounds and closing point spreads: [nflverse/nfldata](https://github.com/nflverse/nfldata) `data/games.csv` (every NFL game since 1999). Seasons 2000-2025; relocated franchises merged (OAK->LV, SD->LAC, STL->LA). The 2026 season in progress is shown but not counted.
- Box scores linked from each playoff loss: Pro-Football-Reference.
- Other-sport facts: Wikipedia lists of World Series, NBA and Stanley Cup champions (linked on the page).

## Rebuild
```sh
python3 blown.py            # streams nflverse play-by-play 2000-2025 (one season at a time, a few MB of RAM) -> data/blown.json
python3 analyze.py          # downloads games.csv into data/ (not committed), writes site/data.json
python3 build.py            # writes site/index.html: every number, table and chart is in the HTML (inline SVG), no JavaScript
cd site && python3 -m http.server 8000
```
No tracking, no scripts. MIT licence.

## Your Cowboys life (v3)

`life.py` builds the "Your Cowboys life" card: pick the season you became a fan, and see the playoff wins, playoff exits, dead leads,
conference title games and Super Bowls you got, next to fans of the 31 other franchises who started the same year (relocations merged).
It is computed from `data/games.csv` and the blown-lead list in `site/data.json`. The page holds the full card for 2000 and a table for
five start years without JavaScript; a small inline script recomputes the card for any year (2000-2025). `site/life.check.json` holds
the Python twin's numbers for every year, which the browser test compares against.
