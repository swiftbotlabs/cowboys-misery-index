#!/usr/bin/env python3
"""Preseason win totals (the betting market's over/under on regular-season wins), 2000-2025, all franchises.
Primary source: Pro-Football-Reference 'Preseason Odds' season pages (years/<Y>/preseason_odds.htm), cached HTML in CACHE.
Cross-check: nflverse/nfldata data/win_totals.csv (2003-2020). Writes data/win_totals_2000_2025.csv:
season,team,line,sb_odds,source,nflverse_line. Usage: wintotals.py [CACHE_DIR (default ./cache)] [NFLVERSE_CSV]"""
import csv, os, re, sys, html
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'cache')
NFLV = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'data', 'nflverse_win_totals.csv')
# PFR team codes -> nflverse codes (relocations merged as in analyze.py)
PFR = {'crd': 'ARI', 'atl': 'ATL', 'rav': 'BAL', 'buf': 'BUF', 'car': 'CAR', 'chi': 'CHI', 'cin': 'CIN', 'cle': 'CLE', 'dal': 'DAL', 'den': 'DEN',
       'det': 'DET', 'gnb': 'GB', 'htx': 'HOU', 'clt': 'IND', 'jax': 'JAX', 'kan': 'KC', 'ram': 'LA', 'sdg': 'LAC', 'rai': 'LV', 'mia': 'MIA',
       'min': 'MIN', 'nwe': 'NE', 'nor': 'NO', 'nyg': 'NYG', 'nyj': 'NYJ', 'phi': 'PHI', 'pit': 'PIT', 'sea': 'SEA', 'sfo': 'SF', 'tam': 'TB',
       'oti': 'TEN', 'was': 'WAS'}
FR = {'OAK': 'LV', 'SD': 'LAC', 'STL': 'LA'}
ROW = re.compile(r'<tr[^>]*>(.*?)</tr>', re.S)
def cell(row, stat):
    m = re.search(r'data-stat="%s"[^>]*>(.*?)</t[dh]>' % stat, row, re.S)
    return html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip() if m else ''
nflv = {}
if os.path.exists(NFLV):
    for r in csv.DictReader(open(NFLV)): nflv[(int(r['season']), FR.get(r['team'], r['team']))] = float(r['line'])
out = []
for y in range(2000, 2026):
    p = os.path.join(CACHE, f'pfr_years_{y}_preseason_odds_htmhtml')
    if not os.path.exists(p): print('MISSING', y); continue
    h = open(p).read(); i = h.find('id="preseason_odds"'); tb = h[i:h.find('</table>', i)]
    n = 0
    for row in ROW.findall(tb):
        m = re.search(r'href="/teams/([a-z]{3})/(\d{4})\.htm"', row)
        if not m or int(m.group(2)) != y: continue
        team = PFR[m.group(1)]; ou = cell(row, 'over_under'); sb = cell(row, 'sb_odds').replace('+', '')
        src = f'https://www.pro-football-reference.com/years/{y}/preseason_odds.htm'
        line = float(ou) if re.fullmatch(r'\d{1,2}(\.\d)?', ou) else 0.0
        if not 1 <= line <= 15:   # PFR blank or 0: fall back to nflverse if it has the season, else leave the team-season out
            if (y, team) in nflv: line = nflv[(y, team)]; src = 'https://github.com/nflverse/nfldata/blob/master/data/win_totals.csv'
            else: print('no line', y, team, repr(ou)); continue
            print('fallback', y, team, line)
        assert 1 <= line <= 15, (y, team, line)
        out.append({'season': y, 'team': team, 'line': line, 'sb_odds': sb if re.fullmatch(r'\d{2,6}', sb) else '',
                    'source': src, 'nflverse_line': nflv.get((y, team), '')})
        n += 1
    print(y, n)
w = csv.DictWriter(open(os.path.join(HERE, 'data', 'win_totals_2000_2025.csv'), 'w', newline=''), fieldnames=list(out[0]))
w.writeheader(); w.writerows(out)
both = [r for r in out if r['nflverse_line'] != '']
diff = [r for r in both if abs(r['line'] - r['nflverse_line']) > 0.01]
print('rows', len(out), 'cross-checked vs nflverse', len(both), 'differ', len(diff))
for r in diff[:40]: print('  diff', r['season'], r['team'], 'pfr', r['line'], 'nflverse', r['nflverse_line'])
