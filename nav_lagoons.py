#!/usr/bin/env python3
"""Shared Lagoon menu: the same Lagoons on every site, grouped by MeshCore, Meshtastic and Chat.

Run last, after the other brand passes:  python nav_lagoons.py index.html --current krabsyyc
"""
import argparse
import re
import sys

LAGOONS = [
    ("MeshCore", "mc", [
        ("krabsyyc", "https://krabsyyc.meshmonitoring.com/", "YYC Krabs Lagoon"),
        ("bearspaw", "https://bearspaw.meshmonitoring.com/", "Bearspaw Den"),
    ]),
    ("Meshtastic", "mt", [
        ("canadamesh", "https://canadamesh.meshmonitoring.com/", "Canada Mesh"),
        ("bearclawyyc", "https://bearclawyyc.meshmonitoring.com/", "Calgary Mesh"),
        ("usamesh", "https://usamesh.meshmonitoring.com/", "USA Mesh"),
    ]),
    ("Chat", "ch", [
        ("lagoonchat", "https://lagoonchat.meshmonitoring.com/", "Lagoon Chat Room"),
    ]),
]

# Same related links at the bottom of the About tab on every site (site-specific links kept in front).
ABOUT_LINKS = [
    ("https://meshdash.meshmonitoring.com/#traffic", "MeshDash"),
    ("https://lagoonchat.meshmonitoring.com/", "Lagoon Chat Room"),
    ("https://meshview2.meshmonitoring.com/chat", "MeshView"),
    ("https://canadamesh.meshmonitoring.com/", "Canada-wide Lagoon"),
    ("https://github.com/n30nex/Krabs-Lagoon", "Krabs Lagoon by n30nex"),
    ("https://meshmonitoring.com/", "MeshMonitoring.com"),
    ("https://albertamesh.ca/", "Alberta Mesh"),
    ("https://wiki.mt.gt/", "Canadaverse Meshtastic"),
    ("https://canadaverse.org/", "Canadaverse MeshCore"),
    ("https://meshcore.ca/", "MeshCore Canada"),
    ("https://potato.meshradionetworks.com/nodes", "Potato Mesh"),
    ("https://meshmonitor.meshmonitoring.com/", "Mesh Monitor"),
]
KEEP_EXTRA = ("cartoyyc.meshmonitoring.com", "corescopeyyc.meshmonitoring.com", "yycmesh.com/")


def about_links(html):
    m = re.search(r'(<nav class="about-links"[^>]*>)(.*?)(</nav>)', html, re.S)
    if not m:
        raise SystemExit("nav_lagoons: about-links not found")
    extras = [a for a in re.findall(r'<a href="[^"]+">[^<]+</a>', m.group(2))
              if any(k in a for k in KEEP_EXTRA)]
    links = extras + [f'<a href="{u}">{t}</a>' for u, t in ABOUT_LINKS]
    return html[:m.start()] + m.group(1) + "".join(links) + m.group(3) + html[m.end():]


STYLE = """<style id="lagoon-groups">
body[data-page="krabs-lagoon"] .site-nav .lg{display:inline-flex;align-items:center;gap:2px;height:40px;padding:0 4px 0 8px;
 border:1px solid var(--lg-c);border-radius:8px;background:color-mix(in srgb,var(--lg-c) 10%,transparent)}
body[data-page="krabs-lagoon"] .site-nav .lg.mc{--lg-c:rgba(255,159,67,.7)}
body[data-page="krabs-lagoon"] .site-nav .lg.mt{--lg-c:rgba(103,234,148,.7)}
body[data-page="krabs-lagoon"] .site-nav .lg.ch{--lg-c:rgba(127,227,255,.75)}
body[data-page="krabs-lagoon"] .site-nav .lg-label{font-size:.5rem;font-weight:900;letter-spacing:.1em;text-transform:uppercase;
 color:var(--lg-c);line-height:1;margin-right:4px;filter:brightness(1.3)}
body[data-page="krabs-lagoon"] .site-nav .lg a{min-height:32px;padding-inline:6px}
@media (min-width:768px){body[data-page="krabs-lagoon"] .site-nav{gap:8px}}
body[data-page="krabs-lagoon"] .site-nav .lg a[aria-current="page"]{border-color:var(--lg-c);color:#fff}
@media (max-width:767px){body[data-page="krabs-lagoon"] .site-nav .lg{border:0;background:none;padding:0;height:auto}
 body[data-page="krabs-lagoon"] .site-nav .lg-label{display:none}}
</style>"""


# A site's own MeshView chat link ("Chat", Meshtastic sites only) moves into the Chat group as "MeshView".
# MeshCore sites get MeshDash's MeshCore Channels in the Chat group instead.
MESHCORE_CHAT = ("https://meshdash.meshmonitoring.com/#mc-channels", "YYC MeshCore Chat")
MESHVIEW_CHAT = re.compile(r'\n[ \t]*<a href="(https://[a-z0-9.-]+\.meshmonitoring\.com/chat)">Chat</a>')


MESHCORE_SITES = {key for _, cls, sites in LAGOONS if cls == "mc" for key, _, _ in sites}


def menu(current, meshview_chat=None):
    out = []
    for label, cls, sites in LAGOONS:
        cur = ' aria-current="page"'
        links = "".join(f'<a href="{url}"{cur if key == current else ""}>{name}</a>' for key, url, name in sites)
        if cls == "ch" and meshview_chat:
            links += f'<a href="{meshview_chat}">MeshView</a>'
        elif cls == "ch" and current in MESHCORE_SITES:
            links += f'<a href="{MESHCORE_CHAT[0]}">{MESHCORE_CHAT[1]}</a>'
        out.append(f'<span class="lg {cls}" role="group" aria-label="{label} Lagoons">'
                   f'<span class="lg-label" aria-hidden="true">{label}</span>{links}</span>')
    return "".join(out)


def apply(html, current):
    start = '<a href="./" aria-current="page">Lagoon</a>'
    i = html.find(start)
    if i < 0:
        if 'id="lagoon-groups"' in html:
            return html, "already applied"
        raise SystemExit("nav_lagoons: Lagoon link not found")
    j = html.find("\n", i)
    nav = html.rfind('<nav class="site-nav"', 0, i)
    m = MESHVIEW_CHAT.search(html, nav, i) if nav >= 0 else None
    meshview_chat = m.group(1) if m else None
    html = html[:i] + menu(current, meshview_chat) + html[j:]
    if m:
        html = html[:m.start()] + html[m.end():]
    html = html.replace("</head>", STYLE + "\n</head>", 1)
    html = about_links(html)
    home = next(url for _, _, sites in LAGOONS for key, url, _ in sites if key == current)
    html, n = re.subn(r'<a class="brand" href="[^"]*">', f'<a class="brand" href="{home}">', html, count=1)
    if not n:
        raise SystemExit("nav_lagoons: brand link not found")
    return html, "applied"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("index")
    ap.add_argument("--current", required=True, choices=[k for _, _, s in LAGOONS for k, _, _ in s])
    a = ap.parse_args()
    html = open(a.index, encoding="utf-8").read()
    html, status = apply(html, a.current)
    open(a.index, "w", encoding="utf-8").write(html)
    print(f"nav_lagoons: {status} ({a.current})")


if __name__ == "__main__":
    sys.exit(main())
