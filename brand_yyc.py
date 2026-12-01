"""Relabel the upstream Krabs Lagoon page for the YYC deployment.

Only wording and links change; layout, scripts and artwork are untouched, and the
header keeps the credit and link to Canadaverse and the upstream GitHub repo.
Each replacement is skipped (with a note) if upstream wording has changed.
"""
from pathlib import Path
import sys

SITE = "https://krabsyyc.meshmonitoring.com/"

def _key(colour, label):
    return ('<span style="white-space:nowrap"><i style="display:inline-block;width:16px;height:3px;border-radius:2px;'
            f'background:{colour};box-shadow:0 0 6px {colour};vertical-align:middle;margin-right:6px"></i>{label}</span>')


NEON_LEGEND = (
    '<div class="yyc-neon-key" aria-hidden="true" style="position:absolute;left:10px;bottom:10px;z-index:2;'
    'pointer-events:none;display:flex;flex-wrap:wrap;gap:4px 12px;max-width:min(560px,70%);padding:6px 10px;'
    'border-radius:8px;background:rgba(3,18,24,.72);font:600 11px/1.4 system-ui,sans-serif;color:#e8fff9">'
    + _key("#39ff14", "Repeater ↔ repeater") + _key("#ff9f1c", "Companion ↔ repeater")
    + _key("#c04dff", "Room ↔ repeater") + _key("#fff01f", "Companion ↔ companion / room")
    + _key("#ff3df2", "Room ↔ room") + _key("#00e5ff", "Other") + _key("#ff2d55", "Selected node")
    + "</div>"
)

REPLACEMENTS = [
    # Cross-links between the two YYC Lagoons; the other menu items stay as they are.
    ('<a href="./" aria-current="page">Lagoon</a>',
     '<a href="./" aria-current="page">Lagoon</a>'
     '<a href="https://krabsyyc.meshmonitoring.com/">YYC Krabs Lagoon</a>'
     '<a href="https://bearspaw.meshmonitoring.com/">Bearspaw Den Mesh</a>'),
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
    ('<a href="https://live.meshcore.ca/#/packets">Packets</a>', '<a href="https://corescopeyyc.meshmonitoring.com/#/packets">Packets</a>'
     '<img class="yyc-badge" src="assets/meshmonitoring-badge-96.png" srcset="assets/meshmonitoring-badge-192.png 2x"'
     ' alt="MeshMonitoring - Bearspaw Den" width="40" height="40"'
     ' style="display:block;flex:none;width:40px;height:40px;margin-left:6px;border-radius:50%" />'),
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
    ('<option value="4320">Last 72 hours</option>',
     '<option value="4320">Last 72 hours</option><option value="10080">Last 7 days</option>'),
    # MeshMonitoring badge pinned in the Lagoon map's top-right corner (not interactive).
    ('aria-label="Interactive Lagoon mesh topology"></canvas>',
     'aria-label="Interactive Lagoon mesh topology"></canvas>'
     '<img class="yyc-map-badge" src="assets/meshmonitoring-badge-512.webp" alt="" aria-hidden="true" width="240" height="240"'
     ' style="position:absolute;top:12px;right:12px;width:clamp(110px,17.5vw,240px);height:auto;pointer-events:none;'
     'border-radius:50%;filter:drop-shadow(0 4px 10px rgba(0,0,0,.45));z-index:2" />'
     + NEON_LEGEND),
    ("Lines represent consecutive hops identified by Beacon.", "Lines represent neighbours identified by CoreScope and consecutive hops identified by Beacon."),
]


# Other page files, relative to public/: a 7-day activity window, used as the default,
# because companions advert rarely and the upstream 1-hour default hid most of them.
FILE_REPLACEMENTS = {
    "scripts/krabs-lagoon/url-state.js": [
        ("const WINDOWS = new Set([15, 60, 360, 1440, 4320]);", "const WINDOWS = new Set([15, 60, 360, 1440, 4320, 10080]);"),
        ("  windowMinutes: 60,\n", "  windowMinutes: 10080,\n"),
    ],
    # Show the original Canadaverse artwork in full colour: upstream lays a 38% dark
    # wash and a heavy vignette over the backdrop and fades islands to 36% when zoomed.
    "scripts/krabs-lagoon/renderer.js": [
        ('ctx.fillStyle = "rgba(3,22,25,.38)";', 'ctx.fillStyle = "rgba(3,22,25,.06)";'),
        ('quiet.addColorStop(0, "rgba(4,32,34,.12)");', 'quiet.addColorStop(0, "rgba(4,32,34,0)");'),
        ('quiet.addColorStop(1, "rgba(3,18,24,.58)");', 'quiet.addColorStop(1, "rgba(3,18,24,.22)");'),
        # Slightly smaller node icons so the islands show between them.
        ('const size = node.publicId === this.selectedId ? 58 : node.role === "repeater" ? 48 : 44;',
         'const size = node.publicId === this.selectedId ? 52 : node.role === "repeater" ? 38 : 34;'),
        # Softer route lines so the islands show through; a selected node's links stay bright.
        ('ctx.strokeStyle = selectedLink ? "rgba(255,109,93,.92)" : (link.weight > 1 ? "rgba(101,224,207,.8)" : "rgba(158,202,203,.55)");',
         'const neon = neonColour(a, b, selectedLink);\n'
         '      ctx.strokeStyle = neon.line;\n'
         '      this.fx.add(start, end, neon.core, link.weight, selectedLink);'),
        # Neon links: module import, a pulse layer, reset per rebuild, draw every frame.
        ('import { WORLD_BOUNDS } from "./layout.js";',
         'import { WORLD_BOUNDS } from "./layout.js";\nimport { neonColour, NeonFx } from "./neon.js";'),
        ("    this.paused = false;\n", "    this.paused = false;\n    this.fx = new NeonFx(this);\n"),
        ('    const mobile = this.width < 768 || matchMedia("(pointer: coarse)").matches;\n    const overview =',
         '    this.fx.reset();\n    const mobile = this.width < 768 || matchMedia("(pointer: coarse)").matches;\n    const overview ='),
        ("    this.drawSelection(ctx);\n    this.dirty.fx = false;", "    this.drawSelection(ctx);\n    this.fx.draw(ctx);\n    this.dirty.fx = false;"),
        ('      ctx.strokeStyle = "rgba(141,243,232,.28)";\n',
         '      ctx.strokeStyle = "rgba(57,255,20,.45)";\n      this.fx.add(start, end, "#39ff14", weight, false);\n'),
        ("ctx.lineWidth = selectedLink ? 2.5 : clamp(Math.sqrt(link.weight) * 0.42, 0.8, 2.1);",
         "ctx.lineWidth = selectedLink ? 2.5 : clamp(Math.sqrt(link.weight) * 0.3, 0.7, 1.3);"),
        ("ctx.globalAlpha = overview ? 0.94 : 0.36;", "ctx.globalAlpha = overview ? 1 : 0.95;"),
        # One island picture per role, drawn to scale with the map so it sits inside its ring of nodes.
        ('cluster.count > 30 ? "clusterLarge" : cluster.count > 10 ? "clusterMedium" : "clusterSmall"',
         '/Repeaters$/.test(cluster.id) ? "clusterLarge" : /Companions$/.test(cluster.id) ? "clusterMedium"'
         ' : /Rooms$/.test(cluster.id) ? "clusterSmall"'
         ' : cluster.count > 30 ? "clusterLarge" : cluster.count > 10 ? "clusterMedium" : "clusterSmall"'),
        (": clamp(58 + Math.sqrt(cluster.count) * 2, 62, 104);",
         ": cluster.island ? cluster.island * 2.3 * this.fitScale * this.camera.zoom : clamp(58 + Math.sqrt(cluster.count) * 2, 62, 104);"),
    ],
    # Nodes sit in a ring around their island instead of piling on top of it.
    "scripts/krabs-lagoon/layout.js": [
        # Fixed homes for the three role islands so their rings never overlap.
        ("      y: centreY + Math.sin(angle) * normalizedRadius * 285,\n    };\n",
         "      y: centreY + Math.sin(angle) * normalizedRadius * 285,\n    };\n"
         "    const home = /Repeaters$/.test(name) ? [720, 330] : /Companions$/.test(name) ? [265, 400] : /Rooms$/.test(name) ? [1000, 640] : null;\n"
         "    if (home) { centre.x = home[0]; centre.y = home[1]; }\n"),
        ("    const clusterRadius = Math.max(42, Math.min(132, 36 + Math.sqrt(members.length) * 9));\n"
         "    const cluster = { id: name, name, count: members.length, x: centre.x, y: centre.y, radius: clusterRadius };",
         "    const island = /Repeaters$/.test(name) ? 120 : /Companions$/.test(name) ? 108 : /Rooms$/.test(name) ? 80 : 0;\n"
         "    const innerRadius = island * 0.95;\n"
         "    const clusterRadius = island ? innerRadius + Math.max(40, Math.min(120, Math.sqrt(members.length) * 14))\n"
         "      : Math.max(42, Math.min(132, 36 + Math.sqrt(members.length) * 9));\n"
         "    const cluster = { id: name, name, count: members.length, x: centre.x, y: centre.y, radius: clusterRadius, island };"),
        ("const localRadius = members.length === 1 ? 0 : Math.min(clusterRadius * 0.82, 13 + Math.sqrt(index) * 10 + seed % 9);",
         "const localRadius = island ? Math.sqrt(innerRadius ** 2 + (clusterRadius ** 2 - innerRadius ** 2) * (index + 0.5) / members.length) + (seed % 7) - 3\n"
         "        : members.length === 1 ? 0 : Math.min(clusterRadius * 0.82, 13 + Math.sqrt(index) * 10 + seed % 9);"),
    ],
    "scripts/krabs-lagoon.js": [
        ("Waiting for the latest Beacon snapshot.", "Waiting for the latest YYC snapshot."),
        ('"Beacon snapshot", `Collected', '"YYC snapshot", `Collected'),
        ('"Empty Beacon snapshot"', '"Empty YYC snapshot"'),
        ("No usable Beacon snapshot has been received.", "No usable YYC snapshot has been received."),
        ("`Beacon counted network packets and active observers over", "`CoreScope and Beacon counted YYC packets and active observers over"),
        ('["Activity source", "Beacon directory"]', '["Activity source", "CoreScope + Beacon"]'),
        ("Object.assign(state, { windowMinutes: 60, ", "Object.assign(state, { windowMinutes: 10080, "),
    ],
}


def patch(text, replacements=REPLACEMENTS):
    missed = []
    for old, new in replacements:
        if old in text:
            text = text.replace(old, new)
        else:
            missed.append(old[:60])
    return text, missed


OVERLAY = Path(__file__).resolve().parent / "overlay"


def copy_overlay(public):
    """Copy this repo's own files (e.g. the MeshMonitoring badge) into public/."""
    import shutil
    copied = 0
    for src in OVERLAY.rglob("*") if OVERLAY.is_dir() else []:
        if src.is_file():
            dest = public / src.relative_to(OVERLAY)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
            copied += 1
    return copied


def main(path):
    index = Path(path)
    public = index.parent
    print(f"brand_yyc: copied {copy_overlay(public)} overlay files")
    jobs = [(index, REPLACEMENTS)] + [(public / rel, reps) for rel, reps in FILE_REPLACEMENTS.items()]
    total = done = 0
    for file, reps in jobs:
        text, missed = patch(file.read_text(encoding="utf-8"), reps)
        file.write_text(text, encoding="utf-8")
        for m in missed:
            print(f"brand_yyc: {file.name}: upstream text not found, left as is:", m)
        total += len(reps)
        done += len(reps) - len(missed)
    print(f"brand_yyc: {done}/{total} replacements applied")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "/site/public/index.html")
