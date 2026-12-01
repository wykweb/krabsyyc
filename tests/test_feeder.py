import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = Path(os.environ.get("LAGOON_UPSTREAM", ROOT.parent / "src" / "Krabs-Lagoon"))
sys.path.insert(0, str(ROOT))
import lagoon_feeder as f  # noqa: E402
import brand_yyc  # noqa: E402

up = f.load_upstream(UPSTREAM)
NOW = 1800000000000
A, B, C, D = "a" * 64, "b" * 64, "c" * 64, "d" * 64


def iso(ms):
    from datetime import datetime, timezone
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def cs_docs(extra_nodes=()):
    nodes = {"nodes": [
        {"public_key": A, "name": "WYK T114 Repeater", "role": "repeater", "last_seen": iso(NOW - 60_000), "lat": 51.0123, "lon": -114.1234},
        {"public_key": B, "name": "WYK-Room", "role": "room", "last_seen": iso(NOW - 120_000)},
        {"public_key": C, "name": "", "role": "companion", "last_seen": iso(NOW - 30 * f.DAY)},  # too old
        {"public_key": "meshcoreca0bridge", "name": "gap-fill", "role": "observer", "last_seen": iso(NOW)},
        *extra_nodes]}
    graph = {"edges": [
        {"source": A, "target": B, "weight": 40, "ambiguous": False},
        {"source": "prefix:dc", "target": "prefix:dc", "weight": 99, "ambiguous": True},
        {"source": A, "target": "meshcoreca0bridge", "weight": 9, "ambiguous": False}]}
    stats = {"packetsLast24h": 52956, "totalPackets": 9311}
    observers = {"observers": [{"id": A.upper(), "last_seen": iso(NOW - 1000)},
                               {"id": "Edmonton Trail Repeater", "last_seen": iso(NOW - 2 * f.DAY)}]}
    return nodes, graph, stats, observers


def beacon_docs():
    def node(i, key, name, kind, iatas):
        return {"id": i, "publicKey": key, "name": name, "nodeTypeName": kind, "isObserver": False,
                "lastSeen": NOW - 5000, "lat": 51.1, "lng": -114.1,
                "iatas": [{"iata": x, "lastHeard": NOW - 5000 - n} for n, x in enumerate(iatas)]}
    directory = {"items": [node("u-a", A, "WYK T114", "repeater", ["YYC"]),
                           node("u-d", D, "Cosmo Mobile Room", "room_server", ["YEG", "YYC"])], "hasMore": False}
    hop = lambda i, k: {"nodeId": i, "node": {"id": i, "publicKey": k}}
    routes = [{"id": 7, "lastSeen": NOW - 9000, "hops": [hop("u-a", A), hop("u-d", D)]}]
    stats = {"totalPackets": 6190, "activeObservers": 23, "windowHours": 24, "since": NOW - f.DAY, "until": NOW}
    return directory, routes, stats


class FeederTests(unittest.TestCase):
    def build(self, use_cs=True, use_bc=True):
        cs = f.corescope_part(*cs_docs(), up.public_id, NOW, 14) if use_cs else None
        bc = None
        if use_bc:
            d, r, s = beacon_docs()
            for item in d["items"]:
                item["iatas"] = [i for i in item["iatas"] if i["iata"] == "YYC"]
            bc = f.beacon_part(up.normalize(d, r, s, NOW), "YYC")
        return f.merge("YYC", NOW, cs, bc)

    def test_merge_dedupes_by_key_and_keeps_both_sources(self):
        snap = self.build()
        ids = {n["id"]: n for n in snap["nodes"]}
        self.assertEqual(set(ids), {up.public_id(A), up.public_id(B), up.public_id(D)})
        self.assertEqual(snap["coverage"]["sources"], ["corescope", "beacon"])
        self.assertEqual(ids[up.public_id(D)]["role"], "room")  # room_server from Beacon

    def test_role_islands(self):
        clusters = {n["cluster"] for n in self.build()["nodes"]}
        self.assertEqual(clusters, {"YYC Repeaters", "YYC Rooms"})

    def test_links_from_both_sources_and_no_ambiguous_or_named_observers(self):
        links = {(l["from"], l["to"]): l for l in self.build()["links"]}
        ab = tuple(sorted((up.public_id(A), up.public_id(B))))
        ad = tuple(sorted((up.public_id(A), up.public_id(D))))
        self.assertEqual(set(links), {ab, ad})
        self.assertEqual(links[ab]["routes"], 40)

    def test_stats_take_the_wider_source(self):
        s = self.build()["stats"]
        self.assertEqual((s["activeObservers"], s["totalPackets"], s["windowHours"]), (23, 52956, 24))

    def test_observer_flag_from_corescope(self):
        ids = {n["id"]: n for n in self.build()["nodes"]}
        self.assertTrue(ids[up.public_id(A)]["observer"])

    def test_privacy(self):
        text = json.dumps(self.build())
        for secret in [A, B, D, "51.0123", "114.1234", "51.1", "meshcoreca0bridge", "gap-fill",
                       "Edmonton Trail", "corescopeyyc", "publicKey", "public_key", "lat", "lng"]:
            self.assertNotIn(secret, text)

    def test_one_source_is_enough_and_none_keeps_old(self):
        self.assertEqual(self.build(use_bc=False)["coverage"]["sources"], ["corescope"])
        self.assertEqual(self.build(use_cs=False)["coverage"]["sources"], ["beacon"])
        with self.assertRaises(ValueError):
            f.merge("YYC", NOW)

    def test_page_accepts_snapshot_shape(self):
        snap = self.build()
        self.assertEqual(snap["schema"], 2)
        for n in snap["nodes"]:
            self.assertRegex(n["id"], r"^h_[a-f0-9]{16}$")
            self.assertIsInstance(n["name"], str)
        node_ids = {n["id"] for n in snap["nodes"]}
        for l in snap["links"]:
            self.assertIn(l["from"], node_ids)
            self.assertIn(l["to"], node_ids)
            self.assertGreaterEqual(l["routes"], 1)
            self.assertIsInstance(l["lastSeen"], int)

    def test_beacon_asked_every_five_minutes_corescope_every_run(self):
        from types import SimpleNamespace
        calls = {"cs": 0, "bc": 0}
        cs_part = f.corescope_part(*cs_docs(), up.public_id, NOW, 7)
        d, r, st = beacon_docs()
        for item in d["items"]:
            item["iatas"] = [i for i in item["iatas"] if i["iata"] == "YYC"]
        bc_part = f.beacon_part(up.normalize(d, r, st, NOW), "YYC")
        orig = (f.fetch_corescope, f.fetch_beacon)
        f.fetch_corescope = lambda *a: (calls.__setitem__("cs", calls["cs"] + 1), cs_part)[1]
        f.fetch_beacon = lambda *a: (calls.__setitem__("bc", calls["bc"] + 1), bc_part)[1]
        try:
            with tempfile.TemporaryDirectory() as tmp:
                args = SimpleNamespace(upstream=UPSTREAM, corescope="x/", beacon="y/", region="YYC", max_age_days=7,
                                       beacon_every=300, output=Path(tmp) / "s.json")
                state = {}
                for minute in range(11):
                    snap = f.run(args, log=lambda *_: None, state=state, now=NOW + minute * 60_000)
                    self.assertEqual(snap["coverage"]["sources"], ["corescope", "beacon"])
        finally:
            f.fetch_corescope, f.fetch_beacon = orig
        self.assertEqual(calls, {"cs": 11, "bc": 3})  # minutes 0, 5 and 10

    def test_write_is_atomic_and_readable(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "data" / "snapshot.json"
            f.write_atomic(self.build(), out)
            self.assertEqual(json.loads(out.read_text())["schema"], 2)

    def test_seven_day_cutoff_applies_to_both_sources(self):
        d, r, st = beacon_docs()
        d["items"][1]["lastSeen"] = NOW - 8 * f.DAY
        d["items"][1]["iatas"][1]["lastHeard"] = NOW - 8 * f.DAY
        for item in d["items"]:
            item["iatas"] = [i for i in item["iatas"] if i["iata"] == "YYC"]
        bc = f.beacon_part(up.normalize(d, r, st, NOW), "YYC")
        cs = f.corescope_part(*cs_docs(), up.public_id, NOW, 7)
        ids = {n["id"] for n in f.merge("YYC", NOW, cs, bc, 7)["nodes"]}
        self.assertNotIn(up.public_id(D), ids)
        self.assertIn(up.public_id(A), ids)

    def test_seven_day_window_patches_apply(self):
        for rel, reps in brand_yyc.FILE_REPLACEMENTS.items():
            _, missed = brand_yyc.patch((UPSTREAM / "public" / rel).read_text(encoding="utf-8"), reps)
            self.assertEqual(missed, [], rel)

    def test_branding_applies_to_current_upstream(self):
        text, missed = brand_yyc.patch((UPSTREAM / "public" / "index.html").read_text(encoding="utf-8"))
        self.assertEqual(missed, [])
        self.assertIn("YYC Krabs Lagoon", text)
        self.assertIn("github.com/n30nex/Krabs-Lagoon", text)  # credit stays in About
        self.assertIn('<a href="https://albertamesh.ca/">Home</a>', text)
        self.assertIn('<a href="https://github.com/wykweb/krabsyyc">GitHub</a>', text)
        self.assertIn('class="brand" href="https://canadaverse.org/"', text)
        self.assertIn('<option value="10080">Last 7 days</option>', text)
        self.assertIn('src="assets/meshmonitoring-badge-96.png"', text)
        self.assertIn('<a class="yyc-badge-link" href="https://meshmonitoring.com/"', text)
        self.assertNotIn('class="yyc-map-badge"', text)  # badge only in the header
        self.assertIn('class="yyc-neon-key"', text)
        self.assertIn('href="https://krabsyyc.meshmonitoring.com/">YYC Krabs Lagoon</a>', text)
        self.assertIn('href="https://bearspaw.meshmonitoring.com/">Bearspaw Den Mesh</a>', text)
        self.assertTrue((ROOT / "overlay" / "assets" / "meshmonitoring-badge-96.png").is_file())  # brand credit kept


if __name__ == "__main__":
    unittest.main()
