"""One-off probe: what does the API-Football plan on this key return for the leagues the jackpot cards use?
Writes a SUMMARY only (counts, date ranges, error messages, field names). No match or player rows are stored.
The key is read from the environment and never printed."""
import json, os, sys, time, urllib.request, urllib.parse, datetime
KEY = os.environ.get("API_FOOTBALL_API_KEY", ""); BASE = "https://v3.football.api-sports.io"
out = {"ran_at_utc": datetime.datetime.utcnow().isoformat(timespec="seconds"), "key_present": bool(KEY), "calls": []}
def call(path, **params):
    url = BASE + path + ("?" + urllib.parse.urlencode(params) if params else ""); rec = {"path": path, "params": params}
    try:
        req = urllib.request.Request(url, headers={"x-apisports-key": KEY})
        with urllib.request.urlopen(req, timeout=40) as r:
            rec["http"] = r.status; rec["remaining_today"] = r.headers.get("x-ratelimit-requests-remaining"); d = json.loads(r.read())
        rec["errors"] = d.get("errors"); rec["results"] = d.get("results"); rec["paging"] = d.get("paging"); out["calls"].append(rec); time.sleep(7); return d.get("response") or []
    except Exception as e:
        rec["exception"] = str(e)[:200]; out["calls"].append(rec); time.sleep(7); return []
if not KEY: json.dump(out, open(sys.argv[1], "w"), indent=1); sys.exit(0)
st = call("/status"); 
if isinstance(st, dict): out["plan"] = {"plan": (st.get("subscription") or {}).get("plan"), "active": (st.get("subscription") or {}).get("active"), "requests": st.get("requests")}
WANT = {"Switzerland": ["Super League"], "Poland": ["Ekstraklasa"], "Portugal": ["Liga Portugal 2", "Segunda Liga"], "Norway": ["1. Division", "OBOS-ligaen"]}
out["leagues"] = []
for country, names in WANT.items():
    resp = call("/leagues", country=country)
    for item in resp:
        lg = item.get("league", {})
        if lg.get("name") in names:
            seasons = item.get("seasons", []); cur = [s for s in seasons if s.get("current")]; s = (cur or seasons[-1:] or [{}])[0]
            out["leagues"].append({"country": country, "id": lg.get("id"), "name": lg.get("name"), "current_season": s.get("year"), "season_start": s.get("start"), "season_end": s.get("end"),
                                   "coverage": s.get("coverage"), "seasons_listed": [x.get("year") for x in seasons][-4:]})
sample_fixture = None
for lg in out["leagues"]:
    fx = call("/fixtures", league=lg["id"], season=lg["current_season"], status="FT")
    dates = sorted(f["fixture"]["date"][:10] for f in fx if f.get("fixture", {}).get("date"))
    lg["finished_fixtures"] = len(fx); lg["first_date"] = dates[0] if dates else None; lg["last_date"] = dates[-1] if dates else None
    if fx and sample_fixture is None: sample_fixture = (fx[-1]["fixture"]["id"], lg["id"], lg["current_season"])
if sample_fixture:
    fid, lid, season = sample_fixture
    pl = call("/fixtures/players", fixture=fid)
    out["player_rows_sample"] = {"teams": len(pl), "players_first_team": len(pl[0]["players"]) if pl else 0,
                                 "stat_groups": sorted((pl[0]["players"][0]["statistics"][0]).keys()) if pl and pl[0].get("players") else []}
    stt = call("/fixtures/statistics", fixture=fid); out["match_statistics_sample"] = [s.get("type") for s in (stt[0].get("statistics") if stt else [])]
    inj = call("/injuries", league=lid, season=season); out["injuries_sample"] = {"rows": len(inj), "fields": sorted(inj[0].keys()) if inj else []}
json.dump(out, open(sys.argv[1], "w"), indent=1)
print("calls:", len(out["calls"]), "leagues found:", len(out.get("leagues", [])))
