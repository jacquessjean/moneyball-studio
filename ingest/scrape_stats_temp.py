# /// script
# requires-python = ">=3.12"
# dependencies = ["httpx[http2,brotli]"]
# ///
"""Scrape this season's FotMob stats for every player in fotmob_players_ids.csv.

  uv run scrape.py               scrape everything not yet done, then export
  uv run scrape.py --sample 40   try 40 players spread across the list
  uv run scrape.py --team 8456   only one team, saved as fotmob_stats_team_8456.csv
  uv run scrape.py --export      only rebuild fotmob_stats.csv from what is scraped

Reads the public player pages (robots.txt allows them; /api/ is disallowed and is
not used). Progress is saved in data/players.jsonl, so a stopped run can be resumed.
"""
import argparse, asyncio, csv, json, re, sys, time
from pathlib import Path

import httpx

ROOT = Path(__file__).parent
NEXT_DATA = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)
MAX_BLOCKS = 5  # consecutive 403/429 answers before giving up


class Blocked(Exception):
    pass


def read_ids(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return {r["player_id"].strip(): r for r in csv.DictReader(f)}


def read_done(path):
    """Last record per player; a line cut off by an interrupted run is ignored."""
    done = {}
    if path.exists():
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                done[r["player_id"]] = r
    return done


def slim(items):
    keep = ("localizedTitleId", "title", "statValue", "statFormat", "per90", "percentileRank")
    return [{k: i[k] for k in keep if i.get(k) is not None} for i in items or []]


def trim(pid, d):
    """Keep only the parts of the page that hold season stats."""
    first = d.get("firstSeasonStats") or {}
    seasons = d.get("statSeasons") or []
    career = (d.get("careerHistory") or {}).get("careerItems") or {}
    return {
        "player_id": pid,
        "status": "ok",
        "scraped_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "name": d.get("name"),
        "birth_date": ((d.get("birthDate") or {}).get("utcTime") or "")[:10],
        "team": d.get("primaryTeam"),
        "position": ((d.get("positionDescription") or {}).get("primaryPosition") or {}).get("label"),
        "info": [{"title": i.get("title"), "value": i.get("value")} for i in d.get("playerInformation") or []
                 if i.get("title") == "Country"],
        "stat_season": seasons[0] if seasons else None,
        "top": slim((first.get("topStatCard") or {}).get("items")),
        "sections": [{"title": s.get("title"), "items": slim(s.get("items"))}
                     for s in (first.get("statsSection") or {}).get("items") or []],
        "career": {k: ((v or {}).get("seasonEntries") or [])[:8] for k, v in career.items()},
    }


class Scraper:
    def __init__(self, client, rate):
        self.client, self.gap = client, 1 / rate
        self.next_slot, self.pause_until, self.blocks = 0.0, 0.0, 0

    async def wait_turn(self):
        while True:
            now = time.monotonic()
            slot = max(self.next_slot, self.pause_until, now)
            if slot <= now:
                self.next_slot = now + self.gap
                return
            await asyncio.sleep(slot - now)

    async def get(self, pid):
        error = None
        for attempt in range(4):
            await self.wait_turn()
            try:
                r = await self.client.get(f"https://www.fotmob.com/players/{pid}")
            except httpx.TransportError as e:
                error = type(e).__name__
                await asyncio.sleep(2 ** attempt)
                continue
            if r.status_code in (403, 429):
                self.blocks += 1
                if self.blocks >= MAX_BLOCKS:
                    raise Blocked(f"FotMob answered {r.status_code} {self.blocks} times in a row")
                ra = r.headers.get("retry-after", "")
                self.pause_until = time.monotonic() + (int(ra) if ra.isdigit() else 60 * self.blocks)
                error = f"http {r.status_code}"
                continue
            self.blocks = 0
            if r.status_code == 404:
                return {"player_id": pid, "status": "not_found"}
            m = NEXT_DATA.search(r.text) if r.status_code == 200 else None
            if m:
                data = json.loads(m[1])["props"]["pageProps"].get("data")
                if data and str(data.get("id")) == pid:
                    return trim(pid, data)
                error = "page has no player data"
            else:
                error = f"http {r.status_code}"
            await asyncio.sleep(2 ** attempt)
        return {"player_id": pid, "status": "error", "error": error}


async def scrape(ids, out, rate, workers, before):
    queue, total, count, errors, start = iter(ids), len(ids), 0, 0, time.monotonic()
    async with httpx.AsyncClient(http2=True, follow_redirects=True, timeout=30,
                                 headers={"accept-language": "en"}) as client:
        s = Scraper(client, rate)
        with open(out, "a", encoding="utf-8") as f:
            async def worker():
                nonlocal count, errors
                for pid in queue:
                    try:
                        rec = await s.get(pid)
                    except (KeyError, TypeError, ValueError, AttributeError) as e:
                        rec = {"player_id": pid, "status": "error", "error": f"unexpected page: {e!r}"}
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    f.flush()
                    count += 1
                    errors += rec["status"] == "error"
                    if rec["status"] != "ok":
                        print(f"{pid}: {rec['status']} {rec.get('error', '')}", flush=True)
                    if count % 25 == 0 or count == total:
                        el = time.monotonic() - start
                        n, everyone = before + count, before + total
                        print(f"{time.strftime('%H:%M:%S')}  {n}/{everyone} ({n / everyone:.1%})  "
                              f"last: {rec.get('name') or pid}  {errors} errors  {count / el:.1f}/s  "
                              f"about {(total - count) * el / count / 60:.0f} min left", flush=True)
            async with asyncio.TaskGroup() as tg:
                for _ in range(workers):
                    tg.create_task(worker())


# Output columns, as in stats_reference.csv -> FotMob's stat id. FotMob's "per90"
# field holds the exact value; for percentages and top speed it is the value itself.
COLUMNS = {
    "npxg_per_90": "non_penalty_xg",
    "shots_per_90": "shots",
    "sot_per_90": "ShotsOnTarget",
    "headed_shots_per_90": "headed_shots",
    "top_speed": "physical_metrics_topspeed",
    "distance_covered_per_90": "physical_metrics_distance_covered",
    "running_distance_per_90": "physical_metrics_running",
    "sprint_distance_per_90": "physical_metrics_sprinting",
    "sprints_per_90": "physical_metrics_number_of_sprints",
    "xa_per_90": "expected_assists",
    "succ_pass_per_90": "successful_passes",
    "succ_pass_rate": "successful_passes_accuracy",
    "acc_long_balls_per_90": "long_balls_accurate",
    "succ_long_balls_rate": "long_ball_succeeeded_accuracy",
    "chances_created_per_90": "chances_created",
    "big_chances_created_per_90": "big_chance_created_team_title",
    "succ_crosses_per_90": "crosses_succeeeded",
    "succ_crosses_rate": "crosses_succeeeded_accuracy",
    "succ_dribbles_per_90": "dribbles_succeeded",
    "succ_dribbles_rate": "won_contest_subtitle",
    "duels_won_per_90": "duel_won",
    "duels_won_rate": "duel_won_percent",
    "aerials_won_per_90": "aerials_won",
    "aerials_won_rate": "aerials_won_percent",
    "touches_per_90": "touches",
    "touches_opp_box_per_90": "touches_opp_box",
    "dispossessed_per_90": "dispossessed",
    "fouls_won_per_90": "fouls_won",
    "defcon_per_90": "defensive_actions",
    "tackles_per_90": "matchstats.headers.tackles",
    "interceptions_per_90": "interceptions",
    "blocks_per_90": "blocked_shots",
    "fouls_committed_per_90": "fouls",
    "recoveries_per_90": "recoveries",
    "poss_won_final_3rd_per_90": "poss_won_att_3rd_team_title",
    "succ_dribbles_def_per_90": "dribbled_past",
    "clearances_per_90": "clearances",
}


def export(ids, done, seasons, name):
    rows = skipped = 0
    with open(ROOT / f"{name}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["player_id", "minutes_played", *COLUMNS])
        for pid in ids:
            r = done.get(pid)
            if not r:
                continue
            stats = {i.get("localizedTitleId"): i.get("per90")
                     for s in r.get("sections", []) for i in s["items"]}
            minutes = next((i.get("statValue") for i in r.get("top", [])
                            if i.get("localizedTitleId") == "minutes_played"), None)
            # like the reference: only outfield players with detailed stats this season
            if ((r.get("stat_season") or {}).get("seasonName") not in seasons
                    or "shots" not in stats or not minutes):
                skipped += 1
                continue
            w.writerow([pid, minutes, *(stats.get(k) for k in COLUMNS.values())])
            rows += 1
    print(f"{name}.csv: {rows} players, {skipped} left out (goalkeepers, or no detailed stats this season)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", default=ROOT / "fotmob_players_ids.csv", type=Path)
    ap.add_argument("--seasons", default="2026/2027,2026", help="season names that count as this season")
    ap.add_argument("--rate", type=float, default=4, help="players per second")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--sample", type=int, help="only this many players, kept in separate files")
    ap.add_argument("--team", help="only players with this team_id in the ID file, kept in separate files")
    ap.add_argument("--export", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    ids = read_ids(a.ids)
    tag = "_sample" if a.sample else ""
    if a.team:
        tag = f"_team_{a.team}" + tag
        ids = {k: v for k, v in ids.items() if v["team_id"] == a.team}
        if not ids:
            sys.exit(f"No players with team_id {a.team} in {a.ids}")
    if a.sample:
        keys = list(ids)
        ids = {k: ids[k] for k in keys[::max(1, len(keys) // a.sample)][:a.sample]}
    (ROOT / "data").mkdir(exist_ok=True)
    out = ROOT / "data" / f"players{tag}.jsonl"
    done = read_done(out)
    code = 0
    if not a.export:
        todo = [i for i in ids if done.get(i, {}).get("status") not in ("ok", "not_found")]
        print(f"{len(ids)} players, {len(todo)} to scrape", flush=True)
        try:
            asyncio.run(scrape(todo, out, a.rate, a.workers, len(ids) - len(todo)))
        except* Blocked as e:
            print(f"Stopped: {e.exceptions[0]}. Wait a while, then run again to resume.")
            code = 1
        except* KeyboardInterrupt:
            print("Stopped. Run again to resume.")
            code = 1
        done = read_done(out)
    export(ids, done, set(a.seasons.split(",")), f"fotmob_stats{tag}")
    sys.exit(code)


if __name__ == "__main__":
    main()
