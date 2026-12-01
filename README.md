# YYC Krabs Lagoon

**Live:** https://krabsyyc.meshmonitoring.com

A Calgary (YYC) only deployment of **[Krabs Lagoon](https://github.com/n30nex/Krabs-Lagoon)** by
**n30nex** / [Canadaverse](https://canadaverse.org/) — a radio-free, cluster-first view of recently heard
MeshCore nodes. The Canada-wide original runs at [canadaverse.org/krab/lagoon](https://canadaverse.org/krab/lagoon/).

This repo holds only the YYC deployment: a data feeder, a small relabelling script and the Docker Compose file.
The Lagoon page, its scripts and artwork come unchanged from the upstream repo (pinned commit) at start-up and
are not copied here.

## What is different from upstream

| | Upstream Krabs Lagoon | YYC Krabs Lagoon |
| --- | --- | --- |
| Area | All of Canada | YYC only |
| Data | MeshCore Canada Beacon API | YYC [CoreScope](https://corescopeyyc.meshmonitoring.com) **plus** Beacon filtered to `iata=YYC`, merged by node key |
| Islands | One per IATA region | One per role: YYC Repeaters, YYC Rooms, YYC Companions |
| Time window | Up to 72 h, default 1 h | Up to 7 days, default 7 days (companions advert rarely) |
| Links | Consecutive hops in Beacon routes | Beacon route hops + CoreScope neighbour graph (unambiguous edges only) |

Every node heard by either source appears once. If one source is down the other keeps the page alive; if both
are down the previous snapshot stays and the page marks it stale, exactly as upstream does.

## Privacy

The snapshot keeps upstream's rules: node ids are salted SHA-256 hashes, and no public keys, coordinates,
observer names or source addresses are written. Both sources are public, read-only APIs, so this repo and
its Compose file contain no logins, keys or broker addresses.

## Files

- `lagoon_feeder.py` — builds `public/data/snapshot.json` (schema 2). Reuses upstream `snapshot.py`
  (Beacon normaliser and id hashing) from the upstream checkout, so ids match the original.
- `brand_yyc.py` — relabels titles, links and help text for YYC; keeps the Canadaverse and GitHub credits.
- `docker-compose.yml` — `fetch` (clones upstream at a pinned commit + this repo), `feeder` (every 5 min),
  `web` (nginx serving `public/` only, `no-store` on the snapshot) behind Traefik.
- `tests/` — `python -m unittest -v tests/test_feeder.py` with `LAGOON_UPSTREAM` pointing at an upstream
  checkout. No network needed.

## Run elsewhere

```sh
docker compose up -d   # needs an external traefik-proxy network, or drop the labels and publish port 80
```

Settings (environment): `LAGOON_REGION` (default `YYC`), `CORESCOPE_URL`, `BEACON_URL`,
`LAGOON_MAX_AGE_DAYS` (default 7), `LAGOON_EVERY` (rebuild interval; the Compose file uses 60 s), `LAGOON_BEACON_EVERY` (default 300 s), `UPSTREAM_REF` (pinned upstream commit), `YYC_REF`.

## Credits

Krabs Lagoon, its page, scripts and artwork: **n30nex** — https://github.com/n30nex/Krabs-Lagoon ·
https://canadaverse.org/. Network data: MeshCore Canada's Beacon (live.meshcore.ca) and the YYC MeshCore
community's observers via CoreScope. The licence in this repo covers only the files in this repo.
