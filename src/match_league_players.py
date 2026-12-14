# Match auction-list players that have no Cricsheet id yet to ids in the extra league data.
# Same idea as src/match_names.py (exact spelling first, then initial + surname, only ONE hit counts),
# but stricter, because the leagues have lots of players with similar names:
#   - the name must belong to only one person in the WHOLE Cricsheet register (not just the league files)
#   - an Indian player's id must have played in the SMAT, or T20Is for India
#   - an overseas player's id must not be a SMAT player. For an initial + surname match he must also have
#     played T20Is for his own country. For an exact name with no T20Is I can't check the country,
#     so it is marked "country not checked" (shown in the review file)
#   - for initial + surname matches the role has to fit the balls the id has (bowler bowled, batter batted)
# Anything else is left out, with the reason written in data/processed/league_match_review.csv. No guessing.
# Some of the unsure ones were checked by hand later, see the manual checks at the bottom.
import os
import pandas as pd

REG = "data/raw/register/"
MIN_ROLE_BALLS = 30   # for the role check on initial + surname matches


def clean(s):
    return str(s).lower().replace(".", "").replace("-", " ").strip()


players = pd.read_csv("data/processed/players_2027.csv")
people = pd.read_csv(REG + "people.csv", usecols=["identifier", "name", "unique_name"])
alt = pd.read_csv(REG + "names.csv")
spell = pd.concat([
    people[["identifier", "name"]],
    people[["identifier", "unique_name"]].rename(columns={"unique_name": "name"}),
    alt,
]).dropna()
spell["key"] = spell["name"].map(clean)
spell = spell.drop_duplicates(["identifier", "key"])
first = spell["key"].str.split().str[0]
last = spell["key"].str.split().str[-1]
reg_name = people.drop_duplicates("identifier").set_index("identifier")["name"]

# what each id did in the league data
league = pd.read_csv("data/processed/league_deliveries_2020_2026.csv",
                     usecols=["league", "batter_id", "bowler_id", "wides", "noballs", "super_over"])
league = league[~league["super_over"]]
faced = league[league["wides"] == 0].groupby("batter_id").size()
bowled = league[(league["wides"] == 0) & (league["noballs"] == 0)].groupby("bowler_id").size()
league_ids = set(faced.index) | set(bowled.index)
smat = league[league["league"] == "Syed Mushtaq Ali Trophy"]
smat_ids = set(smat["batter_id"]) | set(smat["bowler_id"])

# countries each id played for in T20Is (the same check as in match_names.py)
td = pd.read_csv("data/processed/t20i_deliveries_2020_2026.csv", usecols=["batter_id", "batting_team", "bowler_id", "bowling_team"])
t20i_teams = pd.concat([
    td[["batter_id", "batting_team"]].set_axis(["id", "team"], axis=1),
    td[["bowler_id", "bowling_team"]].set_axis(["id", "team"], axis=1),
]).drop_duplicates().groupby("id")["team"].agg(set)


def find_ids(name):
    # exact spelling first, then initial + surname (also two-letter initials like "YV Dhull")
    key = clean(name)
    hit = spell[spell["key"] == key]["identifier"].unique()
    if len(hit) > 0:
        return list(hit), "exact"
    parts = key.split()
    if len(parts) < 2:
        return [], "initial+surname"
    hit = spell[spell["key"] == parts[0][0] + " " + parts[-1]]["identifier"].unique()
    if len(hit) == 0:
        loose = (first.str[0] == parts[0][0]) & (last == parts[-1]) & (first.str.len() <= 3) & first.str.isalpha()
        hit = spell[loose]["identifier"].unique()
    return list(hit), "initial+surname"


used = set(players["cricsheet_id"].dropna())
review = []
for i in players.index[players["cricsheet_id"].isna()]:
    name, role = players.at[i, "name"], players.at[i, "primary_role"]
    country = {"USA": "United States of America"}.get(players.at[i, "country"], players.at[i, "country"])
    ids, method = find_ids(name)
    outcome, reason, new_id = "", "", None

    if len(ids) == 0:
        outcome, reason = "no candidate", "name not in the Cricsheet register"
    elif len(ids) > 1:
        outcome, reason = "unsure", str(len(ids)) + " people with this name in the register"
    else:
        pid = ids[0]
        f, b = int(faced.get(pid, 0)), int(bowled.get(pid, 0))
        teams = t20i_teams.get(pid, set())
        note = ""
        if pid not in league_ids:
            outcome, reason = "no candidate", "the register id has no balls in the league data"
        elif pid in used:
            outcome, reason = "unsure", "id already used by another player"
        elif country == "India" and not (pid in smat_ids or "India" in teams):
            outcome, reason = "unsure", "no SMAT or India T20I balls, could be another person"
        elif country != "India" and pid in smat_ids and country not in teams:
            outcome, reason = "unsure", "id played SMAT but the player is overseas"
        elif country != "India" and method != "exact" and country not in teams:
            outcome, reason = "unsure", "initial+surname and no T20Is for his country"
        elif method != "exact" and not ((role == "Bowler" and b >= MIN_ROLE_BALLS)
                                         or (role in ["Batter", "Wicketkeeper"] and f >= MIN_ROLE_BALLS)
                                         or (role == "All-Rounder" and (f >= MIN_ROLE_BALLS or b >= MIN_ROLE_BALLS))):
            outcome, reason = "unsure", "role does not fit the balls (faced " + str(f) + ", bowled " + str(b) + ")"
        else:
            outcome, new_id = "matched", pid
            if country != "India" and country not in teams:
                note = " (country not checked)"
            used.add(pid)
            players.at[i, "cricsheet_id"] = pid
            players.at[i, "match_method"] = "league " + method + note

    if outcome == "unsure":
        players.at[i, "match_method"] = "league unsure: " + reason
    pid_show = new_id if new_id else (ids[0] if len(ids) == 1 else "")
    review.append({
        "name": name, "country": players.at[i, "country"], "primary_role": role, "status": players.at[i, "status"],
        "price_cr": players.at[i, "price_cr"], "outcome": outcome, "method": method, "reason": reason,
        "candidate_ids": " ".join(ids[:6]), "candidate_names": " | ".join(str(reg_name.get(x, "?")) for x in ids[:6]),
        "id": new_id or "", "balls_faced": int(faced.get(pid_show, 0)) if pid_show else "",
        "balls_bowled": int(bowled.get(pid_show, 0)) if pid_show else "",
    })

review = pd.DataFrame(review)

# keep the rows of players this script matched on an earlier run, so the review file stays complete
if os.path.exists("data/processed/league_match_review.csv"):
    old_review = pd.read_csv("data/processed/league_match_review.csv")
    old_review = old_review[old_review["outcome"].isin(["matched", "matched (manual)"]) & ~old_review["name"].isin(review["name"])]
    review = pd.concat([old_review.drop(columns=[c for c in old_review.columns if c.startswith("manual_")], errors="ignore"), review], ignore_index=True)

# manual checks (15 Dec 2026): the unsure names were checked by hand against profiles
# (cricinfo id in the register, date of birth, team). data/manual/league_manual_matches.csv
# has the decision, the reason and the source for each one. Only "accept" rows are linked.
manual = pd.read_csv("data/manual/league_manual_matches.csv")
review["manual_decision"] = review["name"].map(dict(zip(manual["name"], manual["decision"]))).fillna("")
review["manual_reason"] = review["name"].map(dict(zip(manual["name"], manual["reason"]))).fillna("")
review["manual_source"] = review["name"].map(dict(zip(manual["name"], manual["source_url"]))).fillna("")
for _, m in manual[manual["decision"] == "accept"].iterrows():
    idx = players.index[players["name"] == m["name"]]
    if len(idx) != 1 or pd.notna(players.at[idx[0], "cricsheet_id"]):
        continue
    if m["cricsheet_id"] in used:
        print("manual id already used, skipped:", m["name"])
        continue
    i = idx[0]
    players.at[i, "cricsheet_id"] = m["cricsheet_id"]
    players.at[i, "match_method"] = "league manual"
    used.add(m["cricsheet_id"])
    review.loc[review["name"] == m["name"], "outcome"] = "matched (manual)"
    review.loc[review["name"] == m["name"], "id"] = m["cricsheet_id"]
print("manual matches linked:", (players["match_method"] == "league manual").sum())

review.to_csv("data/processed/league_match_review.csv", index=False)
players.to_csv("data/processed/players_2027.csv", index=False)

print(review["outcome"].value_counts())
print()
print(pd.crosstab(review["status"], review["outcome"]))
print()
print("matched by method:", players["match_method"].str.startswith("league ").sum())
print(players[players["match_method"].str.startswith("league") & ~players["match_method"].str.contains("unsure")]["match_method"].value_counts())
print(review[review["outcome"] == "unsure"]["reason"].str.replace(r"\d+ people", "N people", regex=True).str.replace(r"faced .*", "faced.. ", regex=True).value_counts())
print("linked now:", players["cricsheet_id"].notna().sum(), "of", len(players), " duplicate ids:", players["cricsheet_id"].dropna().duplicated().sum())
