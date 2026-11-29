# The Cowboys Misery Index

How miserable has it been to be a Dallas Cowboys fan since 2000? Every NFL game since 2000, measured, and compared with the other 31 franchises.

**Live:** https://apps.swiftbotlab.workers.dev/cowboys-misery/

- **56 regular-season wins for every playoff win** (224 and 4, 2000-2025), fifth-worst of all 32 franchises, and the worst of any team with a winning regular-season record.
- **The playoff graveyard:** all 10 playoff losses, 7 by one score, 4 at home, 4 as the betting favourite; six 12-win seasons, four ended in the first playoff game. Each links to its box score.
- **False hope, then the crash:** win-share curves of every season; 5 started 5-2 or better and ended without a playoff win.
- **The December fade:** 55% before December, 49% after; only Denver fades more.
- **0 conference title games** since the 1995 season; 28 of 32 franchises have reached one since 2000.
- **The Misery Index:** four parts (expectation, payoff, heartbreak, false hope), each a percentile across all 32 franchises. Dallas is #1 (77/100); re-ranked under 81 different weightings it is #1 in 45 and never below #6.
- Other sports: Red Sox, Cubs, Knicks, Maple Leafs.

## Data
- Game results, playoff rounds and closing point spreads: [nflverse/nfldata](https://github.com/nflverse/nfldata) `data/games.csv` (every NFL game since 1999). Seasons 2000-2025; relocated franchises merged (OAK->LV, SD->LAC, STL->LA). The 2026 season in progress is shown but not counted.
- Box scores linked from each playoff loss: Pro-Football-Reference.
- Other-sport facts: Wikipedia lists of World Series, NBA and Stanley Cup champions (linked on the page).

## Rebuild
```sh
python3 analyze.py          # downloads games.csv into data/ (not committed), writes site/data.json
cd site && python3 -m http.server 8000
```
The page is one static `index.html` + `data.json`, no build step, no tracking. MIT licence.
