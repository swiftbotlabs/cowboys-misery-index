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
              f'<td class="n">{T[k]["po_w"]}-{T[k]["po_l"]}</td><td class="n">{T[k]["con"]}</td><td class="n">{T[k]["titles"]}</td><td class="n">{heart(T[k])}</td><td class="n">{T[k]["hope_crash"]}</td></tr>'
              for i, k in enumerate(rk))
cmp_teams = ['DAL'] + [k for k in rk[1:3]]
cmp = ''.join(f'<tr class="{"dal" if k == "DAL" else ""}"><td>{N[k]}</td><td class="n">{T[k]["misery"]}</td><td class="n">{T[k]["reg_pct"] * 100:.1f}%</td><td class="n">{T[k]["po_w"]}-{T[k]["po_l"]}</td>'
              f'<td class="n">{T[k]["con"]}</td><td class="n">{T[k]["titles"]}</td></tr>' for k in cmp_teams)
n26 = d['dal_2026']; built = d['built']; rob = d['robust']; ip = D['index_parts']

page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>The Cowboys Misery Index</title>
<meta name="description" content="How miserable has it been to be a Dallas Cowboys fan since 2000? Every NFL game since 2000, measured.">
{STYLE}
</head>
<body>
<main>
<header>
  <div class="kicker">Every NFL game since 2000, measured · data through {date(n26["through"])}</div>
  <h1>The Cowboys Misery Index</h1>
  <p class="muted">America's Team wins plenty of September games. This is what happens after that.</p>
</header>

<div class="hero">
  <div class="card">
    <div class="gauge"><div class="big">{D["misery"]}</div><div><b>out of 100</b><br><span class="muted">#{D["misery_rank"]} of 32 franchises, ahead of the {N[rk[1]]} ({T[rk[1]]["misery"]}) and the {N[rk[2]]} ({T[rk[2]]["misery"]})</span></div></div>
    <p class="muted" style="margin-top:12px">How good the regular seasons looked, how little came of them, how the big losses happened, and how often a hot start went nowhere,
    each scored against the other 31 franchises. <a href="#index">How it's built</a>.</p>
  </div>
  <div class="card stats">
    <div class="stat"><b>{D["reg_w"]}</b><span>regular-season wins, 2000-2025</span></div>
    <div class="stat"><b>{D["po_w"]}</b><span>playoff wins in the same 26 seasons</span></div>
    <div class="stat"><b>0</b><span>NFC Championship games since January 1996</span></div>
    <div class="stat"><b>{D["fav_po_losses"]}</b><span>playoff losses with Dallas the betting favourite</span></div>
  </div>
</div>

<section>
  <h2>Dallas against the next most miserable fanbases</h2>
  <div class="scroll"><table><thead><tr><th>Team</th><th class="n">Index</th><th class="n">Reg. season</th><th class="n">Playoffs</th><th class="n">Conf. games</th><th class="n">Titles</th></tr></thead><tbody>{cmp}</tbody></table></div>
  <p class="muted">The {N[rk[1]]} and {N[rk[2]]} also win in the regular season and lose in January, but they reached {T[rk[1]]["con"]} and {T[rk[2]]["con"]} conference title games and won a Super Bowl each. Dallas reached none.</p>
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
  <p>Four parts. For each, a franchise gets its percentile among the 32 (0 = least miserable, 100 = most), and the index is the average:</p>
  <ul>
    <li><b>Expectation</b> (Dallas {ip["expectation"]}): the regular-season win %. Winning in the fall raises the stakes.</li>
    <li><b>Payoff</b> (Dallas {ip["payoff"]}, reversed): playoff wins, plus 3 for each conference title game and 5 for each Super Bowl title.</li>
    <li><b>Heartbreak</b> (Dallas {ip["heartbreak"]}): playoff losses as the favourite + one-score playoff losses + 12-win seasons with no playoff win + games lost after a 90% win probability.</li>
    <li><b>False hope</b> (Dallas {ip["false_hope"]}): seasons that started 5-2 or better and ended without a playoff win.</li>
  </ul>
  <p><b>Does the ranking depend on the weights?</b> We re-ranked with every combination of weights 0.5, 1 and 2 on the four parts ({rob["weightings"]} weightings):
  Dallas is #1 in {rob["first"]} of them and never lower than #{rob["worst"]}.</p>
  <div class="scroll"><table><thead><tr><th>#</th><th>Team</th><th class="n">Index</th><th class="n">Reg %</th><th class="n">PO W-L</th><th class="n">Conf. games</th><th class="n">Titles</th><th class="n">Heartbreak</th><th class="n">False hope</th></tr></thead><tbody>{tbl}</tbody></table></div>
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
  Seasons 2000-2025; relocated franchises merged (Raiders, Chargers, Rams). Box scores: <a href="https://www.pro-football-reference.com/">Pro-Football-Reference</a>.
  Other sports: <a href="https://en.wikipedia.org/wiki/List_of_World_Series_champions">World Series champions</a>, <a href="https://en.wikipedia.org/wiki/List_of_NBA_champions">NBA champions</a>,
  <a href="https://en.wikipedia.org/wiki/List_of_Stanley_Cup_champions">Stanley Cup champions</a>, <a href="https://en.wikipedia.org/wiki/Super_Bowl_XXX">Super Bowl XXX</a>.</p>
  <p>2026 so far: {n26["w"]}-{n26["l"]}{"-" + str(n26["t"]) if n26["t"] else ""} (games through {date(n26["through"])}). Not counted in the index until the season ends.</p>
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
