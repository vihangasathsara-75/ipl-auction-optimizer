# Fill the missing primary_role of retained players from the ESPNcricinfo IPL 2027 squad pages.
# The official iplt20.com team squad pages load the player list with JavaScript, so the
# downloaded HTML has an empty squad ("players":[]). ESPNcricinfo was the allowed fallback.
# Pages: https://www.cricinfo.com/series/ipl-2027-1559293/squads (one squad page per team,
# announced 17 Nov 2026). The roles were copied into data/processed/espn_2027_squad_roles.csv
# (team_code, slug = name in the player page link, role).
# The squad pages do not show a player's country. The 13 overseas retained players with a
# blank country were filled from the "National side" line on their Wikipedia pages
# (checked 12 Dec 2026). ESPNcricinfo player pages could not be used (they returned 403).
# For 11 of them the country is the same as the team they played T20Is for since 2020.
import re

import pandas as pd

SRC = "data/processed/espn_2027_squad_roles.csv"
PLAYERS = "data/processed/players_2027.csv"
SOURCE = "ESPNcricinfo IPL 2027 squad page"

TEAMS = {"CSK": "Chennai Super Kings", "DC": "Delhi Capitals", "GT": "Gujarat Titans",
         "KKR": "Kolkata Knight Riders", "LSG": "Lucknow Super Giants", "MI": "Mumbai Indians",
         "PBKS": "Punjab Kings", "RR": "Rajasthan Royals", "RCB": "Royal Challengers Bengaluru",
         "SRH": "Sunrisers Hyderabad"}

# ESPNcricinfo uses more detailed roles, map them to the 4 roles used in the auction list
ROLE_MAP = {
    "Batter": "Batter", "Opening Batter": "Batter", "Top order Batter": "Batter",
    "Middle order Batter": "Batter",
    "Wicketkeeper Batter": "Wicketkeeper", "Wicketkeeper": "Wicketkeeper",
    "Allrounder": "All-Rounder", "Batting Allrounder": "All-Rounder", "Bowling Allrounder": "All-Rounder",
    "Bowler": "Bowler",
}

# names written differently on ESPNcricinfo (checked by hand)
SLUG_FIX = {
    "Varun Chakaravarthy": "varun-chakravarthy",
    "Smaran Ravichandran": "ravichandran-smaran",
}


def clean(s):
    return re.sub(r"\s+", " ", str(s).lower().replace(".", "").replace("-", " ")).strip()


roles = pd.read_csv(SRC)
roles["team"] = roles["team_code"].map(TEAMS)
players = pd.read_csv(PLAYERS)

if "role_source" not in players.columns:
    players["role_source"] = ""
# where the roles we already had came from
players.loc[players["primary_role"].notna() & (players["role_source"] == ""), "role_source"] = players["source"]

filled, missing = [], []
for i, p in players.iterrows():
    if pd.notna(p["primary_role"]) or p["status"] != "retained":
        continue
    team_roles = roles[roles["team"] == p["team"]]
    if p["name"] in SLUG_FIX:
        hit = team_roles[team_roles["slug"] == SLUG_FIX[p["name"]]]
    else:
        hit = team_roles[team_roles["slug"].map(lambda s: clean(s.replace("-", " "))) == clean(p["name"])]
    if len(hit) == 1 and hit["role"].iloc[0] in ROLE_MAP:
        players.loc[i, "primary_role"] = ROLE_MAP[hit["role"].iloc[0]]
        players.loc[i, "role_source"] = SOURCE
        filled.append((p["name"], hit["role"].iloc[0]))
    else:
        missing.append(p["name"])

countries = {
    "Dewald Brevis": "South Africa", "Tristan Stubbs": "South Africa",
    "Rashid Khan": "Afghanistan", "Sunil Narine": "West Indies",
    "Mitchell Marsh": "Australia", "Nicholas Pooran": "West Indies",
    "Corbin Bosch": "South Africa", "Mitchell Santner": "New Zealand",
    "Dasun Shanaka": "Sri Lanka", "Lhuan-dre Pretorius": "South Africa",
    "Nandre Burger": "South Africa", "Heinrich Klaasen": "South Africa",
    "Pat Cummins": "Australia",
}
n_country = 0
for i, p in players.iterrows():
    if p["name"] in countries and pd.isna(p["country"]):
        players.loc[i, "country"] = countries[p["name"]]
        players.loc[i, "source"] = str(p["source"]) + "; country: Wikipedia"
        n_country += 1
print("countries filled:", n_country)

players.to_csv(PLAYERS, index=False)
print("roles filled:", len(filled))
for name, role in filled:
    print(f"  {name:24s} {role}")
print("still missing:", missing)
print("blank country, overseas retained:", ((players["status"] == "retained") & players["overseas"] & players["country"].isna()).sum())
