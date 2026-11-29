#!/usr/bin/env python3
"""Cowboys misery metrics from nflverse/nfldata games.csv (every NFL game since 1999). Writes site/data.json. Seasons 2000-2025 are
complete; 2026 is the season in progress (to the last played game). Franchises are merged across moves (OAK->LV, SD->LAC, STL->LA)."""
import csv, json, collections, os, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = 'https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv'
CSV = os.path.join(HERE, 'data', 'games.csv')
if not os.path.exists(CSV):
    os.makedirs(os.path.dirname(CSV), exist_ok=True); urllib.request.urlretrieve(SRC, CSV)
R = list(csv.DictReader(open(CSV)))
FR = {'OAK': 'LV', 'SD': 'LAC', 'STL': 'LA'}
fr = lambda t: FR.get(t, t)
G = [r for r in R if 2000 <= int(r['season']) <= 2025 and r['home_score'] != '']
NOW = [r for r in R if r['season'] == '2026' and r['home_score'] != '' and r['game_type'] == 'REG']
POST = ['WC', 'DIV', 'CON', 'SB']
def side(r, t):
    h = fr(r['home_team']) == t
    us, them = (int(r['home_score']), int(r['away_score'])) if h else (int(r['away_score']), int(r['home_score']))
    sp = float(r['spread_line']) if r['spread_line'] not in ('', 'NA') else None   # home perspective: >0 = home favoured
    fav = None if sp is None or sp == 0 else (sp > 0) == h
    return us, them, fav, h
teams = sorted({fr(r['home_team']) for r in G})
BL = json.load(open(os.path.join(HERE, 'data', 'blown.json')))   # from blown.py: game_id -> [min home_wp, max home_wp]
def peak(r, t):
    v = BL.get(r['season'], {}).get(r['game_id'])
    if not v: return None
    # (peak, plays at >= 80%, plays at >= 90%). A lead counts only if it held for 3+ plays: single-play spikes in old pbp are noise.
    return (v[1], v[2], v[4]) if fr(r['home_team']) == t else (1 - v[0], v[3], v[5])
T = {}
for t in teams:
    seasons = collections.defaultdict(lambda: {'w': 0, 'l': 0, 't': 0, 'pw': 0, 'pl': 0, 'rounds': [], 'early': [0, 0], 'late': [0, 0], 'curve': []})
    playoff_losses = []; blown = []; games_n = 0; losses_n = 0
    for r in G:
        if t not in (fr(r['home_team']), fr(r['away_team'])): continue
        s = seasons[int(r['season'])]; us, them, fav, home = side(r, t)
        games_n += 1; pk = peak(r, t)
        if us < them:
            losses_n += 1
            if pk is not None and pk[1] >= 3:
                blown.append({'season': int(r['season']), 'type': r['game_type'], 'date': r['gameday'], 'opp': fr(r['home_team'] if not home else r['away_team']),
                              'score': f"{us}-{them}", 'peak': round(pk[0], 3), 'p90': pk[2] >= 3, 'home': home, 'pfr': r['pfr']})
        if r['game_type'] == 'REG':
            k = 'w' if us > them else 'l' if us < them else 't'; s[k] += 1
            s['curve'].append(1 if us > them else 0.5 if us == them else 0)
            m = int(r['gameday'][5:7]); bucket = s['late'] if m in (12, 1) else s['early']
            bucket[0 if us > them else 1] += 1 if us != them else 0
        else:
            s['rounds'].append(r['game_type'])
            if us > them: s['pw'] += 1
            else:
                s['pl'] += 1
                playoff_losses.append({'season': int(r['season']), 'round': r['game_type'], 'date': r['gameday'], 'opp': fr(r['home_team'] if not home else r['away_team']),
                                       'score': f"{us}-{them}", 'margin': them - us, 'favoured': fav, 'home': home, 'pfr': r['pfr']})
    reg_w = sum(s['w'] for s in seasons.values()); reg_g = sum(s['w'] + s['l'] + s['t'] for s in seasons.values())
    pw = sum(s['pw'] for s in seasons.values()); pl = sum(s['pl'] for s in seasons.values())
    apps = [y for y, s in seasons.items() if s['rounds']]
    con = sum(1 for s in seasons.values() if 'CON' in s['rounds']); sb = sum(1 for s in seasons.values() if 'SB' in s['rounds'])
    titles = sum(1 for y, s in seasons.items() if 'SB' in s['rounds'] and s['pl'] == 0)
    big = [y for y, s in seasons.items() if s['w'] >= 12]
    big_nothing = [y for y in big if seasons[y]['pw'] == 0]
    # false hope: at least 5-2 after 7 games, then no playoff win
    hope = [y for y, s in seasons.items() if len(s['curve']) >= 7 and sum(s['curve'][:7]) >= 5 and s['pw'] == 0]
    ew = sum(s['early'][0] for s in seasons.values()); el = sum(s['early'][1] for s in seasons.values())
    lw = sum(s['late'][0] for s in seasons.values()); ll = sum(s['late'][1] for s in seasons.values())
    T[t] = {'reg_w': reg_w, 'reg_pct': round(reg_w / reg_g, 3), 'po_w': pw, 'po_l': pl, 'apps': len(apps), 'con': con, 'sb': sb, 'titles': titles,
            'seasons12': len(big), 'seasons12_no_po_win': len(big_nothing), 'hope_crash': len(hope), 'hope_years': sorted(hope),
            'early_pct': round(ew / max(1, ew + el), 3), 'late_pct': round(lw / max(1, lw + ll), 3),
            'fav_po_losses': sum(1 for x in playoff_losses if x['favoured']), 'home_po_losses': sum(1 for x in playoff_losses if x['home']),
            'one_score_po_losses': sum(1 for x in playoff_losses if x['margin'] <= 8),
            'games': games_n, 'losses': losses_n, 'blown80': len(blown), 'blown90': sum(1 for x in blown if x['p90']),
            'blown_po': sum(1 for x in blown if x['type'] != 'REG'), 'blown': blown,
            'wins_per_po_win': round(reg_w / pw, 1) if pw else None, 'playoff_losses': playoff_losses,
            'seasons': {y: {k: s[k] for k in ('w', 'l', 't', 'pw', 'pl', 'rounds', 'curve')} for y, s in sorted(seasons.items())}}
# Misery index (0-100, higher = more miserable), built only from the numbers above, each ranked across the 32 franchises:
#   expectation  = regular-season win %           (the higher, the more it hurts when nothing comes of it)
#   payoff       = playoff wins + 3 x conference-title games + 5 x titles (the lower, the worse)
#   heartbreak   = playoff losses as the favourite + one-score playoff losses + 12-win seasons without a playoff win
#   false hope   = seasons that started 5-2 or better and ended without a playoff win
def pct_rank(vals, t, reverse=False):
    xs = sorted(vals.values(), reverse=reverse); return xs.index(vals[t]) / (len(xs) - 1)
E = {t: v['reg_pct'] for t, v in T.items()}
P = {t: v['po_w'] + 3 * v['con'] + 5 * v['titles'] for t, v in T.items()}
H = {t: v['fav_po_losses'] + v['one_score_po_losses'] + v['seasons12_no_po_win'] + v['blown90'] for t, v in T.items()}
F = {t: v['hope_crash'] for t, v in T.items()}
for t in T:
    parts = {'expectation': pct_rank(E, t), 'payoff': pct_rank(P, t, reverse=True), 'heartbreak': pct_rank(H, t), 'false_hope': pct_rank(F, t)}
    T[t]['index_parts'] = {k: round(v * 100) for k, v in parts.items()}
    T[t]['misery'] = round(25 * sum(parts.values()))
rank = sorted(T, key=lambda t: -T[t]['misery'])
for i, t in enumerate(rank): T[t]['misery_rank'] = i + 1
now = {'w': 0, 'l': 0, 't': 0, 'through': max(r['gameday'] for r in NOW) if NOW else None}
for r in NOW:
    if 'DAL' in (r['home_team'], r['away_team']):
        us, them, _, _ = side(r, 'DAL'); now['w' if us > them else 'l' if us < them else 't'] += 1
import itertools
KK=['expectation','payoff','heartbreak','false_hope']; rk=[]
for w in itertools.product([0.5,1,2],repeat=4):
    sc={t:sum(wi*T[t]['index_parts'][k] for wi,k in zip(w,KK)) for t in T}; rk.append(sorted(T,key=lambda t:-sc[t]).index('DAL')+1)
robust={'weightings':len(rk),'first':rk.count(1),'worst':max(rk)}
out = {'robust': robust, 'source': 'nflverse/nfldata games.csv (https://github.com/nflverse/nfldata), seasons 2000-2025 complete', 'built': None,
       'teams': T, 'rank': rank, 'dal_2026': now}
import datetime; out['built'] = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
json.dump(out, open(os.path.join(HERE, 'site', 'data.json'), 'w'), separators=(',', ':'))
D = T['DAL']
print('DAL', {k: D[k] for k in D if k not in ('playoff_losses', 'seasons')})
print('rank', [(t, T[t]['misery']) for t in rank[:8]])
for x in D['playoff_losses']: print(x)
