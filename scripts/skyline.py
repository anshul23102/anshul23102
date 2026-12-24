"""Draws the last year of contributions as an isometric city of ice (assets/skyline.svg).

Standard library only. Needs GITHUB_TOKEN. Run daily by .github/workflows/glacier.yml.
"""
import json, os, pathlib, urllib.parse, urllib.request

USER = "anshul23102"
ROOT = pathlib.Path(__file__).resolve().parent.parent
TOKEN = os.environ["GITHUB_TOKEN"]
FONT = (ROOT / "scripts/unbounded-subset.b64").read_text().strip()


def call(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {TOKEN}", "User-Agent": USER})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


cal = call("https://api.github.com/graphql", {"query": """{user(login:"%s"){contributionsCollection{
  contributionCalendar{totalContributions weeks{contributionDays{contributionCount weekday}}}}}}""" % USER})
cal = cal["data"]["user"]["contributionsCollection"]["contributionCalendar"]
q = urllib.parse.quote(f"author:{USER} is:pr is:merged -user:{USER}")
merged = call(f"https://api.github.com/search/issues?per_page=1&q={q}")["total_count"]

W, H, A, B = 1400, 570, 11.6, 5.8          # canvas, half-width and half-height of one tile
X0, Y0 = 150, 176
days = [(w, d["weekday"], d["contributionCount"]) for w, wk in enumerate(cal["weeks"]) for d in wk["contributionDays"]]
top = max(n for *_, n in days) or 1
hot = sorted((n for *_, n in days), reverse=True)[9]   # the ten busiest days burn

out = []
for w, d, n in sorted(days, key=lambda t: (t[0] + t[1], t[0])):
    x, y = X0 + (w - d) * A * 1.72 + 6 * A, Y0 + (w + d) * B * .62 + d * B
    h = 3 + 190 * (n / top) ** .62 if n else 2
    k = "f" if n and n >= hot else "e" if not n else "a" if n < top * .08 else "b" if n < top * .25 else "c"
    a, b = A * .86, B * .86
    pts = lambda *p: " ".join(f"{px:.1f},{py:.1f}" for px, py in p)
    out.append(f'<g class="t {k}" style="animation-delay:{w * 22 + d * 30}ms">'
               f'<polygon class="l" points="{pts((x-a,y),(x,y+b),(x,y+b-h),(x-a,y-h))}"/>'
               f'<polygon class="r" points="{pts((x+a,y),(x,y+b),(x,y+b-h),(x+a,y-h))}"/>'
               f'<polygon class="u" points="{pts((x-a,y-h),(x,y-b-h),(x+a,y-h),(x,y+b-h))}"/></g>')

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{cal['totalContributions']:,} contributions in the last year and {merged:,} pull requests merged into other people's repositories">
<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#0d3247"/><stop offset="1" stop-color="#061722"/></linearGradient>
<radialGradient id="glow"><stop stop-color="#ff8c32" stop-opacity=".34"/><stop offset="1" stop-color="#ff8c32" stop-opacity="0"/></radialGradient></defs>
<style>@font-face{{font-family:U;src:url(data:font/woff2;base64,{FONT})}}
.n{{font:800 58px U,sans-serif;fill:#e4f6fd}}.s{{font:400 23px -apple-system,"Segoe UI",Helvetica,Arial,sans-serif;fill:#a8d3e4}}
.t{{transform-box:fill-box;transform-origin:50% 100%;animation:up .9s cubic-bezier(.2,.9,.3,1.15) backwards}}@keyframes up{{from{{transform:scaleY(.2)}}}}
.e .l{{fill:#0b2a3b}}.e .r{{fill:#0a2433}}.e .u{{fill:#12394d}}
.a .l{{fill:#1c5a75}}.a .r{{fill:#154a62}}.a .u{{fill:#3d8dab}}
.b .l{{fill:#3286a6}}.b .r{{fill:#236d8b}}.b .u{{fill:#78c6e0}}
.c .l{{fill:#62b6d3}}.c .r{{fill:#4197b7}}.c .u{{fill:#d3f1fb}}
.f .l{{fill:#e8792b}}.f .r{{fill:#b9561a}}.f .u{{fill:#ffd9a3}}
@media (prefers-reduced-motion:reduce){{.t{{animation:none}}}}</style>
<rect width="{W}" height="{H}" rx="28" fill="url(#bg)"/><ellipse cx="1050" cy="470" rx="420" ry="190" fill="url(#glow)"/>
{"".join(out)}
<text class="n" x="60" y="480">{cal["totalContributions"]:,}</text><text class="s" x="62" y="520">contributions in the last year</text>
<text class="n" x="450" y="480">{merged:,}</text><text class="s" x="452" y="520">pull requests merged into repos I don't own</text>
<text class="s" x="1340" y="64" text-anchor="end">One block per day. The ten busiest days burn.</text></svg>'''
(ROOT / "assets/skyline.svg").write_text(svg)
print(cal["totalContributions"], merged, len(svg))
