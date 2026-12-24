"""Builds assets/skyline.svg: the last year of contributions as a rendered stone city.

skyline.py data DIR   asks GitHub for the numbers and writes DIR/days.json and DIR/stats.json (needs GITHUB_TOKEN)
city.py DIR/days.json DIR/city.webp   renders the city
skyline.py draw DIR   puts the render and the numbers together
Run daily by .github/workflows/glacier.yml.
"""
import base64, json, os, pathlib, sys, urllib.parse, urllib.request

USER = "anshul23102"
ROOT = pathlib.Path(__file__).resolve().parent.parent
DIR = pathlib.Path(sys.argv[2])
FONT = (ROOT / "scripts/got-subset.b64").read_text().strip()


def call(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": USER})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


if sys.argv[1] == "data":
    cal = call("https://api.github.com/graphql", {"query": """{user(login:"%s"){contributionsCollection{
      contributionCalendar{totalContributions weeks{contributionDays{contributionCount weekday}}}}}}""" % USER})
    cal = cal["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    q = urllib.parse.quote(f"author:{USER} is:pr is:merged -user:{USER}")
    merged = call(f"https://api.github.com/search/issues?per_page=1&q={q}")["total_count"]
    (DIR / "days.json").write_text(json.dumps([[w, d["weekday"], d["contributionCount"]] for w, wk in enumerate(cal["weeks"]) for d in wk["contributionDays"]]))
    (DIR / "stats.json").write_text(json.dumps([cal["totalContributions"], merged]))
    print(cal["totalContributions"], merged)
    sys.exit()

total, merged = map(int, json.loads((DIR / "stats.json").read_text()))
city = (DIR / "city.webp").read_bytes()
assert city[:4] == b"RIFF" and city[8:12] == b"WEBP"
W, H = 1400, 570
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{total:,} contributions in the last year and {merged:,} pull requests merged into other people's repositories">
<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset=".58" stop-color="#04080c" stop-opacity="0"/><stop offset="1" stop-color="#04080c" stop-opacity=".88"/></linearGradient><clipPath id="c"><rect width="{W}" height="{H}" rx="14"/></clipPath></defs>
<style>@font-face{{font-family:G;src:url(data:font/woff2;base64,{FONT})}}
.n{{font:400 66px G,serif;fill:#eef4f8}}.s{{font:400 20px G,serif;letter-spacing:.05em;word-spacing:.3em;fill:#b9c8d4}}</style>
<g clip-path="url(#c)"><image width="{W}" height="{H}" href="data:image/webp;base64,{base64.b64encode(city).decode()}"/><rect width="{W}" height="{H}" fill="url(#g)"/></g>
<text class="n" x="60" y="490">{total:,}</text><text class="s" x="62" y="528">contributions in the last year</text>
<text class="n" x="620" y="490">{merged:,}</text><text class="s" x="622" y="528">pull requests merged into repos I don't own</text>
<text class="s" x="1340" y="48" text-anchor="end">One tower for every day.</text><text class="s" x="1340" y="78" text-anchor="end">The ten busiest burn.</text></svg>'''
(ROOT / "assets/skyline.svg").write_text(svg)
print(total, merged, len(svg))
