#!/usr/bin/env python3
"""'Your Cowboys life': pick the season you became a fan, see what you got, next to a fan of every other franchise who started the same
year. Reads data/games.csv (nflverse/nfldata) and site/data.json (blown leads from analyze.py + blown.py). Writes site/life.html: a
complete no-JS card (defaults to 2000) plus a small script that recomputes it for any start season. Usage: life.py"""
import csv, json, os, html
HERE = os.path.dirname(os.path.abspath(__file__))
e = html.escape
MERGE = {'OAK': 'LV', 'SD': 'LAC', 'STL': 'LA'}
LAST = 2025
rows = [r for r in csv.DictReader(open(os.path.join(HERE, 'data', 'games.csv'))) if 2000 <= int(r['season']) <= LAST]
d = json.load(open(os.path.join(HERE, 'site', 'data.json')))
D = d['teams']['DAL']

# per team, per season: playoff wins, conference title game, Super Bowl, title
S = {}
def rec(t, s): return S.setdefault(MERGE.get(t, t), {}).setdefault(s, {'pw': 0, 'con': 0, 'sb': 0, 'title': 0, 'g': 0, 'l': 0})
for r in rows:
    if r['home_score'] == '' or r['away_score'] == '': continue
    s, hs, as_ = int(r['season']), int(r['home_score']), int(r['away_score'])
    for t, me, op in ((r['home_team'], hs, as_), (r['away_team'], as_, hs)):
        x = rec(t, s); x['g'] += 1; x['l'] += me < op
        if r['game_type'] != 'REG':
            if me > op: x['pw'] += 1
            if r['game_type'] == 'CON': x['con'] = 1
            if r['game_type'] == 'SB': x['sb'] = 1; x['title'] = int(me > op)
teams = sorted(S)
assert len(teams) == 32, teams
blown = [{'s': b['season'], 'po': b['type'] != 'REG'} for b in D['blown']]  # Dallas lost after >= 80% win probability (3+ plays)
pol = [{'s': x['season'], 'one': x['margin'] <= 8} for x in D['playoff_losses']]
LIFE = {'last': LAST, 'teams': {t: {str(s): [v['pw'], v['con'], v['sb'], v['title'], v['g'], v['l']] for s, v in S[t].items()} for t in teams},
        'blown': blown, 'pol': pol}

def card(y):
    """Python twin of the page script (same numbers with or without JS)."""
    def tot(t, i): return sum(v[i] for s, v in LIFE['teams'][t].items() if int(s) >= y)
    dal = {k: tot('DAL', i) for i, k in enumerate(['pw', 'con', 'sb', 'title', 'g', 'l'])}
    others = [t for t in teams if t != 'DAL']
    con_o = sum(1 for t in others if tot(t, 1) > 0)
    sb_o = sum(1 for t in others if tot(t, 2) > 0)
    pw_more = sum(1 for t in others if tot(t, 0) > dal['pw'])
    bl = sum(1 for b in blown if b['s'] >= y)
    pl = [p for p in pol if p['s'] >= y]
    return {'y': y, 'seasons': LAST - y + 1, **dal, 'con_o': con_o, 'sb_o': sb_o, 'pw_more': pw_more, 'blown': bl, 'pl': len(pl),
            'pl_one': sum(p['one'] for p in pl)}

def text(c):
    y, n = c['y'], c['seasons']
    return [
        ('Seasons you lived through', f"{n}", f"{c['g']} games, {c['l']} losses"),
        ('Playoff wins you saw', f"{c['pw']}", f"{c['pw_more']} of 31 other fanbases saw more"),
        ('Playoff exits you sat through', f"{c['pl']}", f"{c['pl_one']} of them by one score"),
        ('Leads that died', f"{c['blown']}", "games Dallas lost after an 80% win probability"),
        ('Conference title games', f"{c['con']}", f"{c['con_o']} of 31 other fanbases played in at least one"),
        ('Super Bowl trips', f"{c['sb']}", f"{c['sb_o']} of 31 other fanbases reached at least one Super Bowl"),
    ]

c0 = card(2000)
cells = ''.join(f'<div class="lc"><div class="lk">{e(k)}</div><div class="lv" data-k="{i}">{e(v)}</div><div class="ls" data-s="{i}">{e(s)}</div></div>'
                for i, (k, v, s) in enumerate(text(c0)))
opts = ''.join(f'<option value="{y}"{" selected" if y == 2000 else ""}>{y}</option>' for y in range(2000, LAST + 1))
quick = ''.join(f'<tr><td>{y}</td><td>{c["pw"]}</td><td>{c["blown"]}</td><td>{c["con"]}</td><td>{c["con_o"]} of 31</td></tr>'
                for y in (2000, 2005, 2010, 2015, 2020) for c in [card(y)])
section = f'''<section id="life">
  <h2>Your Cowboys life</h2>
  <p>Pick the season you became a fan. This is what you got, next to a fan of every other franchise who started the same year.</p>
  <form class="lifeform" onsubmit="return false"><label for="since">Fan since</label> <select id="since" name="since">{opts}</select></form>
  <div class="lifecard" id="lifecard" aria-live="polite">{cells}</div>
  <p class="lifeline" id="lifeline">Meanwhile, in the same city: the Mavericks won the 2011 NBA title and the Rangers won the 2023 World Series.</p>
  <details><summary>The same card for five start years (no JavaScript needed)</summary>
  <div class="scroll"><table><thead><tr><th>Fan since</th><th>Playoff wins</th><th>Leads that died</th><th>Conference title games</th><th>Other fanbases with one</th></tr></thead><tbody>{quick}</tbody></table></div></details>
  <p class="muted">Seasons through {LAST}; relocated franchises merged. "Leads that died": Dallas lost after its win probability reached 80% for 3+ plays (nflfastR model, regular season and playoffs).</p>
</section>
<script id="lifedata" type="application/json">{json.dumps(LIFE, separators=(",", ":"))}</script>
<script>
(function () {{
  var L = JSON.parse(document.getElementById('lifedata').textContent), sel = document.getElementById('since');
  function tot(t, i, y) {{ var s, n = 0, v = L.teams[t]; for (s in v) if (+s >= y) n += v[s][i]; return n; }}
  function card(y) {{
    var o = Object.keys(L.teams).filter(function (t) {{ return t !== 'DAL'; }}), c = {{ y: y, seasons: L.last - y + 1 }};
    ['pw', 'con', 'sb', 'title', 'g', 'l'].forEach(function (k, i) {{ c[k] = tot('DAL', i, y); }});
    c.con_o = o.filter(function (t) {{ return tot(t, 1, y) > 0; }}).length;
    c.sb_o = o.filter(function (t) {{ return tot(t, 2, y) > 0; }}).length;
    c.pw_more = o.filter(function (t) {{ return tot(t, 0, y) > c.pw; }}).length;
    c.blown = L.blown.filter(function (b) {{ return b.s >= y; }}).length;
    var pl = L.pol.filter(function (p) {{ return p.s >= y; }}); c.pl = pl.length; c.pl_one = pl.filter(function (p) {{ return p.one; }}).length;
    return c;
  }}
  function rows(c) {{ return [
    [String(c.seasons), c.g + ' games, ' + c.l + ' losses'],
    [String(c.pw), c.pw_more + ' of 31 other fanbases saw more'],
    [String(c.pl), c.pl_one + ' of them by one score'],
    [String(c.blown), 'games Dallas lost after an 80% win probability'],
    [String(c.con), c.con_o + ' of 31 other fanbases played in at least one'],
    [String(c.sb), c.sb_o + ' of 31 other fanbases reached at least one Super Bowl']]; }}
  function show() {{
    var y = +sel.value, r = rows(card(y));
    r.forEach(function (x, i) {{ document.querySelector('[data-k="' + i + '"]').textContent = x[0]; document.querySelector('[data-s="' + i + '"]').textContent = x[1]; }});
    var line = [];
    if (y <= 2011) line.push('the Mavericks won the 2011 NBA title');
    if (y <= 2023) line.push('the Rangers won the 2023 World Series');
    document.getElementById('lifeline').textContent = line.length ? 'Meanwhile, in the same city: ' + line.join(' and ') + '.' : 'Meanwhile, the Mavericks reached the 2024 NBA Finals.';
  }}
  sel.addEventListener('change', show);
}})();
</script>
'''
open(os.path.join(HERE, 'site', 'life.html'), 'w').write(section)
json.dump({str(y): card(y) for y in range(2000, LAST + 1)}, open(os.path.join(HERE, 'site', 'life.check.json'), 'w'), indent=0)
print('life ok', c0)
