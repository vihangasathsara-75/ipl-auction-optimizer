# Clean the extra Cricsheet men's T20 leagues (2020 onwards).
# Same steps and column names as src/clean_t20i.py, so the league balls can be used the same way.
# The raw files come from src/download_data.py (data/raw/leagues/).
#
# Weights (Vihanga's decision, 14 Dec 2026): how much one ball of each league counts in the ratings.
#   1.0 = strong leagues with many international players (same as IPL and the T20I balls vs the top 8)
#   0.5 = weaker or less international cricket (SMAT is Indian domestic cricket, the rest are
#         smaller or weaker leagues, and the T20 Blast is English county cricket)
# The Hundred is left out: it is a 100-ball game, an "over" there is 5 balls, so overs 1-6 and 16-20
# do not mean the same as in T20 (the check is in notebook 01).
import glob
import json
import os

import pandas as pd

RAW_DIR = os.path.join("data", "raw", "leagues")
OUT_DIR = "data/processed"

LEAGUES = {
    # code: (name, weight)
    "bbl": ("Big Bash League", 1.0),
    "sat": ("SA20", 1.0),
    "sma": ("Syed Mushtaq Ali Trophy", 0.5),
    "ntb": ("T20 Blast", 0.5),
    "psl": ("Pakistan Super League", 0.5),
    "cpl": ("Caribbean Premier League", 0.5),
    "ilt": ("International League T20", 0.5),
    "mlc": ("Major League Cricket", 0.5),
    "lpl": ("Lanka Premier League", 0.5),
    "bpl": ("Bangladesh Premier League", 0.5),
}

matches = []
rows = []
no_balls = []     # matches with no deliveries (abandoned etc.)
bad_overs = []    # matches where the file info does not say 20 overs
for code, (league, weight) in LEAGUES.items():
    files = sorted(glob.glob(os.path.join(RAW_DIR, code + "_male_json", "*.json")))
    n_matches = 0
    for path in files:
        with open(path) as f:
            d = json.load(f)
        info = d["info"]
        year = int(info["dates"][0][:4])
        if year < 2020 or year > 2026:
            continue
        n_matches += 1
        # league code in front of the id, because the ids are only unique inside one league file
        match_id = code + "_" + os.path.basename(path).replace(".json", "")
        outcome = info.get("outcome", {})
        matches.append({
            "match_id": match_id, "league": league, "weight": weight,
            "date": info["dates"][0], "year": year,
            "team1": info["teams"][0], "team2": info["teams"][1],
            "event": info.get("event", {}).get("name"),
            "venue": info.get("venue"), "city": info.get("city"),
            "match_overs": info.get("overs"),
            "winner": outcome.get("winner"), "result": outcome.get("result"), "method": outcome.get("method"),
        })
        if info.get("overs") != 20:
            bad_overs.append(match_id)

        registry = info["registry"]["people"]
        n_before = len(rows)
        for inn_no, inn in enumerate(d.get("innings", []), start=1):
            batting_team = inn["team"]
            bowling_team = [t for t in info["teams"] if t != batting_team][0]
            super_over = bool(inn.get("super_over", False))
            for over in inn["overs"]:
                for ball_no, b in enumerate(over["deliveries"], start=1):
                    extras = b.get("extras", {})
                    wickets = b.get("wickets", [])
                    rows.append({
                        "match_id": match_id, "league": league, "weight": weight,
                        "date": info["dates"][0], "year": year,
                        "innings": inn_no, "super_over": super_over,
                        "over": over["over"] + 1, "ball_in_over": ball_no,
                        "batting_team": batting_team, "bowling_team": bowling_team,
                        "batter": b["batter"], "bowler": b["bowler"], "non_striker": b["non_striker"],
                        "batter_runs": b["runs"]["batter"], "extras": b["runs"]["extras"], "total_runs": b["runs"]["total"],
                        "wides": extras.get("wides", 0), "noballs": extras.get("noballs", 0),
                        "byes": extras.get("byes", 0), "legbyes": extras.get("legbyes", 0),
                        "wicket": len(wickets) > 0,
                        "player_out": wickets[0]["player_out"] if wickets else None,
                        "dismissal_kind": wickets[0]["kind"] if wickets else None,
                        "batter_id": registry[b["batter"]], "bowler_id": registry[b["bowler"]],
                        "non_striker_id": registry[b["non_striker"]],
                        "player_out_id": registry[wickets[0]["player_out"]] if wickets else None,
                    })
        if len(rows) == n_before:
            no_balls.append(match_id)
    print(league, "- files:", len(files), " matches 2020-2026:", n_matches)

matches = pd.DataFrame(matches)
deliveries = pd.DataFrame(rows)
deliveries["date"] = pd.to_datetime(deliveries["date"])
print("matches:", len(matches), " balls:", len(deliveries))
print("matches with no balls:", len(no_balls), " matches where info says overs != 20:", len(bad_overs))

# checks
print("duplicate match ids:", matches["match_id"].duplicated().sum())
print("duplicated match + innings + over + ball:",
      deliveries.duplicated(["match_id", "innings", "over", "ball_in_over", "super_over"]).sum())
print("overs range:", deliveries["over"].min(), "-", deliveries["over"].max())
print("super over balls (kept in the file, left out in the ratings):", deliveries["super_over"].sum())
print("missing values:", deliveries.drop(columns=["player_out", "dismissal_kind", "player_out_id"]).isna().sum().sum())
print("names with more than one id inside one league:",
      (pd.concat([deliveries[["league", "batter", "batter_id"]].set_axis(["league", "n", "i"], axis=1),
                  deliveries[["league", "bowler", "bowler_id"]].set_axis(["league", "n", "i"], axis=1)])
       .drop_duplicates().groupby(["league", "n"])["i"].nunique() > 1).sum())

os.makedirs(OUT_DIR, exist_ok=True)
matches.to_csv(os.path.join(OUT_DIR, "league_matches_2020_2026.csv"), index=False)
deliveries.to_csv(os.path.join(OUT_DIR, "league_deliveries_2020_2026.csv"), index=False)
print("saved to", OUT_DIR)
