#!/usr/bin/env python3
"""Cowboys misery metrics from nflverse/nfldata games.csv (every NFL game since 1999). Writes site/data.json. Seasons 2000-2025 are
complete; 2026 is the season in progress (to the last played game). Franchises are merged across moves (OAK->LV, SD->LAC, STL->LA)."""
import csv, json, collections, os, urllib.request, datetime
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
# ---- Market: preseason win totals and Super Bowl odds (data/win_totals_2000_2025.csv, from wintotals.py: PFR preseason odds pages) ----
WT = list(csv.DictReader(open(os.path.join(HERE, 'data', 'win_totals_2000_2025.csv'))))
regw = collections.defaultdict(float)   # (season, team) -> regular-season wins, a tie = half a win
for r in G:
    if r['game_type'] != 'REG': continue
    for t in (fr(r['home_team']), fr(r['away_team'])):
        us, them, _, _ = side(r, t); regw[(int(r['season']), t)] += 1 if us > them else .5 if us == them else 0
by_season = collections.defaultdict(list)
for r in WT: by_season[int(r['season'])].append(r)
MK = {t: {'seasons': 0, 'gap': 0.0, 'under': 0, 'exp_titles': 0.0, 'top5': 0, 'rows': {}} for t in T}
for s, rs in sorted(by_season.items()):
    imp = {r['team']: 100 / (100 + float(r['sb_odds'])) for r in rs}; z = sum(imp.values())   # American odds -> probability, vig removed per season
    order = sorted(imp, key=lambda t: -imp[t])
    for r in rs:
        t = r['team']; line = float(r['line']); w = regw[(s, t)]; m = MK[t]
        m['seasons'] += 1; m['gap'] += line - w; m['under'] += w < line; m['exp_titles'] += imp[t] / z; m['top5'] += order.index(t) < 5
        m['rows'][s] = {'line': line, 'w': w, 'sb_p': round(imp[t] / z, 4), 'sb_rank': order.index(t) + 1}
for t, m in MK.items():
    T[t]['market'] = {'seasons': m['seasons'], 'shortfall': round(m['gap'] / m['seasons'], 2), 'under': m['under'], 'exp_titles': round(m['exp_titles'], 2),
                      'title_gap': round(m['exp_titles'] - T[t]['titles'], 2), 'top5': m['top5'],
                      'exp_sb_rank': sorted(MK, key=lambda k: -MK[k]['exp_titles']).index(t) + 1}
T['DAL']['market_seasons'] = MK['DAL']['rows']
wt_cover = {'rows': len(WT), 'seasons': [min(by_season), max(by_season)], 'pfr_rows': sum(1 for r in WT if 'pro-football-reference' in r['source']),
            'nflverse_checked': sum(1 for r in WT if r['nflverse_line'] != ''),
            'nflverse_differ': sum(1 for r in WT if r['nflverse_line'] != '' and abs(float(r['line']) - float(r['nflverse_line'])) > .01)}

# Misery index (0-100, higher = more miserable), built only from the numbers above, each ranked across the 32 franchises:
#   expectation  = regular-season win %           (the higher, the more it hurts when nothing comes of it)
#   payoff       = playoff wins + 3 x conference-title games + 5 x titles (the lower, the worse)
#   heartbreak   = playoff losses as the favourite + one-score playoff losses + 12-win seasons without a playoff win + losses after 90% WP
#   false hope   = seasons that started 5-2 or better and ended without a playoff win
#   market letdown = average of two percentiles: wins below the preseason win total (mean per season), and Super Bowl titles the
#                    preseason odds priced in (sum of de-vigged implied probabilities) minus titles won
def pct_rank(vals, t, reverse=False):
    xs = sorted(vals.values(), reverse=reverse); return xs.index(vals[t]) / (len(xs) - 1)
E = {t: v['reg_pct'] for t, v in T.items()}
P = {t: v['po_w'] + 3 * v['con'] + 5 * v['titles'] for t, v in T.items()}
H = {t: v['fav_po_losses'] + v['one_score_po_losses'] + v['seasons12_no_po_win'] + v['blown90'] for t, v in T.items()}
F = {t: v['hope_crash'] for t, v in T.items()}
MS = {t: v['market']['shortfall'] for t, v in T.items()}; MG = {t: v['market']['title_gap'] for t, v in T.items()}
for t in T:
    T[t]['market']['shortfall_pct'] = round(100 * pct_rank(MS, t)); T[t]['market']['title_gap_pct'] = round(100 * pct_rank(MG, t))
    parts = {'expectation': pct_rank(E, t), 'payoff': pct_rank(P, t, reverse=True), 'heartbreak': pct_rank(H, t), 'false_hope': pct_rank(F, t),
             'market': (pct_rank(MS, t) + pct_rank(MG, t)) / 2}
    T[t]['index_parts'] = {k: round(v * 100) for k, v in parts.items()}
    T[t]['misery'] = round(20 * sum(parts.values()))
rank = sorted(T, key=lambda t: -T[t]['misery'])
for i, t in enumerate(rank): T[t]['misery_rank'] = i + 1
KK = ['expectation', 'payoff', 'heartbreak', 'false_hope', 'market']
for k in KK:   # rank of each team on each part (1 = most miserable; ties share the better rank)
    for t in T: T[t].setdefault('part_rank', {})[k] = 1 + sum(1 for o in T if T[o]['index_parts'][k] > T[t]['index_parts'][k])
import itertools
rk = []
for w in itertools.product([0.5, 1, 2], repeat=len(KK)):
    sc = {t: sum(wi * T[t]['index_parts'][k] for wi, k in zip(w, KK)) for t in T}; rk.append(sorted(T, key=lambda t: -sc[t]).index('DAL') + 1)
robust = {'weightings': len(rk), 'first': rk.count(1), 'top3': sum(1 for x in rk if x <= 3), 'worst': max(rk), 'parts': len(KK)}
rk4 = []   # the v3 four-part check, kept for comparison
for w in itertools.product([0.5, 1, 2], repeat=4):
    sc = {t: sum(wi * T[t]['index_parts'][k] for wi, k in zip(w, KK[:4])) for t in T}; rk4.append(sorted(T, key=lambda t: -sc[t]).index('DAL') + 1)
robust['four_part'] = {'weightings': len(rk4), 'first': rk4.count(1), 'worst': max(rk4)}

# ---- Stakes: which losses cost the most (2000-2025, every game in games.csv) ----
def thanksgiving(d):   # 4th Thursday of November
    return d.month == 11 and d.weekday() == 3 and 22 <= d.day <= 28
def primetime(r):      # kickoff 7:00 pm Eastern or later (nflverse gametime is Eastern): SNF, MNF, TNF, Saturday night, night playoffs
    return r['gametime'] >= '19:00'
ST = {t: collections.defaultdict(lambda: [0, 0, 0]) for t in T}   # kind -> [w, l, t]
for r in G:
    d = datetime.date.fromisoformat(r['gameday'])
    for t in (fr(r['home_team']), fr(r['away_team'])):
        us, them, _, _ = side(r, t); k = 0 if us > them else 1 if us < them else 2
        kinds = ['all']
        if r['div_game'] == '1' and r['game_type'] == 'REG': kinds.append('div')
        if thanksgiving(d): kinds.append('tg')
        if primetime(r): kinds.append('prime')
        if r['game_type'] != 'REG': kinds.append('po')
        for kd in kinds: ST[t][kd][k] += 1
        if k == 1:   # stakes-weighted loss: 1 + 1 per stake (division, Thanksgiving, primetime) + 2 if it ended the season (playoff loss)
            ST[t]['wloss'][0] += 1 + ('div' in kinds) + ('tg' in kinds) + ('prime' in kinds) + 2 * ('po' in kinds)
            ST[t]['bigloss'][0] += len(kinds) > 1
def wp(x): return (x[0] + x[2] / 2) / max(1, sum(x))
stakes = {}
for kd in ('div', 'tg', 'prime', 'po'):
    elig = [t for t in T if sum(ST[t][kd]) >= (5 if kd == 'tg' else 1)]
    order = sorted(elig, key=lambda t: wp(ST[t][kd]))   # worst first
    stakes[kd] = {'dal': ST['DAL'][kd], 'dal_pct': round(wp(ST['DAL'][kd]), 3), 'rank_worst': order.index('DAL') + 1 if 'DAL' in elig else None,
                  'n': len(elig), 'teams': {t: ST[t][kd] for t in elig},
                  'games_rank': 1 + sum(1 for t in T if sum(ST[t][kd]) > sum(ST['DAL'][kd]))}
stakes['wloss'] = {t: ST[t]['wloss'][0] for t in T}; stakes['bigloss'] = {t: ST[t]['bigloss'][0] for t in T}
stakes['wloss_rank'] = 1 + sum(1 for t in T if stakes['wloss'][t] > stakes['wloss']['DAL'])
stakes['bigloss_rank'] = 1 + sum(1 for t in T if stakes['bigloss'][t] > stakes['bigloss']['DAL'])
stakes['dal_losses'] = ST['DAL']['all'][1]
stakes['dal_tg_games'] = [{'season': int(r['season']), 'date': r['gameday'], 'opp': fr(r['away_team']) if fr(r['home_team']) == 'DAL' else fr(r['home_team']),
                           'score': '{}-{}'.format(*side(r, 'DAL')[:2]), 'pfr': r['pfr']}
                          for r in G if 'DAL' in (fr(r['home_team']), fr(r['away_team'])) and thanksgiving(datetime.date.fromisoformat(r['gameday']))]
# primetime losses, all teams: who loses most in front of the most people
stakes['prime_losses_rank'] = 1 + sum(1 for t in T if ST[t]['prime'][1] > ST['DAL']['prime'][1])

# ---- Live 2026 (shown separately; not counted in the index) ----
R26 = [r for r in R if r['season'] == '2026']
played = [r for r in R26 if r['home_score'] != '']
def rec26(team, rows):
    x = [0, 0, 0]
    for r in rows:
        if team in (fr(r['home_team']), fr(r['away_team'])):
            us, them, _, _ = side(r, team); x[0 if us > them else 1 if us < them else 2] += 1
    return x
east = ['DAL', 'PHI', 'NYG', 'WAS']
live = {'through': max(r['gameday'] for r in played) if played else None,
        'rec': rec26('DAL', [r for r in played if r['game_type'] == 'REG']),
        'div': rec26('DAL', [r for r in played if r['game_type'] == 'REG' and r['div_game'] == '1']),
        'east': {t: rec26(t, [r for r in played if r['game_type'] == 'REG']) for t in east},
        'games': [], 'next': [], 'tg': None}
for r in R26:
    if 'DAL' not in (r['home_team'], r['away_team']): continue
    home = r['home_team'] == 'DAL'; opp = r['away_team'] if home else r['home_team']
    g = {'week': int(r['week']), 'date': r['gameday'], 'weekday': r['weekday'], 'time': r['gametime'], 'home': home, 'opp': fr(opp), 'pfr': r['pfr'],
         'div': r['div_game'] == '1', 'prime': primetime(r)}
    if r['home_score'] != '':
        us, them, _, _ = side(r, 'DAL'); g['score'] = f'{us}-{them}'; g['res'] = 'W' if us > them else 'L' if us < them else 'T'; live['games'].append(g)
        if thanksgiving(datetime.date.fromisoformat(r['gameday'])): live['tg'] = g
    else: live['next'].append(g)
wt26 = os.path.join(HERE, 'data', 'win_total_2026.json')
if os.path.exists(wt26): live['line'] = json.load(open(wt26))
now = {'w': live['rec'][0], 'l': live['rec'][1], 't': live['rec'][2], 'through': live['through']}
out = {'robust': robust, 'source': 'nflverse/nfldata games.csv (https://github.com/nflverse/nfldata), seasons 2000-2025 complete', 'built': None,
       'teams': T, 'rank': rank, 'dal_2026': now, 'live': live, 'stakes': stakes, 'wt_cover': wt_cover}
out['built'] = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
json.dump(out, open(os.path.join(HERE, 'site', 'data.json'), 'w'), separators=(',', ':'))
D = T['DAL']
print('DAL', {k: D[k] for k in D if k not in ('playoff_losses', 'seasons', 'blown', 'market_seasons')})
print('rank', [(t, T[t]['misery']) for t in rank[:8]])
print('robust', robust)
print('stakes', {k: (v['dal'], v['dal_pct'], v['rank_worst'], v['n'], v['games_rank']) for k, v in stakes.items() if isinstance(v, dict) and 'dal' in v},
      'wloss_rank', stakes['wloss_rank'], 'bigloss_rank', stakes['bigloss_rank'], 'prime_losses_rank', stakes['prime_losses_rank'])
print('live', {k: v for k, v in live.items() if k != 'games'})
