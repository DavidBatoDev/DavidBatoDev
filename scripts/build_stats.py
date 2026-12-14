"""Fetch the GitHub stats card and drop the 'Total Issues' row."""
import json, os, re, sys, urllib.request

USER = "DavidBatoDev"
URL = f"https://github-profile-summary-cards.vercel.app/api/cards/stats?username={USER}&theme=tokyonight"
STEP = 25.2  # row height in the card

svg = urllib.request.urlopen(URL, timeout=30).read().decode()
if "Total Stars" not in svg:
    sys.exit("unexpected response, keeping existing card")

# icon group for row index 3 (nested <g> inside a gpsc-item <g>)
svg, n1 = re.subn(r'<g class="gpsc-item" style="--gpsc-i: 3;">\s*<g .*?</g>\s*</g>', "", svg, flags=re.S)
# label + value text for row index 3
svg, n2 = re.subn(r'<text [^>]*--gpsc-i: 3;[^>]*>.*?</text>', "", svg, flags=re.S)
if (n1, n2) != (1, 2):
    sys.exit(f"layout changed ({n1},{n2}), keeping existing card")

# pull the last row (index 4) up, and renumber it
svg = re.sub(r'(--gpsc-i: 4;">\s*<g transform="translate\(0,)([\d.]+)(\))',
             lambda m: f'{m.group(1)}{float(m.group(2)) - STEP:g}{m.group(3)}', svg)
svg = re.sub(r'(<text x="\d+" y=")([\d.]+)("[^>]*--gpsc-i: 4;)',
             lambda m: f'{m.group(1)}{float(m.group(2)) - STEP:g}{m.group(3)}', svg)

# The service only counts public PRs. With a read-only token, use the real total.
def total_prs(token):
    q = json.dumps({"query": 'query{user(login:"%s"){pullRequests{totalCount}}}' % USER}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", q,
        {"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=30))["data"]["user"]["pullRequests"]["totalCount"]

MANUAL_PRS = 218  # hand-set total (public + private); bump it, or add PROFILE_STATS_TOKEN for a live count
token = os.environ.get("PROFILE_STATS_TOKEN")
if token or MANUAL_PRS:
    try:
        prs = total_prs(token) if token else MANUAL_PRS
        svg, n = re.subn(r'(<text x="130" y="[\d.]+" class="gpsc-item" style="--gpsc-i: 2;[^>]*>)[^<]*(</text>)', rf'\g<1>{prs:,}\g<2>', svg)
        print("total PRs ->", prs if n == 1 else f"pattern miss ({n})")
    except Exception as e:
        print("token lookup failed, keeping service value:", e)

open("assets/stats.svg", "w", encoding="utf-8").write(svg)
print("ok")
