"""Draws every card in the profile README as an animated SVG.

  python scripts/render_cards.py            redraw from data/contributions.json
  python scripts/render_cards.py --fetch    download fresh contributions first (needs GITHUB_TOKEN)
  STATIC=1 python scripts/render_cards.py   no animation, for checking the layout

Only uses the standard library.
"""
import base64
import datetime as dt
import json
import os
import sys
import urllib.request
from html import escape
from pathlib import Path

USER = "mosalmaan710"
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "contributions.json"
OUT = ROOT / "cards"
STATIC = os.environ.get("STATIC") == "1"

# Same colours as my portfolio site
BG, PAPER, INK, MUTED, LINE = "#f7f7f3", "#ffffff", "#171717", "#6e6e6a", "#deded8"
ACCENT, GREEN = "#ff6b35", "#155e52"
LEVELS = ["#e8e8e2", "#ffd6c6", "#ffae8f", "#ff8455", "#e24e17"]

FONTS = {"G": "grotesk-700.woff2", "I": "inter-400.woff2", "M": "mono-400.woff2"}


# ---------- contributions ----------

def fetch():
    """Ask GitHub for the last year of contributions and save them."""
    query = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
      weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"u": USER}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-cards"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        sys.exit(f"GitHub API error: {body['errors']}")
    names = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
    weeks = body["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [
        {"date": d["date"], "count": d["contributionCount"], "level": names.index(d["contributionLevel"])}
        for w in weeks for d in w["contributionDays"]
    ]
    DATA.write_text(json.dumps(days, indent=0) + "\n")


def longest_streak(days):
    best = run = 0
    for d in days:
        run = run + 1 if d["count"] else 0
        best = max(best, run)
    return best


# ---------- svg helpers ----------

CSS = """
.G{font-family:G,sans-serif;font-weight:700}.I{font-family:I,sans-serif}.M{font-family:M,monospace}
.rise{animation:rise .8s cubic-bezier(.2,.8,.2,1) both}
.fade{animation:fade .5s ease both}
.pop{animation:pop .45s cubic-bezier(.3,1.6,.5,1) both;transform-box:fill-box;transform-origin:center}
.grow{animation:grow .8s cubic-bezier(.2,.9,.2,1) both;transform-box:fill-box;transform-origin:bottom}
.swing{animation:swing .9s cubic-bezier(.3,1.4,.5,1) both;transform-box:fill-box;transform-origin:left bottom}
.pulse{animation:pulse 2s ease-in-out infinite}
.nudge{animation:nudge 2.4s ease-in-out infinite}
.count{opacity:0;animation:flash .05s linear 1}
.sweep{animation:sweep 6s ease-in-out infinite}
@keyframes rise{from{opacity:0;transform:translateY(26px)}}
@keyframes fade{from{opacity:0}}
@keyframes pop{from{opacity:0;transform:scale(.2)}}
@keyframes grow{from{transform:scaleY(0)}}
@keyframes swing{from{opacity:0;transform:translateY(60px) rotate(7deg)}}
@keyframes pulse{50%{opacity:.25}}
@keyframes nudge{50%{transform:translate(3px,-3px)}}
@keyframes flash{0%,100%{opacity:1}}
@keyframes sweep{0%,35%{transform:translateX(-160px)}75%,100%{transform:translateX(520px)}}
"""
OFF = "*{animation:none!important}.count,.motion{display:none}"


def text(x, y, s, size, font="I", fill=INK, cls="", delay=0.0, extra=""):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" class="{font} {cls}" '
            f'style="animation-delay:{delay:.2f}s" {extra}>{escape(str(s))}</text>')


def card(name, w, h, title, body, fonts="GIM", bg=BG, border=True, css=""):
    faces = "".join(
        f"@font-face{{font-family:{k};src:url(data:font/woff2;base64,"
        f"{base64.b64encode((ROOT / 'fonts' / FONTS[k]).read_bytes()).decode()})}}" for k in fonts)
    stop = OFF if STATIC else f"@media(prefers-reduced-motion:reduce){{{OFF}}}"
    edge = f'stroke="{LINE}"' if border else ""
    (OUT / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
        f"<title>{escape(title)}</title><style>{faces}{CSS}{css}{stop}</style>"
        f'<clipPath id="c"><rect width="{w}" height="{h}" rx="16"/></clipPath><g clip-path="url(#c)">'
        f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="16" fill="{bg}" {edge}/>{body}</g></svg>\n')


# ---------- the cards ----------

def hero():
    chars, mask = [b.split("\n") for b in (ROOT / "data" / "hero_art.txt").read_text().strip().split("\n\n")]
    art = []
    for r, (line, bits) in enumerate(zip(chars, mask)):
        y, spans, blocks, i = 48 + r * 8.4, "", "", 0
        while i < len(line):
            j = i
            while j < len(line) and bits[j] == bits[i]:
                j += 1
            colour = "#d3d3cb"
            if bits[i] == "#":  # letters: light code on solid ink blocks
                colour = "#c9c9c2"
                blocks += (f'<rect x="{452 + i * 350 / len(line):.1f}" y="{y - 6.4:.1f}" '
                           f'width="{(j - i) * 350 / len(line):.1f}" height="8.6" fill="{INK}"/>')
            spans += f'<tspan fill="{colour}">{escape(line[i:j])}</tspan>'
            i = j
        art.append(f'<g class="fade" style="animation-delay:{.4 + r * .04:.2f}s">{blocks}'
                   f'<text x="452" y="{y:.1f}" font-size="7.6" textLength="350" class="M">{spans}</text></g>')
    b = f'<circle cx="44" cy="55" r="4.5" fill="{ACCENT}" class="pulse"/>'
    b += text(58, 60, "CSE at SRMIST · open to internships", 14, "M", MUTED, "fade")
    b += text(37, 137, "Muhammad", 66, "G", cls="rise", delay=.1, extra='letter-spacing="-2.5"')
    b += text(37, 203, "Salmaan", 66, "G", cls="rise", delay=.25, extra='letter-spacing="-2.5"')
    # orange shine that passes across the surname
    b += (f'<clipPath id="n"><text x="37" y="203" font-size="66" class="G" letter-spacing="-2.5">Salmaan</text></clipPath>'
          f'<linearGradient id="s"><stop offset="0" stop-color="{ACCENT}" stop-opacity="0"/>'
          f'<stop offset=".5" stop-color="{ACCENT}"/><stop offset="1" stop-color="{ACCENT}" stop-opacity="0"/></linearGradient>'
          f'<g clip-path="url(#n)" class="motion"><rect x="0" y="140" width="150" height="80" fill="url(#s)" '
          f'class="sweep" style="animation-delay:1.2s;animation-fill-mode:both"/></g>')
    b += text(40, 246, "I build coding agents, and the backend", 17, "I", "#3d3d3a", "fade", .6)
    b += text(40, 270, "systems that keep them running.", 17, "I", "#3d3d3a", "fade", .7)
    card("hero", 840, 330, "Muhammad Salmaan. I build coding agents, and the backend systems that keep them running.",
         b + "".join(art))


def mini_coder():
    log = [("read_file", "cart.py", INK), ("run_code", "1 test failed", "#c23b10"),
           ("edit_file", "cart.py", INK), ("run_code", "all tests pass", GREEN)]
    b = text(24, 40, "mini-coder", 25, "G", cls="rise", extra='letter-spacing="-.6"')
    b += text(388, 38, "Python", 13, "M", MUTED, "fade", .2, 'text-anchor="end"')
    b += f'<rect x="24" y="60" width="364" height="112" rx="10" fill="{PAPER}" stroke="{LINE}"/>'
    for i, (tool, result, colour) in enumerate(log):
        y = 85 + i * 24
        b += f'<g class="step" style="animation-delay:{i * .9:.1f}s">'
        b += text(40, y, tool, 14, "M", MUTED) + text(142, y, "→ " + result, 14, "M", colour) + "</g>"
    b += text(24, 218, "15/15", 34, "G", ACCENT, "rise", .4)
    b += text(134, 204, "benchmark tasks passed", 14, "I", INK, "fade", .5)
    b += text(134, 223, "in Python, C and Java", 14, "I", MUTED, "fade", .6)
    b += text(24, 258, "A coding agent built from scratch. It edits, runs", 14.5, "I", "#3d3d3a", "fade", .7)
    b += text(24, 278, "and fixes code inside a locked Docker sandbox.", 14.5, "I", "#3d3d3a", "fade", .8)
    card("mini-coder", 412, 300, "mini-coder: a coding agent built from scratch, 15 of 15 benchmark tasks passed", b,
         css=".step{animation:step 7s linear infinite both}@keyframes step{0%{opacity:0}4%,82%{opacity:1}88%,100%{opacity:0}}")


def checkpoint():
    b = text(24, 40, "Checkpoint", 25, "G", cls="rise", extra='letter-spacing="-.6"')
    b += text(388, 38, "Python + Postgres", 13, "M", MUTED, "fade", .2, 'text-anchor="end"')
    b += f'<rect x="24" y="60" width="364" height="112" rx="10" fill="{PAPER}" stroke="{LINE}"/>'
    for i in range(8):  # two workers take turns, no task is claimed twice
        x, colour = 40 + i * 42.4, (ACCENT, GREEN)[i % 2]
        b += f'<rect x="{x:.1f}" y="78" width="35" height="35" rx="7" fill="#e8e8e2"/>'
        b += f'<rect x="{x:.1f}" y="78" width="35" height="35" rx="7" fill="{colour}" class="claim" style="animation-delay:{i * .4:.1f}s"/>'
    for x, colour, label in ((40, ACCENT, "worker 1"), (150, GREEN, "worker 2")):
        b += f'<circle cx="{x + 5}" cy="143" r="5" fill="{colour}"/>' + text(x + 17, 148, label, 14, "M", MUTED)
    b += f'<circle cx="30" cy="205" r="5" fill="{ACCENT}" class="pulse"/>'
    b += text(44, 211, "Building it now", 18, "G", cls="fade", delay=.4)
    b += text(24, 258, "A durable workflow engine for AI agents. Workers", 14.5, "I", "#3d3d3a", "fade", .7)
    b += text(24, 278, "share one queue and never claim a task twice.", 14.5, "I", "#3d3d3a", "fade", .8)
    card("checkpoint", 412, 300, "Checkpoint: a durable workflow engine for AI agents, in progress", b,
         css=".claim{animation:claim 7s ease infinite both}@keyframes claim{0%{opacity:0}5%,85%{opacity:1}92%,100%{opacity:0}}")


SKILLS = [
    ("Languages", ["Python", "Java", "C", "C++", "SQL"]),
    ("AI", ["LLM agents", "Tool calling", "Prompt design", "Deep learning"]),
    ("Backend", ["FastAPI", "Flask", "PostgreSQL", "MySQL", "Node.js"]),
    ("Web", ["React", "MongoDB", "Tailwind CSS", "Streamlit"]),
    ("Tools", ["Docker", "Git", "GitHub Actions", "Codespaces"]),
]

JOBS = [  # newest first: when, where, role, what I did
    ("Dec 2026 - now", "Acutix Soft", "Intern", "Testing and fixing clinic management software"),
    ("Aug - Sep 2026", "ElevanceSkills", "Data Science Intern", "Computer vision web app and data cleaning"),
    ("May - Jun 2026", "Maverick Realtess", "Data Analyst Intern", "Data analysis for an investment firm"),
]

CERTS = [
    ("Algorithms, Theory and Machines", "Princeton University"),
    ("Claude with Google Vertex AI", "AI course"),
    ("Cyber Security job simulation", "Datacom"),
]


def skills():
    b = text(38, 50, "What I work with", 25, "G", cls="rise", extra='letter-spacing="-.6"')
    b += text(802, 48, "learning now: DSA, full-stack", 13, "M", MUTED, "fade", .3, 'text-anchor="end"')
    n = 0
    for r, (group, items) in enumerate(SKILLS):
        y, x = 74 + r * 42, 150
        b += text(40, y + 20, group, 14, "M", MUTED, "fade", .2 + r * .1)
        for item in items:
            w = len(item) * 8.45 + 28  # mono letters are all the same width
            hot = r < 2 and item in ("Python", "LLM agents")
            b += (f'<g class="pop" style="animation-delay:{.3 + n * .05:.2f}s"><rect x="{x}" y="{y}" width="{w:.1f}" height="31" '
                  f'rx="9" fill="{ACCENT if hot else PAPER}" stroke="{ACCENT if hot else LINE}"/>'
                  + text(f"{x + w / 2:.1f}", y + 20.5, item, 14, "M", INK, extra='text-anchor="middle"') + "</g>")
            x, n = round(x + w + 9, 1), n + 1
    card("skills", 840, 298, "Skills. " + ". ".join(f"{g}: {', '.join(i)}" for g, i in SKILLS), b)


def journey():
    b = text(38, 50, "Experience", 25, "G", cls="rise", extra='letter-spacing="-.6"')
    b += f'<path d="M46 86V{86 + 82 * (len(JOBS) - 1)}" stroke="{LINE}" stroke-width="2"/>'
    for i, (when, where, role, did) in enumerate(JOBS):
        y, d = 91 + i * 82, .3 + i * .2
        b += f'<circle cx="46" cy="{y - 5}" r="6" fill="{INK if i else ACCENT}" stroke="{BG}" stroke-width="3" class="pop" style="animation-delay:{d:.1f}s"/>'
        b += text(68, y, where, 18, "G", cls="fade", delay=d)
        b += text(445, y, when, 13, "M", MUTED, "fade", d, 'text-anchor="end"')
        b += text(68, y + 22, role, 14.5, "I", INK, "fade", d + .1)
        b += text(68, y + 42, did, 14.5, "I", MUTED, "fade", d + .15)
    b += f'<path d="M482 34V306" stroke="{LINE}"/>'
    b += text(518, 50, "Education", 25, "G", cls="rise", delay=.2, extra='letter-spacing="-.6"')
    b += text(518, 84, "B.Tech CSE, SRMIST", 15.5, "I", INK, "fade", .4)
    b += text(518, 105, "Second year · CGPA 8.5", 14.5, "I", MUTED, "fade", .5)
    b += text(518, 158, "Certificates", 25, "G", cls="rise", delay=.4, extra='letter-spacing="-.6"')
    for i, (what, who) in enumerate(CERTS):
        y = 189 + i * 46
        b += text(518, y, what, 15.5, "I", INK, "fade", .6 + i * .1) + text(518, y + 19, who, 13, "M", MUTED, "fade", .65 + i * .1)
    card("journey", 840, 336, "Experience, education and certificates", b)


def activity(days):
    total = sum(d["count"] for d in days)
    end = dt.date.fromisoformat(days[-1]["date"])
    months = []
    y, m = end.year, end.month
    for _ in range(12):
        months.insert(0, f"{y}-{m:02d}")
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    sums = [sum(d["count"] for d in days if d["date"].startswith(k)) for k in months]
    top = max(max(sums), 1)

    def label(k):
        return dt.date.fromisoformat(k + "-01").strftime("%b")

    b = text(40, 46, "The last 12 months on GitHub", 14, "M", MUTED, "fade")
    for i in range(16):  # count up from zero
        b += text(38, 98, f"{round(total * (i / 16) ** .6):,}", 50, "G", cls="count", delay=.2 + i * .05,
                  extra='letter-spacing="0"')
    b += (f'<g class="fade" style="animation-delay:1s;animation-duration:.01s"><text x="38" y="98" font-size="50" '
          f'class="G" fill="{INK}">{total:,}<tspan font-size="26" letter-spacing="-.5" dx="12" '
          f'fill="{MUTED}">contributions</tspan></text></g>')
    for i, (k, n) in enumerate(zip(months, sums)):
        x, h = 40 + i * 44, max(3, n / top * 110)
        best = n == top
        b += (f'<rect x="{x}" y="{252 - h:.1f}" width="34" height="{h:.1f}" rx="{min(5, h / 2):.1f}" '
              f'fill="{ACCENT if best else INK if n else LINE}" class="grow" style="animation-delay:{.5 + i * .06:.2f}s"/>')
        if n:
            b += text(x + 17, f"{244 - h:.1f}", n, 13, "M", INK, "pop", 1.2 + i * .06, 'text-anchor="middle"')
        b += text(x + 17, 274, label(k), 13, "M", MUTED, "fade", .5 + i * .06, 'text-anchor="middle"')

    streak = longest_streak(days)
    third = (f"{streak} days", "longest streak") if streak >= 7 else (label(months[sums.index(max(sums))]), "busiest month")
    facts = [(sum(d["count"] > 0 for d in days), "active days"),
             (max(d["count"] for d in days), "on the busiest day"), third]
    for i, (big, small) in enumerate(facts):
        y = 72 + i * 82
        b += text(622, y, big, 36, "G", cls="rise", delay=.6 + i * .15)
        b += text(622, y + 23, small, 14.5, "I", MUTED, "fade", .8 + i * .15)
        if i < 2:
            b += f'<path d="M622 {y + 39}H800" stroke="{LINE}"/>'
    card("activity", 840, 300, f"{total} contributions in the last 12 months", b)


def graph(days):
    first = dt.date.fromisoformat(days[0]["date"])
    lead = (first.weekday() + 1) % 7  # GitHub weeks start on Sunday
    b = text(38, 50, "My year, in orange", 25, "G", cls="rise", extra='letter-spacing="-.6"')
    b += text(802, 48, "refreshed daily", 13, "M", MUTED, "fade", .3, 'text-anchor="end"')
    last_label = -9
    for i, d in enumerate(days):
        col, row = divmod(i + lead, 7)
        x = 40 + col * 14.4
        b += (f'<rect x="{x:.1f}" y="{74 + row * 14.4:.1f}" width="11.6" height="11.6" rx="3" fill="{LEVELS[d["level"]]}" '
              f'class="pop" style="animation-delay:{.3 + col * .025 + row * .02:.2f}s"/>')
        if d["date"].endswith("-01") and col - last_label > 2 and col < 51:
            b += text(f"{x:.1f}", 195, dt.date.fromisoformat(d["date"]).strftime("%b"), 13, "M", MUTED, "fade", .4 + col * .025)
            last_label = col
    card("graph", 840, 216, "Contribution graph", b)


def tile(name, bg, fg, title, line1, line2, delay):
    b = f'<g class="swing" style="animation-delay:{delay}s"><rect width="273" height="150" rx="16" fill="{bg}"/>'
    b += text(22, 45, title, 25, "G", fg, extra='letter-spacing="-.6"')
    b += f'<path d="M237 40l12-12m-9 0h9v9" fill="none" stroke="{fg}" stroke-width="2" class="nudge"/>'
    b += text(22, 105, line1, 15.5, "I", fg) + text(22, 126, line2, 15.5, "I", fg) + "</g>"
    card(name, 273, 150, f"{title}: {line1} {line2}", b, "GI", "none", False)


if __name__ == "__main__":
    if "--fetch" in sys.argv:
        fetch()
    days = json.loads(DATA.read_text())
    OUT.mkdir(exist_ok=True)
    hero()
    mini_coder()
    checkpoint()
    skills()
    journey()
    activity(days)
    graph(days)
    tile("portfolio", ACCENT, INK, "Portfolio", "Projects, skills and", "experience in one place.", .1)
    tile("linkedin", GREEN, "#ffffff", "LinkedIn", "Open to SWE and applied", "ML internships.", .25)
    tile("devlog", INK, "#ffffff", "Dev log", "How I built mini-coder,", "day by day.", .4)
    print("Drew", len(list(OUT.glob("*.svg"))), "cards")
