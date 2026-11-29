#!/usr/bin/env python3
"""Blown leads from nflverse play-by-play win probability (nflfastR model, column home_wp), seasons 2000-2025.
For every game: the highest win probability each team reached and on how many plays it held; a "blown lead" = a team reached >= 80% (and, separately, >= 90%) and lost.
Streams each season's csv.gz (only two columns kept), so it runs in a few MB of RAM. Writes data/blown.json. Usage: blown.py [first last]"""
import csv, gzip, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'data', 'blown.json')
URL = 'https://github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_{}.csv.gz'
csv.field_size_limit(10**7)
a, b = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (2000, 2025)
res = json.load(open(OUT)) if os.path.exists(OUT) else {}
for y in range(a, b + 1):
    if str(y) in res: continue
    tmp = os.path.join(HERE, 'data', f'pbp_{y}.csv.gz'); subprocess.run(['curl', '-sfL', '--retry', '3', '--max-time', '600', '-o', tmp, URL.format(y)], check=True)
    games = {}
    with gzip.open(tmp, 'rt', newline='') as f:
        r = csv.reader(f); h = next(r); gi, wi = h.index('game_id'), h.index('home_wp')
        for row in r:
            w = row[wi]
            if w in ('', 'NA'): continue
            w = float(w); g = games.setdefault(row[gi], [1.0, 0.0, 0, 0, 0, 0])
            if w < g[0]: g[0] = w
            if w > g[1]: g[1] = w
            g[2] += w >= 0.8; g[3] += w <= 0.2; g[4] += w >= 0.9; g[5] += w <= 0.1
    os.remove(tmp)
    res[str(y)] = {k: [round(v[0], 4), round(v[1], 4), *v[2:]] for k, v in games.items()}   # [min home_wp, max home_wp, plays home>=.8, <=.2, >=.9, <=.1]
    json.dump(res, open(OUT, 'w')); print(y, len(games), flush=True)
