#!/usr/bin/env python3
"""Renders site/index.html from site/data.json: every number, table and chart is written into the HTML (inline SVG), so the page is
complete without JavaScript. Run analyze.py first. Usage: build.py"""
import json, os, html, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, 'site', 'data.json')))
STYLE = open(os.path.join(HERE, 'site', 'style.part')).read()
T, D = d['teams'], d['teams']['DAL']
N = {'ARI': 'Cardinals', 'ATL': 'Falcons', 'BAL': 'Ravens', 'BUF': 'Bills', 'CAR': 'Panthers', 'CHI': 'Bears', 'CIN': 'Bengals', 'CLE': 'Browns',
     'DAL': 'Cowboys', 'DEN': 'Broncos', 'DET': 'Lions', 'GB': 'Packers', 'HOU': 'Texans', 'IND': 'Colts', 'JAX': 'Jaguars', 'KC': 'Chiefs',
     'LA': 'Rams', 'LAC': 'Chargers', 'LV': 'Raiders', 'MIA': 'Dolphins', 'MIN': 'Vikings', 'NE': 'Patriots', 'NO': 'Saints', 'NYG': 'Giants',
     'NYJ': 'Jets', 'PHI': 'Eagles', 'PIT': 'Steelers', 'SEA': 'Seahawks', 'SF': '49ers', 'TB': 'Buccaneers', 'TEN': 'Titans', 'WAS': 'Commanders'}
RND = {'WC': 'Wild Card', 'DIV': 'Divisional', 'CON': 'Conference', 'SB': 'Super Bowl', 'REG': 'Regular season'}
RED, SIL, NAVY, LINE, MUTED, INK = 'var(--red)', 'var(--silver)', 'var(--navy)', 'var(--line)', 'var(--muted)', 'var(--ink)'
e = html.escape
def date(s): return datetime.date.fromisoformat(s).strftime('%b %-d, %Y')
def ordn(n): return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"
def pct(x): return f"{round(x * 100)}%"
def box(pfr): return f'https://www.pro-football-reference.com/boxscores/{pfr}.htm'
def svg(w, h, label, body): return f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="{e(label)}">{"".join(body)}</svg>'
def t(x, y, s, **a): return f'<text x="{x:.1f}" y="{y:.1f}"' + ''.join(f' {k.replace("_", "-")}="{v}"' for k, v in a.items()) + f'>{e(str(s))}</text>'

# 1: regular-season wins per playoff win
W = sorted(((k, v['reg_w'] / v['po_w']) for k, v in T.items() if v['po_w']), key=lambda x: -x[1])
bh, w1, lw = 18, 640, 96; mx = (int(W[0][1] / 10) + 1) * 10; b = []
for i, (k, v) in enumerate(W):
    y, ln, dal = i * bh, (w1 - lw - 50) * v / mx, k == 'DAL'
    b.append(t(lw - 6, y + 13, N[k], text_anchor='end', class_='lab', font_weight=700 if dal else 400))
    b.append(f'<rect x="{lw}" y="{y + 3}" width="{max(1, ln):.1f}" height="{bh - 6}" rx="3" fill="{RED if dal else SIL}" opacity="{1 if dal else .55}"/>')
    b.append(t(lw + ln + 5, y + 13, f'{v:.1f}', class_='lab', font_weight=700 if dal else 400))
c1 = svg(w1, len(W) * bh + 6, 'Regular-season wins per playoff win by franchise', b).replace('class="lab"', 'class="lab"')
above = [k for k, _ in W[:[k for k, _ in W].index('DAL')]]

# graveyard
L = sorted(D['playoff_losses'], key=lambda x: -x['season'])
grave = ''.join(f'<div class="g"><div class="yr">{x["season"]}</div><div><b>{RND[x["round"]]}</b> vs {N[x["opp"]]}<br><span class="muted">{date(x["date"])}</span> '
                f'{"<span class=\"tag fav\">favourite</span>" if x["favoured"] else ""}{"<span class=\"tag home\">home</span>" if x["home"] else ""} · '
                f'<a href="{box(x["pfr"])}">box score</a></div><div class="sc">{x["score"]}</div></div>' for x in L)
one = sum(1 for x in L if x['margin'] <= 8)

# blown leads
BL = sorted([x for x in D['blown'] if x['p90'] or x['type'] != 'REG'], key=lambda x: x['date'], reverse=True)
blown_rank = sorted(T, key=lambda k: -T[k]['blown80']).index('DAL') + 1
blown_rows = ''.join(f'<tr><td>{date(x["date"])}</td><td>{"vs" if x["home"] else "at"} {N[x["opp"]]}{" · <b>" + RND[x["type"]] + "</b>" if x["type"] != "REG" else ""}</td>'
                     f'<td class="n">{"90%+" if x["p90"] else "80%+"}</td><td class="n"><a href="{box(x["pfr"])}">{x["score"]}</a></td></tr>' for x in BL)
bl_top = sorted(T, key=lambda k: -T[k]['blown80'])[:3]

# 2: season curves
w2, h2, pad = 680, 300, 36; X = lambda g: pad + (w2 - pad - 50) * (g / 17); Y = lambda p: h2 - pad - (h2 - pad - 14) * p
b = []
for p in (0, .25, .5, .75, 1): b += [f'<line x1="{pad}" x2="{w2 - 50}" y1="{Y(p):.1f}" y2="{Y(p):.1f}" stroke="{LINE}"/>', t(pad - 6, Y(p) + 4, pct(p), text_anchor='end')]
for g in (1, 5, 9, 13, 17): b.append(t(X(g), h2 - pad + 16, f'G{g}', text_anchor='middle'))
b.append(t(w2 / 2, h2 - 4, 'game of the regular season (win share so far)', text_anchor='middle'))
hope = set(map(str, D['hope_years'])); labs = []
for y, s in sorted(D['seasons'].items(), key=lambda kv: kv[0] in hope):
    c, pts = 0, []
    for i, v in enumerate(s['curve']): c += v; pts.append((X(i + 1), Y(c / (i + 1))))
    h = y in hope
    b.append(f'<polyline points="{" ".join(f"{a:.1f},{bb:.1f}" for a, bb in pts)}" fill="none" stroke="{RED if h else SIL}" stroke-width="{2.2 if h else 1.2}" opacity="{.95 if h else .45}"/>')
    if h: labs.append([pts[-1][0] + 4, pts[-1][1] + 4, y])
labs.sort(key=lambda x: x[1])
for i in range(1, len(labs)):
    if labs[i][1] - labs[i - 1][1] < 13: labs[i][1] = labs[i - 1][1] + 13
b += [t(x, y, s, class_='lab', font_weight=700, fill=RED) for x, y, s in labs]
c2 = svg(w2, h2, 'Dallas season win curves', b)

# 3: early vs late
w3, h3, p3, lo, hi = 640, 380, 40, .25, .8
X3 = lambda v: p3 + (w3 - p3 - 14) * (v - lo) / (hi - lo); Y3 = lambda v: h3 - p3 - (h3 - p3 - 14) * (v - lo) / (hi - lo)
b = []
for v in (.3, .4, .5, .6, .7, .8):
    b += [f'<line x1="{X3(v):.1f}" x2="{X3(v):.1f}" y1="{Y3(lo):.1f}" y2="{Y3(hi):.1f}" stroke="{LINE}"/>', f'<line x1="{X3(lo):.1f}" x2="{X3(hi):.1f}" y1="{Y3(v):.1f}" y2="{Y3(v):.1f}" stroke="{LINE}"/>',
          t(X3(v), h3 - p3 + 16, pct(v), text_anchor='middle'), t(p3 - 6, Y3(v) + 4, pct(v), text_anchor='end')]
b.append(f'<line x1="{X3(lo):.1f}" y1="{Y3(lo):.1f}" x2="{X3(hi):.1f}" y2="{Y3(hi):.1f}" stroke="{MUTED}" stroke-dasharray="4 4"/>')
b += [t(w3 / 2, h3 - 6, 'before December →', text_anchor='middle'), t(8, h3 / 2, 'December & January →', text_anchor='middle', transform=f'rotate(-90 8 {h3 / 2})')]
for k, v in sorted(T.items(), key=lambda kv: kv[0] == 'DAL'):
    dal = k == 'DAL'
    b.append(f'<circle cx="{X3(v["early_pct"]):.1f}" cy="{Y3(v["late_pct"]):.1f}" r="{7 if dal else 4.5}" fill="{RED if dal else SIL}" opacity="{1 if dal else .7}"/>')
    if dal or abs(v['early_pct'] - v['late_pct']) > .08:
        b.append(t(X3(v['early_pct']) + 8, Y3(v['late_pct']) + 4, N[k] + (f' {pct(v["early_pct"])} → {pct(v["late_pct"])}' if dal else ''), class_='lab', font_weight=700 if dal else 400))
c3 = svg(w3, h3, 'Early versus late season win percentage', b)
fade = sorted(T, key=lambda k: -(T[k]['early_pct'] - T[k]['late_pct']))
fade_rank = fade.index('DAL') + 1

# 4: conference title games
C = sorted(T.items(), key=lambda kv: (-kv[1]['con'], kv[0])); rows = (len(C) + 1) // 2; b = []
for i, (k, v) in enumerate(C):
    x0, y, dal = (0 if i < rows else 320), (i % rows) * 22 + 6, k == 'DAL'
    b.append(t(x0 + 92, y + 12, N[k], text_anchor='end', class_='lab', font_weight=700 if dal else 400, fill=RED if dal else INK))
    if v['con'] == 0: b.append(t(x0 + 100, y + 12, 'none', fill=RED if dal else MUTED, font_weight=700 if dal else 400))
    b += [f'<circle cx="{x0 + 106 + j * 15}" cy="{y + 8}" r="5.5" fill="{NAVY}"/>' for j in range(v['con'])]
c4 = svg(640, rows * 22 + 10, 'Conference championship game appearances by franchise', b)
con_n = sum(1 for v in T.values() if v['con'] > 0)

# index table + comparison
rk = d['rank']; heart = lambda v: v['fav_po_losses'] + v['one_score_po_losses'] + v['seasons12_no_po_win'] + v['blown90']
tbl = ''.join(f'<tr class="{"dal" if k == "DAL" else ""}"><td>{i + 1}</td><td>{N[k]}</td><td class="n">{T[k]["misery"]}</td><td class="n">{T[k]["reg_pct"] * 100:.1f}</td>'
              f'<td class="n">{T[k]["po_w"]}-{T[k]["po_l"]}</td><td class="n">{T[k]["con"]}</td><td class="n">{T[k]["titles"]}</td><td class="n">{heart(T[k])}</td><td class="n">{T[k]["hope_crash"]}</td><td class="n">{T[k]["market"]["exp_titles"]:.2f}</td></tr>'
              for i, k in enumerate(rk))
cmp_teams = ['DAL'] + [k for k in rk[1:3]]
def _t(k): return f'{T[k]["con"]} conference title game{"s" if T[k]["con"] != 1 else ""}' + (f' and {T[k]["titles"]} Super Bowl title{"s" if T[k]["titles"] != 1 else ""}' if T[k]['titles'] else ' and no Super Bowl title')
cmp_note = f'The {N[rk[1]]} reached {_t(rk[1])}; the {N[rk[2]]} reached {_t(rk[2])}. Dallas reached {T["DAL"]["con"]} conference title games.'
cmp = ''.join(f'<tr class="{"dal" if k == "DAL" else ""}"><td>{N[k]}</td><td class="n">{T[k]["misery"]}</td><td class="n">{T[k]["reg_pct"] * 100:.1f}%</td><td class="n">{T[k]["po_w"]}-{T[k]["po_l"]}</td>'
              f'<td class="n">{T[k]["con"]}</td><td class="n">{T[k]["titles"]}</td></tr>' for k in cmp_teams)
n26 = d['dal_2026']; built = d['built']; rob = d['robust']; ip = D['index_parts']; pr = D['part_rank']

# ---- v4: market (preseason win totals and Super Bowl odds) ----
MS = D['market_seasons']; MK = D['market']; wc = d['wt_cover']
w5, h5, p5l, p5b = 460, 230, 26, 36; yrs = sorted(MS, key=int)
X5 = lambda i: p5l + 10 + (w5 - p5l - 24) * i / (len(yrs) - 1); Y5 = lambda v: h5 - p5b - (h5 - p5b - 14) * v / 14
b = []
for v in (0, 4, 8, 12): b += [f'<line x1="{p5l}" x2="{w5 - 8}" y1="{Y5(v):.1f}" y2="{Y5(v):.1f}" stroke="{LINE}"/>', t(p5l - 6, Y5(v) + 4, v, text_anchor='end')]
for i, y in enumerate(yrs):
    s = MS[y]; x = X5(i); under = s['w'] < s['line']; col = RED if under else NAVY
    b.append(f'<line x1="{x - 5:.1f}" x2="{x + 5:.1f}" y1="{Y5(s["line"]):.1f}" y2="{Y5(s["line"]):.1f}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{Y5(s["line"]):.1f}" y2="{Y5(s["w"]):.1f}" stroke="{col}" stroke-width="2" opacity=".6"/>')
    b.append(f'<circle cx="{x:.1f}" cy="{Y5(s["w"]):.1f}" r="3.6" fill="{col}"/>')
    if int(y) % 5 == 0 or y == yrs[-1]: b.append(t(x, h5 - p5b + 16, y, text_anchor='middle'))
b.append(t(w5 / 2, h5 - 6, 'dash = preseason win total, dot = actual wins', text_anchor='middle'))
c5 = svg(w5, h5, 'Dallas preseason win totals versus actual wins, 2000-2025', b)
beat_nothing = [y for y in yrs if MS[y]['w'] > MS[y]['line'] and D['seasons'][y]['pw'] == 0]
top10 = sum(1 for y in yrs if MS[y]['sb_rank'] <= 10)
EX = sorted(T, key=lambda k: -T[k]['market']['exp_titles'])[:12]
bh6, w6, lw6 = 22, 440, 76; mx6 = 6.5; b = []
for i, k in enumerate(EX):
    y, dal, m = i * bh6, k == 'DAL', T[k]['market']
    b.append(t(lw6 - 6, y + 15, N[k], text_anchor='end', class_='lab', font_weight=700 if dal else 400))
    b.append(f'<rect x="{lw6}" y="{y + 5}" width="{(w6 - lw6 - 128) * m["exp_titles"] / mx6:.1f}" height="{bh6 - 10}" rx="3" fill="{RED if dal else SIL}" opacity="{1 if dal else .55}"/>')
    for j in range(T[k]['titles']): b.append(f'<circle cx="{lw6 + 6 + j * 14 + (w6 - lw6 - 128) * m["exp_titles"] / mx6 + 6:.1f}" cy="{y + bh6 / 2:.1f}" r="5" fill="{NAVY}"/>')
    b.append(t(w6 - 4, y + 15, f'{m["exp_titles"]:.2f} · {T[k]["titles"]} won', text_anchor='end', class_='lab', font_weight=700 if dal else 400))
c6 = svg(w6, len(EX) * bh6 + 4, 'Super Bowl titles priced in by preseason odds versus titles won, top 12 franchises', b)
gap_rank = 1 + sum(1 for k in T if T[k]['market']['title_gap'] > MK['title_gap'])
short_rank = 1 + sum(1 for k in T if T[k]['market']['shortfall'] > MK['shortfall'])
zero_exp = sorted((k for k in T if T[k]['titles'] == 0), key=lambda k: -T[k]['market']['exp_titles'])

# ---- v4: stakes ----
SK = d['stakes']
def rec(x): return f'{x[0]}-{x[1]}' + (f'-{x[2]}' if x[2] else '')
def wpc(x): return (x[0] + x[2] / 2) / max(1, sum(x))
prime_most = sorted(T, key=lambda k: -sum(SK['prime']['teams'][k]))[0]
prime_l = sorted(T, key=lambda k: -SK['prime']['teams'][k][1])
tg = SK['tg']; tgt = sorted(tg['teams'], key=lambda k: -sum(tg['teams'][k]))
tg_rows = ''.join(f'<tr class="{"dal" if k == "DAL" else ""}"><td>{N[k]}</td><td class="n">{sum(tg["teams"][k])}</td><td class="n">{rec(tg["teams"][k])}</td><td class="n">{wpc(tg["teams"][k]) * 100:.0f}%</td></tr>' for k in tgt)
tg_recent = sorted(SK['dal_tg_games'], key=lambda x: -x['season'])[:6]
tg_list = ', '.join(f'{N[x["opp"]]} {x["score"]} (<a href="{box(x["pfr"])}">{x["season"]}</a>)' for x in tg_recent)
stake_rows = ''.join(f'<tr class="{c}"><td>{lab}</td><td class="n">{rec(SK[k]["dal"])}</td><td class="n">{SK[k]["dal_pct"] * 100:.0f}%</td><td class="n">{ordn(SK[k]["rank_worst"])}/{SK[k]["n"]}</td><td class="n">{ordn(SK[k]["games_rank"])}{" (tie)" if sum(1 for o in SK[k]["teams"] if sum(SK[k]["teams"][o]) == sum(SK[k]["dal"])) > 1 else ""}</td></tr>'
                     for k, lab, c in (('po', 'Playoffs', 'dal'), ('prime', 'Primetime', ''), ('tg', 'Thanksgiving', ''), ('div', 'NFC East', '')))

# ---- v4: live 2026 (not in the index) ----
LV = d['live']; lr = LV['rec']; ln = LV.get('line') or {}
def gline(g): return f'{"vs" if g["home"] else "at"} {N[g["opp"]]}'
east = sorted(LV['east'], key=lambda k: -wpc(LV['east'][k]))
east_txt = ' · '.join(f'{"<b>" if k == "DAL" else ""}{N[k]} {rec(LV["east"][k])}{"</b>" if k == "DAL" else ""}' for k in east)
nxt = ''.join(f'<li>{datetime.date.fromisoformat(g["date"]).strftime("%a %b %-d")}: {gline(g)}{" (NFC East)" if g["div"] else ""}{" · primetime" if g["prime"] else ""}</li>' for g in LV['next'][:5])
last3 = ''.join(f'<li><b>{g["res"]}</b> {g["score"]} {gline(g)}, {date(g["date"])}</li>' for g in LV['games'][-3:][::-1])
TG = LV.get('tg'); played_n = sum(lr); left = len(LV['next'])
live_html = f'''<section id="live" class="live">
  <div class="livehead"><span class="pill">Live</span> <b>The 2026 season so far</b> <span class="muted">· games through {date(LV["through"])} · not counted in the 2000-2025 index</span></div>
  <div class="livegrid">
    <div class="stat"><b>{rec(lr)}</b><span>record after {played_n} games, {left} to play</span></div>
    <div class="stat"><b>{rec(LV["div"])}</b><span>in NFC East games</span></div>
    <div class="stat"><b>{TG["score"] if TG else "n/a"}</b><span>{("Thanksgiving: " + ("lost" if TG["res"] == "L" else "won" if TG["res"] == "W" else "tied") + " to the " + N[TG["opp"]]) if TG else "Thanksgiving not played yet"}</span></div>
    <div class="stat"><b>{ln.get("line", "n/a")}</b><span>preseason win total{" (" + f'{lr[0] + left}' + " wins is the most still possible)" if ln else ""}</span></div>
  </div>
  <p><b>NFC East:</b> {east_txt}</p>
  <div class="livecols"><div><b>Latest</b><ul>{last3}</ul></div><div><b>Next</b><ul>{nxt}</ul></div></div>
</section>'''


page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>The Cowboys Misery Index</title>
<meta name="description" content="How miserable has it been to be a Dallas Cowboys fan since 2000? Every NFL game since 2000 and every preseason betting line, measured against the other 31 franchises.">
{STYLE}
</head>
<body>
<main>
<header>
  <div class="kicker">Every NFL game and preseason betting line since 2000 · data through {date(n26["through"])}</div>
  <h1>The Cowboys Misery Index</h1>
  <p class="muted">America's Team wins plenty of September games. This is what happens after that.</p>
</header>

<div class="hero">
  <div class="card">
    <div class="gauge"><div class="big">{D["misery"]}</div><div><b>out of 100</b><br><span class="muted">#{D["misery_rank"]} of 32 franchises, ahead of the {N[rk[1]]} ({T[rk[1]]["misery"]}) and the {N[rk[2]]} ({T[rk[2]]["misery"]})</span></div></div>
    <p class="muted" style="margin-top:12px">How good the regular seasons looked, how little came of them, how the big losses happened, how often a hot start went nowhere,
    and how far the results fell short of what the betting market expected, each scored against the other 31 franchises. <a href="#index">How it's built</a>.</p>
  </div>
  <div class="card stats">
    <div class="stat"><b>{D["reg_w"]}</b><span>regular-season wins, 2000-2025</span></div>
    <div class="stat"><b>{D["po_w"]}</b><span>playoff wins in the same 26 seasons</span></div>
    <div class="stat"><b>0</b><span>NFC Championship games since January 1996</span></div>
    <div class="stat"><b>{MK["exp_titles"]:.2f}</b><span>Super Bowls the preseason odds priced in since 2000; Dallas won 0</span></div>
  </div>
</div>

{live_html}

<section>
  <h2>Dallas against the next most miserable fanbases</h2>
  <div class="scroll"><table><thead><tr><th>Team</th><th class="n">Index</th><th class="n">Reg. season</th><th class="n">Playoffs</th><th class="n">Conf. games</th><th class="n">Titles</th></tr></thead><tbody>{cmp}</tbody></table></div>
  <p class="muted">{cmp_note}</p>
</section>

<section>
  <h2>{D["reg_w"] / D["po_w"]:.0f} regular-season wins for every playoff win</h2>
  <p>Regular-season wins per playoff win, 2000-2025, all 32 franchises. The {len(above)} teams above Dallas ({", ".join(N[k] for k in above)}) had losing regular seasons overall;
  among the teams that won more than they lost, nobody converts worse.</p>
  {c1}
</section>

<section>
  <h2>The playoff graveyard</h2>
  <p>All {len(L)} Dallas playoff losses since 2000: {one} by one score (8 points or fewer), {sum(1 for x in L if x["home"])} at home, {sum(1 for x in L if x["favoured"])} as the favourite.
  Dallas had {D["seasons12"]} twelve-win seasons; {D["seasons12_no_po_win"]} of them ended in its first playoff game.</p>
  <div class="legend"><span><span class="tag fav">favourite</span> Dallas was favoured by the closing line</span><span><span class="tag home">home</span> at home</span></div>
  <div class="grave">{grave}</div>
</section>

<section id="market">
  <h2>Vegas got the fall right. It got January wrong.</h2>
  <p>Every summer the betting market sets a win total for each team. Over 26 seasons Dallas finished on average {abs(MK["shortfall"]):.2f} wins {"below" if MK["shortfall"] > 0 else "above"} its number
  ({MK["under"]} seasons under, {MK["seasons"] - MK["under"]} at or over): {ordn(short_rank)} of 32, about what the market predicted. In {len(beat_nothing)} seasons Dallas beat its win total and then won no playoff game
  ({", ".join(beat_nothing)}).</p>
  <div class="narrow">{c5}</div>
  <div class="legend"><span><i style="background:var(--red)"></i>below the win total</span><span><i style="background:var(--navy)"></i>at or above it</span></div>
  <p>The payoff is where Dallas falls short. Add up each preseason's Super Bowl odds (converted to a probability, bookmaker margin removed) and the market priced in
  <b>{MK["exp_titles"]:.2f} Dallas Super Bowl titles</b> since 2000; Dallas was a top-10 favourite in {top10} of 26 preseasons. It won none, the biggest gap between titles priced in and titles won
  of all 32 franchises ({ordn(gap_rank)}). The {N[zero_exp[1]]} ({T[zero_exp[1]]["market"]["exp_titles"]:.2f}) are the only other title-less franchise close.</p>
  <div class="narrow">{c6}</div>
  <p class="muted">Bars and first number: Super Bowl titles priced in by preseason odds, 2000-2025. Dots: titles won. The 12 franchises the market rated highest.</p>
</section>

<section id="stakes">
  <h2>Losses that hurt most</h2>
  <p>Not every loss costs the same. Dallas plays more primetime games than any other franchise, and plays every Thanksgiving with the country watching.
  Dallas records since 2000 in the games that carry the most weight, with its rank for the worst win % among the franchises that played them, and its rank for the number of such games played:</p>
  <div class="scroll"><table><thead><tr><th>Games</th><th class="n">Record</th><th class="n">Win %</th><th class="n">Worst</th><th class="n">Most played</th></tr></thead><tbody>{stake_rows}</tbody></table></div>
  <p>Dallas has the {ordn(SK["prime_losses_rank"])} most primetime losses of all 32 franchises ({SK["prime"]["dal"][1]}; the {N[prime_l[0]] if prime_l[0] != "DAL" else N[prime_l[1]]} have {SK["prime"]["teams"][prime_l[0] if prime_l[0] != "DAL" else prime_l[1]][1]}).
  The division is not the problem: {rec(SK["div"]["dal"])} in NFC East games is the {ordn(32 - SK["div"]["rank_worst"] + 1)} best record of the 32 in division play.
  The playoffs are: {rec(SK["po"]["dal"])}, the {ordn(SK["po"]["rank_worst"])} worst playoff win % of all 32.</p>
  <details><summary>Thanksgiving since 2000 (teams with 5 or more Thanksgiving games)</summary>
  <div class="scroll"><table><thead><tr><th>Team</th><th class="n">Games</th><th class="n">Record</th><th class="n">Win %</th></tr></thead><tbody>{tg_rows}</tbody></table></div>
  <p class="muted">Dallas's last six: {tg_list}.</p></details>
  <p class="muted">Thanksgiving = games on the fourth Thursday of November. Primetime = kickoff at 7:00 pm Eastern or later (Sunday, Monday and Thursday night,
  Saturday night and night playoff games). NFC East = regular-season division games. Thanksgiving ranks cover teams with 5 or more Thanksgiving games. Regular-season games that eliminated Dallas are not
  counted separately: only playoff losses end a season by definition. Regular season and playoffs, 2000-2025.</p>
</section>

<section>
  <h2>Blown leads: frequent enough, and never forgotten</h2>
  <p>From nflverse play-by-play win probability (the nflfastR model), every game since 2000: a blown lead is a game Dallas lost after holding a win
  probability of 80% or more for at least three plays. Dallas blew {D["blown80"]} of them ({D["blown90"]} at 90% or more), the {ordn(blown_rank)} most of the 32 franchises;
  the {N[bl_top[0]]} ({T[bl_top[0]]["blown80"]}), {N[bl_top[1]]} ({T[bl_top[1]]["blown80"]}) and {N[bl_top[2]]} ({T[bl_top[2]]["blown80"]}) blew the most. So the misery is not that Dallas
  collapses more often than everyone. It is when it happens: a 36-37 loss to Green Bay after leading 26-3 at half, 30-34 to Detroit from 99%, the Wild Card in Seattle.</p>
  <div class="scroll"><table><thead><tr><th>Date</th><th>Game</th><th class="n">Peak win prob.</th><th class="n">Final</th></tr></thead><tbody>{blown_rows}</tbody></table></div>
  <p class="muted">Every Dallas loss after a 90%+ win probability, plus the playoff one. Scores link to the box score.</p>
</section>

<section>
  <h2>False hope, then the crash</h2>
  <p>Each line is one Dallas season: cumulative win share as the regular season goes on. Red: the {D["hope_crash"]} seasons that started
  5-2 or better and still ended without a playoff win ({", ".join(map(str, D["hope_years"]))}).</p>
  {c2}
  <div class="legend"><span><i style="background:var(--red)"></i>5-2 or better, no playoff win</span><span><i style="background:var(--silver)"></i>other seasons</span></div>
</section>

<section>
  <h2>December comes for everyone. Dallas fades more than most.</h2>
  <p>Regular-season win percentage before December and in December/January, 2000-2025. Dots below the diagonal fade late. Dallas drops from
  {pct(D["early_pct"])} to {pct(D["late_pct"])}; {"only the " + N[fade[0]] + " fall further" if fade_rank == 2 else f"#{fade_rank} of 32"}.</p>
  {c3}
</section>

<section>
  <h2>Conference title games since 2000</h2>
  <p>The round before the Super Bowl. {con_n} of 32 franchises have reached one since 2000. Dallas has not, and has not since the 1995 season,
  which ended with its last Super Bowl title.</p>
  {c4}
</section>

<section id="index">
  <h2>The Misery Index, all 32 franchises</h2>
  <p>Five parts. For each, a franchise gets its percentile among the 32 (0 = least miserable, 100 = most), and the index is the average. After each part: Dallas's percentile, then its rank of 32 (1st = most miserable):</p>
  <ul>
    <li><b>Expectation</b> (Dallas {ip["expectation"]}, {ordn(pr["expectation"])}): the regular-season win %. Winning in the fall raises the stakes.</li>
    <li><b>Payoff</b> (Dallas {ip["payoff"]}, {ordn(pr["payoff"])}, reversed): playoff wins, plus 3 for each conference title game and 5 for each Super Bowl title.</li>
    <li><b>Heartbreak</b> (Dallas {ip["heartbreak"]}, {ordn(pr["heartbreak"])}): playoff losses as the favourite + one-score playoff losses + 12-win seasons with no playoff win + games lost after a 90% win probability.</li>
    <li><b>False hope</b> (Dallas {ip["false_hope"]}, {ordn(pr["false_hope"])}): seasons that started 5-2 or better and ended without a playoff win.</li>
    <li><b>Market letdown</b> (Dallas {ip["market"]}, {ordn(pr["market"])}): the average of two percentiles, wins below the preseason win total (per season) and Super Bowl titles
    the preseason odds priced in minus titles won (Dallas {MK["shortfall_pct"]} and {MK["title_gap_pct"]}). Win totals and odds exist for every franchise-season 2000-2025.</li>
  </ul>
  <p><b>Does the ranking depend on the weights?</b> We re-ranked with every combination of weights 0.5, 1 and 2 on the five parts ({rob["weightings"]} weightings):
  Dallas is #1 in {rob["first"]} of them and never lower than #{rob["worst"]}. (With the first four parts only, as in the earlier version: #1 in {rob["four_part"]["first"]} of {rob["four_part"]["weightings"]}, never lower than #{rob["four_part"]["worst"]}.)</p>
  <div class="scroll"><table><thead><tr><th>#</th><th>Team</th><th class="n">Index</th><th class="n">Reg %</th><th class="n">PO W-L</th><th class="n">Conf. games</th><th class="n">Titles</th><th class="n">Heartbreak</th><th class="n">False hope</th><th class="n">Titles priced in</th></tr></thead><tbody>{tbl}</tbody></table></div>
</section>

<section>
  <h2>Other sports, other fanbases</h2>
  <p>Long droughts happen everywhere. The difference is the gap between the attention and the results.</p>
  <div class="scroll"><table><thead><tr><th>Franchise</th><th>League</th><th>Since 2000</th><th>Last final</th></tr></thead><tbody>
    <tr class="dal"><td>Dallas Cowboys</td><td>NFL</td><td>0 conference title games</td><td>Super Bowl XXX, Jan 1996 (won)</td></tr>
    <tr><td>Boston Red Sox</td><td>MLB</td><td>4 World Series titles (2004, 2007, 2013, 2018)</td><td>2018</td></tr>
    <tr><td>Chicago Cubs</td><td>MLB</td><td>1 title (2016, ending a 108-year drought)</td><td>2016</td></tr>
    <tr><td>New York Knicks</td><td>NBA</td><td>1 title (2026, their first since 1973)</td><td>2026 (won)</td></tr>
    <tr><td>Toronto Maple Leafs</td><td>NHL</td><td>0 Stanley Cup Finals</td><td>1967 (won)</td></tr>
  </tbody></table></div>
  <p class="muted">Through the 2026 World Series, the 2026 NBA Finals and the 2026 Stanley Cup Final. Even the Cubs got theirs, and in June 2026 so did the Knicks.</p>
</section>

<footer>
  <p><b>Data.</b> Game results, playoff rounds and closing point spreads: <a href="https://github.com/nflverse/nfldata">nflverse/nfldata</a> (<code>data/games.csv</code>).
  Win probability for blown leads: <a href="https://github.com/nflverse/nflverse-data/releases/tag/pbp">nflverse play-by-play</a> (<code>home_wp</code>, the nflfastR model).
  Preseason win totals and Super Bowl odds: Pro-Football-Reference preseason odds pages, one per season (e.g. <a href="https://www.pro-football-reference.com/years/2025/preseason_odds.htm">2025</a>,
  <a href="https://www.pro-football-reference.com/years/2026/preseason_odds.htm">2026</a>), {wc["rows"]} franchise-seasons 2000-2025; cross-checked against
  <a href="https://github.com/nflverse/nfldata/blob/master/data/win_totals.csv">nflverse win_totals.csv</a> for 2003-2020: {wc["nflverse_checked"]} lines compared, {wc["nflverse_differ"]} differ, each by half a win (books differ);
  one blank line (Colts 2011) taken from nflverse. The merged table is <code>data/win_totals_2000_2025.csv</code> in the repository.
  Seasons 2000-2025; relocated franchises merged (Raiders, Chargers, Rams). Box scores: <a href="https://www.pro-football-reference.com/">Pro-Football-Reference</a>.
  Other sports: <a href="https://en.wikipedia.org/wiki/List_of_World_Series_champions">World Series champions</a>, <a href="https://en.wikipedia.org/wiki/List_of_NBA_champions">NBA champions</a>,
  <a href="https://en.wikipedia.org/wiki/List_of_Stanley_Cup_champions">Stanley Cup champions</a>, <a href="https://en.wikipedia.org/wiki/Super_Bowl_XXX">Super Bowl XXX</a>.</p>
  <p>2026 so far: {n26["w"]}-{n26["l"]}{"-" + str(n26["t"]) if n26["t"] else ""} (games through {date(n26["through"])}, nflverse games.csv; preseason line from Pro-Football-Reference). Not counted in the index until the season ends.</p>
  <p>Open source (MIT): <a href="https://github.com/swiftbotlabs/cowboys-misery-index">code and the analysis scripts</a>. Built {built}.</p>
</footer>
</main>
</body>
</html>
'''
LIFE = open(os.path.join(HERE, 'site', 'life.html')).read()  # from life.py
assert '<section>' in page
page = page.replace('<section>', LIFE + '\n<section>', 1)  # right after the headline numbers
open(os.path.join(HERE, 'site', 'index.html'), 'w').write(page)
print('ok', len(page))
