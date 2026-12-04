"""Forward collector (free plan): save every finished match of one day from API-Football, all leagues, with its UTC time.
Usage: python collect_day.py YYYY-MM-DD out_dir     (default day = yesterday UTC)
One request per day collected. The key is read from the environment and never printed.
Stores: fixture id, UTC time, league id/name/country/season/round, team ids and names, full-time goals, status.
No odds, no predictions."""
import csv, json, os, sys, datetime, urllib.request, urllib.parse
KEY = os.environ.get("API_FOOTBALL_API_KEY", "")
day = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] else (datetime.datetime.utcnow().date() - datetime.timedelta(days=1)).isoformat()
out_dir = sys.argv[2] if len(sys.argv) > 2 else "football-lab/data/results_daily"; os.makedirs(out_dir, exist_ok=True)
log = {"day": day, "ran_at_utc": datetime.datetime.utcnow().isoformat(timespec="seconds"), "key_present": bool(KEY)}
rows = []
if KEY:
    try:
        req = urllib.request.Request("https://v3.football.api-sports.io/fixtures?" + urllib.parse.urlencode({"date": day}), headers={"x-apisports-key": KEY})
        with urllib.request.urlopen(req, timeout=60) as r:
            log["http"] = r.status; log["remaining_today"] = r.headers.get("x-ratelimit-requests-remaining"); d = json.loads(r.read())
        log["errors"] = d.get("errors"); log["returned"] = d.get("results")
        for f in d.get("response") or []:
            if (f.get("fixture", {}).get("status", {}) or {}).get("short") not in ("FT", "AET", "PEN"): continue
            lg, t, sc = f["league"], f["teams"], (f.get("score", {}) or {}).get("fulltime", {}) or {}
            if sc.get("home") is None or sc.get("away") is None: continue
            rows.append([f["fixture"]["id"], f["fixture"]["date"], lg.get("id"), lg.get("country"), lg.get("name"), lg.get("season"), lg.get("round"),
                         t["home"]["id"], t["home"]["name"], t["away"]["id"], t["away"]["name"], sc["home"], sc["away"], f["fixture"]["status"]["short"]])
    except Exception as e:
        log["exception"] = str(e)[:200]
log["finished_saved"] = len(rows)
# keep one row per fixture id; the day file is rewritten whole, so a re-run replaces it and never duplicates
rows = list({r[0]: r for r in rows}.values())
if rows:
    with open(os.path.join(out_dir, f"{day}.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(["fixture_id", "utc_time", "league_id", "country", "league", "season", "round", "home_id", "home", "away_id", "away", "home_goals_90", "away_goals_90", "status"]); w.writerows(sorted(rows, key=lambda r: (r[1], r[0])))
with open(os.path.join(out_dir, "collector_log.jsonl"), "a", encoding="utf-8") as fh: fh.write(json.dumps(log) + "\n")
print(json.dumps(log))
