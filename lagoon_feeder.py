"""YYC feeder for Krabs Lagoon.

Builds the Lagoon's public snapshot (schema 2) for one region from two sources:

* CoreScope  - the YYC MeshCore analyzer that already reads the local MQTT feeds
* Beacon     - MeshCore Canada's public API (live.meshcore.ca), filtered by IATA

Nodes from both are merged by public key, so every node heard by either source
appears once. Islands are split by role (Repeaters / Rooms / Companions).

The upstream Krabs Lagoon checkout supplies the Beacon normaliser and the
public-id hashing, so ids and privacy rules stay identical to the original.
No coordinates, public keys or source addresses are written to the snapshot.
"""
import argparse
import json
import os
from datetime import datetime
from pathlib import Path
import re
import sys
import tempfile
import time
from urllib.parse import urljoin
from urllib.request import Request, urlopen

HEX_KEY = re.compile(r"[a-f0-9]{64}", re.I)
MAX_BYTES = 6_000_000
DAY = 86_400_000
USER_AGENT = "Krabs-Lagoon-YYC/1 (+https://github.com/wykweb/krabsyyc)"
ROLE_CLUSTERS = {"repeater": "Repeaters", "room": "Rooms", "companion": "Companions"}
ROLE_ALIASES = {"room_server": "room", "room": "room", "companion": "companion", "repeater": "repeater",
                "observer": "observer"}


def get_json(base, path, timeout=9):
    req = Request(urljoin(base, path), headers={"Accept": "application/json", "User-Agent": USER_AGENT})
    with urlopen(req, timeout=timeout) as response:
        if response.headers.get_content_type() != "application/json":
            raise ValueError("source did not return JSON")
        body = response.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            raise ValueError("response exceeded the size limit")
        return json.loads(body)


def iso_ms(value, now):
    if not isinstance(value, str) or not value:
        return None
    try:
        ms = int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp() * 1000)
    except ValueError:
        return None
    return ms if 946684800000 <= ms <= now + 60_000 else None


def clean_name(name):
    name = " ".join(name.split())[:100] if isinstance(name, str) else ""
    return "Unnamed node" if not name or HEX_KEY.search(name) else name


def cluster_for(region, role):
    return f"{region} {ROLE_CLUSTERS.get(role, 'Repeaters')}"


# ---------------------------------------------------------------- CoreScope
def corescope_part(nodes_doc, graph_doc, stats_doc, observers_doc, public_id, now, max_age_days):
    """Nodes keyed by public id, links keyed by sorted id pair, plus stats."""
    if not isinstance(nodes_doc, dict) or not isinstance(nodes_doc.get("nodes"), list):
        raise ValueError("Unexpected CoreScope node list")
    observer_keys = set()
    for obs in (observers_doc or {}).get("observers") or []:
        if isinstance(obs, dict) and isinstance(obs.get("id"), str) and HEX_KEY.fullmatch(obs["id"]):
            observer_keys.add(obs["id"].lower())
    nodes, by_key = {}, {}
    for raw in nodes_doc["nodes"]:
        if not isinstance(raw, dict):
            continue
        key = raw.get("public_key")
        if not isinstance(key, str) or not HEX_KEY.fullmatch(key):
            continue  # observer labels and bridge names are not radios
        last = max(filter(None, (iso_ms(raw.get("last_seen"), now), iso_ms(raw.get("last_heard"), now))),
                   default=None)
        if last is not None and now - last > max_age_days * DAY:
            continue
        rid = public_id(key)
        by_key[key.lower()] = rid
        nodes[rid] = {"id": rid, "name": clean_name(raw.get("name")),
                      "role": ROLE_ALIASES.get(raw.get("role"), "other"),
                      "observer": key.lower() in observer_keys, "lastSeen": last}
    links = {}
    for edge in (graph_doc or {}).get("edges") or []:
        if not isinstance(edge, dict) or edge.get("ambiguous"):
            continue
        a, b = (by_key.get(str(edge.get(k, "")).lower()) for k in ("source", "target"))
        if not a or not b or a == b:
            continue
        weight = edge.get("weight")
        hits = weight if type(weight) is int and weight > 0 else 1
        seen = [nodes[x]["lastSeen"] for x in (a, b) if nodes[x]["lastSeen"]]
        links[tuple(sorted((a, b)))] = (hits, min(seen) if len(seen) == 2 else None)
    stats = {}
    if isinstance(stats_doc, dict):
        if type(stats_doc.get("packetsLast24h")) is int:
            stats["totalPackets"] = stats_doc["packetsLast24h"]
    active = 0
    for obs in (observers_doc or {}).get("observers") or []:
        seen = iso_ms(obs.get("last_seen"), now) if isinstance(obs, dict) else None
        active += 1 if seen and now - seen <= DAY else 0
    stats["activeObservers"] = active
    return nodes, links, stats


def fetch_corescope(base, public_id, now, max_age_days):
    return corescope_part(get_json(base, "api/nodes?limit=2000"),
                          get_json(base, "api/analytics/neighbor-graph", timeout=20),
                          get_json(base, "api/stats"), get_json(base, "api/observers"),
                          public_id, now, max_age_days)


# ---------------------------------------------------------------- Beacon
def beacon_part(snap, region):
    """Upstream normalised Beacon snapshot -> same shape as corescope_part."""
    nodes = {n["id"]: dict(n) for n in snap["nodes"] if n.get("cluster") == region}
    links = {tuple(sorted((l["from"], l["to"]))): (l["routes"], l["lastSeen"]) for l in snap["links"]
             if l["from"] in nodes and l["to"] in nodes}
    return nodes, links, dict(snap["stats"]), snap["coverage"]["sampledRoutes"]


def fetch_beacon(api, region, upstream, now):
    payloads = [get_json(api, f"nodes?limit=1000&iatas={region}"), get_json(api, f"routes?limit=150&iata={region}"),
                get_json(api, f"stats/overview?iata={region}")]
    # Upstream picks the IATA that heard a node most recently; with the YYC filter
    # every node was heard in YYC, so pin the cluster to the region.
    for item in payloads[0].get("items") or []:
        if isinstance(item, dict) and isinstance(item.get("iatas"), list):
            item["iatas"] = [i for i in item["iatas"] if isinstance(i, dict) and i.get("iata") == region]
    return beacon_part(upstream.normalize(*payloads, now), region)


# ---------------------------------------------------------------- merge
def merge(region, now, cs=None, bc=None, max_age_days=None):
    if cs is None and bc is None:
        raise ValueError("No source answered; keeping the previous snapshot")
    nodes, links = {}, {}
    for part in (cs, bc):
        if part is None:
            continue
        for rid, n in part[0].items():
            old = nodes.get(rid)
            if old is None:
                nodes[rid] = dict(n)
                continue
            if old["name"] == "Unnamed node" or (n["name"] != "Unnamed node" and (n["lastSeen"] or 0) > (old["lastSeen"] or 0)):
                old["name"] = n["name"]
            if old["role"] in ("other", "observer") and n["role"] not in ("other", "observer"):
                old["role"] = n["role"]
            old["observer"] = old["observer"] or n["observer"]
            old["lastSeen"] = max(filter(None, (old["lastSeen"], n["lastSeen"])), default=None)
        for pair, (hits, seen) in part[1].items():
            h0, s0 = links.get(pair, (0, None))
            links[pair] = (h0 + hits, max(filter(None, (s0, seen)), default=None))
    if max_age_days:
        nodes = {rid: n for rid, n in nodes.items()
                 if n["lastSeen"] and now - n["lastSeen"] <= max_age_days * DAY}
    for n in nodes.values():
        if n["role"] == "observer":  # an observer-only record: show it among the repeaters
            n["role"], n["observer"] = "other", True
        n["cluster"] = cluster_for(region, n["role"])
    out_links = []
    for (a, b), (hits, seen) in sorted(links.items()):
        if a in nodes and b in nodes:
            out_links.append({"from": a, "to": b, "routes": max(1, hits),
                              "lastSeen": seen or min(filter(None, (nodes[a]["lastSeen"], nodes[b]["lastSeen"])), default=now)})
    cs_stats = cs[2] if cs else {}
    bc_stats = bc[2] if bc else {}
    stats = {"activeObservers": max(cs_stats.get("activeObservers", 0), bc_stats.get("activeObservers", 0)),
             "totalPackets": max(cs_stats.get("totalPackets", 0), bc_stats.get("totalPackets", 0)),
             "windowHours": 24, "since": bc_stats.get("since", now - DAY), "until": bc_stats.get("until", now)}
    return {"schema": 2, "generatedAt": now,
            "nodes": sorted(({k: n[k] for k in ("id", "name", "role", "observer", "cluster", "lastSeen")}
                             for n in nodes.values()), key=lambda n: n["id"]),
            "links": out_links, "stats": stats,
            "coverage": {"directoryHasMore": False, "sampledRoutes": bc[3] if bc else 0,
                         "sources": [s for s, p in (("corescope", cs), ("beacon", bc)) if p is not None]}}


def write_atomic(snapshot, output):
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=output.parent, delete=False, suffix=".tmp") as f:
        temp = Path(f.name)
        try:
            json.dump(snapshot, f, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
            f.flush()
            os.fsync(f.fileno())
            f.close()
            temp.chmod(0o644)
            os.replace(temp, output)
        finally:
            temp.unlink(missing_ok=True)


def load_upstream(path):
    sys.path.insert(0, str(Path(path).resolve()))
    import snapshot  # noqa: E402  (upstream Krabs Lagoon)
    return snapshot


def run(args, log=print, state=None, now=None):
    """One rebuild. `state` carries the last good Beacon part between rebuilds, so
    Beacon (a public service) is asked only every --beacon-every seconds while
    CoreScope (on the same VPS) is asked on every rebuild."""
    upstream = load_upstream(args.upstream)
    state = {} if state is None else state
    now = int(time.time() * 1000) if now is None else now
    cs = bc = None
    try:
        cs = fetch_corescope(args.corescope, upstream.public_id, now, args.max_age_days)
    except Exception as exc:  # keep going with the other source
        log(f"CoreScope unavailable: {type(exc).__name__}: {exc}")
    beacon_due = now - state.get("beacon_at", 0) >= args.beacon_every * 1000
    if beacon_due:
        try:
            state["beacon"], state["beacon_at"] = fetch_beacon(args.beacon, args.region, upstream, now), now
        except Exception as exc:
            log(f"Beacon unavailable: {type(exc).__name__}: {exc}")
            state["beacon_at"] = now - (args.beacon_every - 60) * 1000  # retry in about a minute
    if state.get("beacon") and now - state.get("beacon_ok_at", state.get("beacon_at", 0)) <= 30 * 60_000:
        bc = state["beacon"]
    if beacon_due and state.get("beacon_at") == now:
        state["beacon_ok_at"] = now
    snap = merge(args.region, now, cs, bc, args.max_age_days)
    write_atomic(snap, args.output)
    summary = (len(snap["nodes"]), len(snap["links"]), tuple(snap["coverage"]["sources"]))
    if beacon_due or summary != state.get("summary"):
        log(f"Published {summary[0]} {args.region} nodes, {summary[1]} links from {'+'.join(summary[2])}.")
    state["summary"] = summary
    return snap


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--region", default=os.environ.get("LAGOON_REGION", "YYC"))
    p.add_argument("--corescope", default=os.environ.get("CORESCOPE_URL", "https://corescopeyyc.meshmonitoring.com/"))
    p.add_argument("--beacon", default=os.environ.get("BEACON_URL", "https://live.meshcore.ca/api/v1/"))
    p.add_argument("--upstream", default=os.environ.get("LAGOON_UPSTREAM", "/site"))
    p.add_argument("--max-age-days", type=int, default=int(os.environ.get("LAGOON_MAX_AGE_DAYS", "7")))
    p.add_argument("--every", type=int, default=int(os.environ.get("LAGOON_EVERY", "0")),
                   help="keep running and rebuild every N seconds (0 = rebuild once)")
    p.add_argument("--beacon-every", type=int, default=int(os.environ.get("LAGOON_BEACON_EVERY", "300")),
                   help="seconds between Beacon (live.meshcore.ca) requests")
    p.add_argument("--output", type=Path, default=Path(os.environ.get("LAGOON_OUTPUT", "/site/public/data/snapshot.json")))
    args = p.parse_args(argv)
    if not args.corescope.endswith("/"):
        args.corescope += "/"
    if not args.beacon.endswith("/"):
        args.beacon += "/"
    if not args.every:
        try:
            run(args)
        except ValueError as exc:
            print(exc)
            return 1
        return 0
    state = {}
    while True:
        started = time.time()
        try:
            run(args, state=state)
        except ValueError as exc:  # both sources down: the previous snapshot stays
            print(exc, flush=True)
        except Exception as exc:
            print(f"Rebuild failed: {type(exc).__name__}: {exc}", flush=True)
        sys.stdout.flush()
        time.sleep(max(5, args.every - (time.time() - started)))


if __name__ == "__main__":
    sys.exit(main())
