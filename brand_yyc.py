"""Relabel the upstream Krabs Lagoon page for the YYC deployment.

Only wording and links change; layout, scripts and artwork are untouched, and the
header keeps the credit and link to Canadaverse and the upstream GitHub repo.
Each replacement is skipped (with a note) if upstream wording has changed.
"""
from pathlib import Path
import sys

SITE = "https://krabsyyc.meshmonitoring.com/"

REPLACEMENTS = [
    ("<title>Krabs Lagoon | Canadaverse</title>", "<title>YYC Krabs Lagoon | MeshMonitoring</title>"),
    ('content="Explore the current public MeshCore Canada snapshot by neighbourhood, role and observed route links."',
     'content="Explore the current YYC (Calgary) MeshCore snapshot by role and observed route links."'),
    ('<link rel="canonical" href="https://canadaverse.org/krab/lagoon/" />', f'<link rel="canonical" href="{SITE}" />'),
    ('content="A cluster-first, accessible view of the current public MeshCore Canada snapshot."',
     'content="A cluster-first, accessible view of the current YYC MeshCore snapshot."'),
    ('<meta property="og:url" content="https://canadaverse.org/krab/lagoon/" />', f'<meta property="og:url" content="{SITE}" />'),
    ('<span class="brand-copy"><strong>Canadaverse</strong><span>Krabs Lagoon</span></span>',
     '<span class="brand-copy"><strong>YYC MeshCore</strong><span>Krabs Lagoon by Canadaverse</span></span>'),
    ('<a href="https://canadaverse.org/">Home</a>', '<a href="https://albertamesh.ca/">Home</a>'),
    ('<a href="https://github.com/n30nex/Krabs-Lagoon">GitHub</a>', '<a href="https://github.com/wykweb/krabsyyc">GitHub</a>'),
    ('<a href="https://live.meshcore.ca/#/map">Map</a>','<a href="https://cartoyyc.meshmonitoring.com/">Map</a>'),
    ('<a href="https://live.meshcore.ca/#/packets">Packets</a>', '<a href="https://corescopeyyc.meshmonitoring.com/#/packets">Packets</a>'),
    ("<p>MeshCore Canada · Beacon</p>", "<p>YYC MeshCore · CoreScope + Beacon</p>"),
    ("<h1 id=\"lagoon-title\">Krabs Lagoon</h1>", "<h1 id=\"lagoon-title\">YYC Krabs Lagoon</h1>"),
    ("Retrieving the latest Beacon snapshot.", "Retrieving the latest YYC snapshot."),
    ("Network observations come from MeshCore Canada. Lagoon uses no local radio.",
     "YYC observations come from CoreScope (local MeshCore observers) and MeshCore Canada's Beacon. Lagoon uses no local radio."),
    ("Network totals come from the Beacon reporting window.", "YYC totals for the last 24 hours."),
    ("Clusters are Lagoon neighbourhoods, not a geographic map. The code names the region that most recently heard a node, not the physical location of the radio. Unassigned nodes stay in “Mesh”.",
     "This YYC Lagoon groups Calgary-area nodes into neighbourhoods by role: repeaters, rooms and companions. It is not a geographic map."),
    ('<a href="https://live.meshcore.ca/#/map">Geographic Map</a><a href="https://live.meshcore.ca/#/packets">Public Packets</a><a href="https://carto.canadaverse.org/">Carto Live</a>',
     '<a href="https://cartoyyc.meshmonitoring.com/">YYC Map</a><a href="https://corescopeyyc.meshmonitoring.com/#/packets">YYC Packets</a><a href="https://canadaverse.org/krab/lagoon/">Canada-wide Lagoon</a><a href="https://github.com/n30nex/Krabs-Lagoon">Krabs Lagoon by n30nex</a>'),
    ("Lines represent consecutive hops identified by Beacon.", "Lines represent neighbours identified by CoreScope and consecutive hops identified by Beacon."),
]


def patch(text):
    missed = []
    for old, new in REPLACEMENTS:
        if old in text:
            text = text.replace(old, new)
        else:
            missed.append(old[:60])
    return text, missed


def main(path):
    file = Path(path)
    text, missed = patch(file.read_text(encoding="utf-8"))
    file.write_text(text, encoding="utf-8")
    for m in missed:
        print("brand_yyc: upstream text not found, left as is:", m)
    print(f"brand_yyc: {len(REPLACEMENTS) - len(missed)}/{len(REPLACEMENTS)} replacements applied")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "/site/public/index.html")
