# Clean the Cricsheet men's T20 international data (2020 onwards).
# Same steps and column names as notebooks/01_data_cleaning.ipynb (the IPL version),
# so the T20I tables can be used the same way as the IPL ones.
import glob
import json
import os

import pandas as pd

# Cricsheet men's T20I JSON, downloaded from https://cricsheet.org/downloads/ (t20s_male_json.zip) and unzipped
RAW_DIR = "data/raw/t20s_male"   # Cricsheet t20s_male_json.zip, unzipped
OUT_DIR = "data/processed"

files = sorted(glob.glob(os.path.join(RAW_DIR, "*.json")))
print("match files:", len(files))

matches = []
rows = []
no_balls = []       # matches that have no deliveries at all (abandoned etc.)
bad_overs = []      # matches where the file info does not say 20 overs
for path in files:
    with open(path) as f:
        d = json.load(f)
    info = d["info"]
    year = int(info["dates"][0][:4])
    if year < 2020:
        continue
    match_id = os.path.basename(path).replace(".json", "")
    outcome = info.get("outcome", {})

    matches.append({
        "match_id": match_id,
        "date": info["dates"][0],
        "year": year,
        "team1": info["teams"][0],
        "team2": info["teams"][1],
        "event": info.get("event", {}).get("name"),
        "venue": info.get("venue"),
        "city": info.get("city"),
        "match_overs": info.get("overs"),     # from the file info, see the check below
        "toss_winner": info["toss"]["winner"],
        "toss_decision": info["toss"]["decision"],
        "winner": outcome.get("winner"),
        "result": outcome.get("result"),
        "method": outcome.get("method"),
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
                    "match_id": match_id,
                    "date": info["dates"][0],
                    "year": year,
                    "innings": inn_no,
                    "super_over": super_over,
                    "over": over["over"] + 1,
                    "ball_in_over": ball_no,
                    "batting_team": batting_team,
                    "bowling_team": bowling_team,
                    "batter": b["batter"],
                    "bowler": b["bowler"],
                    "non_striker": b["non_striker"],
                    "batter_runs": b["runs"]["batter"],
                    "extras": b["runs"]["extras"],
                    "total_runs": b["runs"]["total"],
                    "wides": extras.get("wides", 0),
                    "noballs": extras.get("noballs", 0),
                    "byes": extras.get("byes", 0),
                    "legbyes": extras.get("legbyes", 0),
                    "wicket": len(wickets) > 0,
                    "player_out": wickets[0]["player_out"] if wickets else None,
                    "dismissal_kind": wickets[0]["kind"] if wickets else None,
                    "batter_id": registry[b["batter"]],
                    "bowler_id": registry[b["bowler"]],
                    "non_striker_id": registry[b["non_striker"]],
                    "player_out_id": registry[wickets[0]["player_out"]] if wickets else None,
                })
    if len(rows) == n_before:
        no_balls.append(match_id)

matches = pd.DataFrame(matches)
deliveries = pd.DataFrame(rows)
deliveries["date"] = pd.to_datetime(deliveries["date"])
print("matches 2020 onwards:", len(matches), " years:", matches["year"].min(), "-", matches["year"].max())
print("matches with no balls (no result / abandoned):", len(no_balls))
print("matches where info says overs != 20:", len(bad_overs))

# checks
print("duplicate match ids:", matches["match_id"].duplicated().sum())
print("duplicated match + innings + over + ball:",
      deliveries.duplicated(["match_id", "innings", "over", "ball_in_over"]).sum())
print("overs range:", deliveries["over"].min(), "-", deliveries["over"].max())
print("super over balls:", deliveries["super_over"].sum())
print("missing values:", deliveries.drop(columns=["player_out", "dismissal_kind", "player_out_id"]).isna().sum().sum())

# same Cricsheet id written with different names?
pairs = pd.concat([deliveries[["batter_id", "batter"]].set_axis(["player_id", "player"], axis=1),
                   deliveries[["bowler_id", "bowler"]].set_axis(["player_id", "player"], axis=1)])
pairs = pairs.drop_duplicates()
many = pairs.groupby("player_id")["player"].nunique()
print("ids with more than one spelling:", (many > 1).sum())
print("names with more than one id:", (pairs.groupby("player")["player_id"].nunique() > 1).sum(),
      "(same name, different people - so I group by id, not by name)")
print(pairs[pairs["player_id"].isin(many[many > 1].index)].sort_values("player_id").to_string(index=False))
# 10 matches say overs = 50 in the file info, but the balls stop at over 20, so it is a typo in the data
print("max over in those matches:", deliveries[deliveries["match_id"].isin(bad_overs)]["over"].max())
matches.loc[matches["match_id"].isin(bad_overs), "match_overs"] = 20

# rain-shortened matches: first innings under 20 overs and not all out
inn1 = deliveries[(deliveries["innings"] == 1) & (~deliveries["super_over"])].groupby("match_id").agg(
    last_over=("over", "max"), wickets=("wicket", "sum"))
short = inn1[(inn1["last_over"] < 20) & (inn1["wickets"] < 10)]
print("first innings cut short (under 20 overs, not all out):", len(short), "matches - kept in the data")

# one name per id for the summary tables (the most used spelling)
usual_name = (pd.concat([deliveries[["batter_id", "batter"]].set_axis(["player_id", "player"], axis=1),
                         deliveries[["bowler_id", "bowler"]].set_axis(["player_id", "player"], axis=1)])
              .groupby("player_id")["player"].agg(lambda s: s.value_counts().index[0]))

# batting and bowling totals, same counting rules as the IPL notebook
normal = deliveries[~deliveries["super_over"]].copy()
normal["legal_ball"] = (normal["wides"] == 0) & (normal["noballs"] == 0)
normal["ball_faced"] = normal["wides"] == 0
normal["bowler_runs"] = normal["batter_runs"] + normal["wides"] + normal["noballs"]
bowler_wicket_kinds = ["bowled", "caught", "lbw", "caught and bowled", "stumped", "hit wicket"]
normal["bowler_wicket"] = normal["dismissal_kind"].isin(bowler_wicket_kinds)
print("balls used (no super overs):", len(normal), "of", len(deliveries))

batting = normal.groupby("batter_id").agg(
    runs=("batter_runs", "sum"),
    balls_faced=("ball_faced", "sum"),
    fours=("batter_runs", lambda x: (x == 4).sum()),
    sixes=("batter_runs", lambda x: (x == 6).sum()),
).reset_index().rename(columns={"batter_id": "player_id"})

# innings = was at the crease (striker or non-striker) or got out
batted = pd.concat([
    normal[["match_id", "innings", "batter_id"]].rename(columns={"batter_id": "player_id"}),
    normal[["match_id", "innings", "non_striker_id"]].rename(columns={"non_striker_id": "player_id"}),
    normal.loc[normal["player_out_id"].notna(), ["match_id", "innings", "player_out_id"]].rename(columns={"player_out_id": "player_id"}),
]).drop_duplicates()
innings_count = batted.groupby("player_id").size().rename("innings")

outs = normal[normal["player_out_id"].notna() & (normal["dismissal_kind"] != "retired hurt")]
dismissals = outs.groupby("player_out_id").size().rename("dismissals")

batting = batting.merge(innings_count, left_on="player_id", right_index=True, how="left")
batting = batting.merge(dismissals, left_on="player_id", right_index=True, how="left")
batting["dismissals"] = batting["dismissals"].fillna(0).astype(int)
batting["innings"] = batting["innings"].fillna(0).astype(int)
batting["player"] = batting["player_id"].map(usual_name)
batting["strike_rate"] = (100 * batting["runs"] / batting["balls_faced"]).round(2)
batting["average"] = (batting["runs"] / batting["dismissals"]).round(2)  # NaN if never out
batting = batting[["player_id", "player", "runs", "balls_faced", "fours", "sixes", "innings",
                   "dismissals", "strike_rate", "average"]]
batting = batting.sort_values("runs", ascending=False).reset_index(drop=True)

bowling = normal.groupby("bowler_id").agg(
    balls_bowled=("legal_ball", "sum"),
    runs_conceded=("bowler_runs", "sum"),
    wickets=("bowler_wicket", "sum"),
).reset_index().rename(columns={"bowler_id": "player_id"})
bowling_innings = normal[["bowler_id", "match_id", "innings"]].drop_duplicates().groupby("bowler_id").size().rename("innings")
bowling = bowling.merge(bowling_innings, left_on="player_id", right_index=True, how="left")
bowling["player"] = bowling["player_id"].map(usual_name)
bowling["overs"] = [f"{b // 6}.{b % 6}" for b in bowling["balls_bowled"]]
bowling["economy"] = (6 * bowling["runs_conceded"] / bowling["balls_bowled"]).round(2)
bowling["bowling_average"] = (bowling["runs_conceded"] / bowling["wickets"]).round(2)
bowling = bowling[["player_id", "player", "balls_bowled", "runs_conceded", "wickets", "innings",
                   "overs", "economy", "bowling_average"]]
bowling = bowling.sort_values("wickets", ascending=False).reset_index(drop=True)

# sanity check: total runs = batter runs + extras
print("total runs:", normal["total_runs"].sum(), "= batter", normal["batter_runs"].sum(), "+ extras", normal["extras"].sum())
print("players: batters", len(batting), " bowlers", len(bowling), " either",
      len(set(batting["player_id"]) | set(bowling["player_id"])))

# save
os.makedirs(OUT_DIR, exist_ok=True)
matches.to_csv(os.path.join(OUT_DIR, "t20i_matches_2020_2026.csv"), index=False)
deliveries.to_csv(os.path.join(OUT_DIR, "t20i_deliveries_2020_2026.csv"), index=False)
batting.to_csv(os.path.join(OUT_DIR, "player_batting_t20i_2020_2026.csv"), index=False)
bowling.to_csv(os.path.join(OUT_DIR, "player_bowling_t20i_2020_2026.csv"), index=False)
print("saved to", OUT_DIR)
