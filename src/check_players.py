# Sanity checks on players_2027.csv and lists of what is still missing.
import pandas as pd

players = pd.read_csv("data/processed/players_2027.csv")
print("rows:", len(players), " duplicate names:", players["name"].duplicated().sum())
print("duplicate cricsheet ids:", players["cricsheet_id"].dropna().duplicated().sum())
print("linked to Cricsheet:", players["cricsheet_id"].notna().sum())
print(players["match_method"].value_counts().to_string())

# every linked id should exist in the IPL or T20I tables
known = set()
for f in ["player_batting_2020_2026", "player_bowling_2020_2026",
          "player_batting_t20i_2020_2026", "player_bowling_t20i_2020_2026"]:
    known |= set(pd.read_csv(f"data/processed/{f}.csv")["player_id"])
print("linked ids not found in any stats table:", (~players["cricsheet_id"].dropna().isin(known)).sum())

# players without a link
unmatched = players[players["cricsheet_id"].isna()][["name", "country", "overseas", "primary_role", "status", "team", "match_method"]]
unmatched.to_csv("data/processed/unmatched_players.csv", index=False)
print("saved unmatched_players.csv:", len(unmatched))
print(unmatched[unmatched["country"] != "India"][["name", "country", "primary_role"]].to_string(index=False))

# list players that still have no role, if any
no_role = players[players["primary_role"].isna()]
if len(no_role) > 0:
    no_role[["name", "team", "cricsheet_id"]].to_csv("data/processed/retained_missing_role.csv", index=False)

# tag sanity
print("combined tags:", players[["death_bowler", "powerplay_bowler", "finisher"]].sum().to_dict())
print("IPL-only tags:", players[["ipl_death_bowler", "ipl_powerplay_bowler", "ipl_finisher"]].sum().to_dict())
print("players with no primary_role:", players["primary_role"].isna().sum())
print(players["role_source"].value_counts().to_dict())
print("tags on players without a link:", players[players["cricsheet_id"].isna()][["death_bowler", "powerplay_bowler", "finisher"]].sum().sum())
