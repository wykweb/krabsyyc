#!/usr/bin/env python3
"""Shared Lagoon menu: the same four Lagoons on every site, grouped by MeshCore and Meshtastic.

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
    ]),
]

STYLE = """<style id="lagoon-groups">
body[data-page="krabs-lagoon"] .site-nav .lg{display:inline-flex;align-items:center;gap:2px;height:40px;padding:0 4px 0 8px;
 border:1px solid var(--lg-c);border-radius:8px;background:color-mix(in srgb,var(--lg-c) 10%,transparent)}
body[data-page="krabs-lagoon"] .site-nav .lg.mc{--lg-c:rgba(255,159,67,.7)}
body[data-page="krabs-lagoon"] .site-nav .lg.mt{--lg-c:rgba(103,234,148,.7)}
body[data-page="krabs-lagoon"] .site-nav .lg-label{font-size:.5rem;font-weight:900;letter-spacing:.1em;text-transform:uppercase;
 color:var(--lg-c);line-height:1;margin-right:4px;filter:brightness(1.3)}
body[data-page="krabs-lagoon"] .site-nav .lg a{min-height:32px;padding-inline:7px}
body[data-page="krabs-lagoon"] .site-nav .lg a[aria-current="page"]{border-color:var(--lg-c);color:#fff}
@media (max-width:767px){body[data-page="krabs-lagoon"] .site-nav .lg{border:0;background:none;padding:0;height:auto}
 body[data-page="krabs-lagoon"] .site-nav .lg-label{display:none}}
</style>"""


def menu(current):
    out = []
    for label, cls, sites in LAGOONS:
        cur = ' aria-current="page"'
        links = "".join(f'<a href="{url}"{cur if key == current else ""}>{name}</a>' for key, url, name in sites)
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
    html = html[:i] + menu(current) + html[j:]
    html = html.replace("</head>", STYLE + "\n</head>", 1)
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
