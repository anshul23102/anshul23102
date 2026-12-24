"""Lights a torch on assets/wall.svg for everyone who opened a "Light a torch" issue.

One torch per person. Logins are the only visitor input used, and only if they match
GitHub's own username format. Run by .github/workflows/torch.yml.
"""
import json, os, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATE = ROOT / "data/torches.json"
FONT = (ROOT / "scripts/got-subset.b64").read_text().strip()
TITLE, COLS, ROWS = "Light a torch", 25, 2
LOGIN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})")


def gh(*a):
    return subprocess.run(["gh", *a], check=True, capture_output=True, text=True).stdout


def draw(lit):
    slots = COLS * ROWS
    shown = min(len(lit), slots)
    g = []
    for i in range(slots):
        x, y = 88 + (i % COLS) * 51, 192 + (i // COLS) * 74
        on = i < shown
        g.append(f'<g transform="translate({x} {y})">' + (
            f'<circle r="34" cy="-10" fill="url(#h)"/><g class="fl" style="animation-delay:-{i * 137 % 900}ms">'
            '<path d="M0-34C9-20 11-12 8-5 6 1-6 1-8-5-11-13-3-20 0-34Z" fill="#ff8a2b"/>'
            '<path d="M0-21C5-13 6-8 4-4 2 0-3 0-4-4-6-9-1-13 0-21Z" fill="#ffe2ad"/></g>' if on else
            '<path d="M-6-3 0-9 6-3" fill="none" stroke="#3a7c97" stroke-width="2"/>') +
            f'<path d="M-5 0H5L2.5 20H-2.5Z" fill="{"#7a5233" if on else "#235167"}"/></g>')
    n = len(lit)
    names = []
    for who in reversed(lit):                       # newest first, as many as fit on the line
        if names and len(", ".join([*names, who])) > 38:
            break
        names.append(who)
    last = "Newest: " + ", ".join(names) if names else "Nobody has lit one yet."
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1400 330" role="img" aria-label="{n} torches lit by visitors. {last}">
<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#1a5067"/><stop offset="1" stop-color="#08202e"/></linearGradient>
<radialGradient id="h"><stop stop-color="#ff9a3d" stop-opacity=".55"/><stop offset="1" stop-color="#ff9a3d" stop-opacity="0"/></radialGradient></defs>
<style>@font-face{{font-family:G;src:url(data:font/woff2;base64,{FONT})}}.n{{font:400 42px G,serif;fill:#e4f6fd}}.s{{font:400 20px G,serif;letter-spacing:.05em;word-spacing:.3em;fill:#b5dbe9}}
.fl{{transform-box:fill-box;transform-origin:50% 100%;animation:f .9s ease-in-out infinite alternate}}@keyframes f{{0%{{transform:scale(1,.9) skewX(-4deg)}}50%{{transform:scale(.92,1.1) skewX(3deg)}}100%{{transform:scale(1.05,.97) skewX(5deg)}}}}
@media (prefers-reduced-motion:reduce){{.fl{{animation:none}}}}</style>
<rect width="1400" height="330" rx="28" fill="url(#bg)"/>
<path d="M0 150 210 118 330 152 520 122 700 156 905 120 1090 150 1260 124 1400 146V28A28 28 0 0 0 1372 0H28A28 28 0 0 0 0 28Z" fill="#0b2a3b" opacity=".55"/>
<text class="n" x="60" y="72">{n} {"torch" if n == 1 else "torches"} lit</text>
<text class="s" x="1340" y="68" text-anchor="end">{last}</text>
{"".join(g)}</svg>'''


lit = json.loads(STATE.read_text()) if STATE.exists() else []
done = []
if "--draw" not in sys.argv:
    for it in reversed(json.loads(gh("issue", "list", "--state", "open", "--limit", "100", "--json", "number,title,author"))):
        who = it["author"]["login"]
        if it["title"].strip() == TITLE and LOGIN.fullmatch(who):
            if who not in lit:
                lit.append(who)
            done.append(str(it["number"]))
STATE.write_text(json.dumps(lit, indent=0) + "\n")
(ROOT / "assets/wall.svg").write_text(draw(lit))
pathlib.Path(os.environ.get("DONE_FILE", "/dev/null")).write_text("\n".join(done))
print(len(lit), "lit;", len(done), "issues handled")
