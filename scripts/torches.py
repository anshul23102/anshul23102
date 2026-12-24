"""Lights a torch on assets/wall.svg for everyone who opened a "Light a torch" issue.

One torch per person. Logins are the only visitor input used, and only if they match
GitHub's own username format. Run by .github/workflows/torch.yml.
"""
import base64, json, os, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATE = ROOT / "data/torches.json"
FONT = (ROOT / "scripts/got-subset.b64").read_text().strip()
TITLE, COLS, ROWS = "Light a torch", 25, 2
WALL = {k: "data:image/webp;base64," + base64.b64encode((ROOT / f"assets/wall-{k}.webp").read_bytes()).decode() for k in ("unlit", "glow", "lit")}   # the same stone wall: dark, torchlit without flames, torchlit
LOGIN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})")


def gh(*a):
    return subprocess.run(["gh", *a], check=True, capture_output=True, text=True).stdout


def draw(lit):
    slots = COLS * ROWS
    shown = min(len(lit), slots)
    at = [(88 + (i % COLS) * 51, 192 + (i // COLS) * 74) for i in range(shown)]
    halo = "".join(f'<ellipse cx="{x}" cy="{y - 14}" rx="74" ry="66" fill="url(#h)"/>' for x, y in at)
    slot = "".join(f'<rect x="{x - 25}" y="{y - 46}" width="50" height="72"/>' for x, y in at)
    full = f'width="1400" height="330" href="'
    fires = f'<g mask="url(#m)"><image class="fl" {full}{WALL["glow"]}"/></g><g clip-path="url(#s)"><image {full}{WALL["lit"]}"/></g>' if at else ""
    n = len(lit)
    names = []
    for who in reversed(lit):                       # newest first, as many as fit on the line
        if names and len(", ".join([*names, who])) > 38:
            break
        names.append(who)
    last = "Newest: " + ", ".join(names) if names else "Nobody has lit one yet."
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1400 330" role="img" aria-label="{n} torches lit by visitors. {last}">
<defs><radialGradient id="h"><stop stop-color="#fff"/><stop offset=".42" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient><clipPath id="c"><rect width="1400" height="330" rx="14"/></clipPath><clipPath id="s">{slot}</clipPath><mask id="m">{halo}</mask></defs>
<style>@font-face{{font-family:G;src:url(data:font/woff2;base64,{FONT})}}.n{{font:400 42px G,serif;fill:#eef4f8}}.s{{font:400 20px G,serif;letter-spacing:.05em;word-spacing:.3em;fill:#b9c8d4}}
.fl{{animation:f 1.7s ease-in-out infinite}}@keyframes f{{0%,100%{{opacity:1}}30%{{opacity:.8}}48%{{opacity:.96}}70%{{opacity:.74}}}}
@media (prefers-reduced-motion:reduce){{.fl{{animation:none}}}}</style>
<g clip-path="url(#c)"><image width="1400" height="330" href="{WALL["unlit"]}"/>{fires}</g>
<text class="n" x="60" y="72">{n} {"torch" if n == 1 else "torches"} lit</text>
<text class="s" x="1340" y="68" text-anchor="end">{last}</text></svg>'''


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
