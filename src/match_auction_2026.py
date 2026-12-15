# Match the 2026 IPL auction players (data/manual/ipl_2026_auction.csv) to Cricsheet ids.
# Same rules as match_league_players.py: exact spelling first, then initial + surname, only ONE hit counts,
# and anything unsure is left unmatched (listed in the output with the reason). No guessing.
# First step: if the same player is already in players_2027.csv, use the id he has there.
# Writes data/processed/ipl_2026_auction_ids.csv
import unicodedata
import pandas as pd

REG = "data/raw/register/"
MIN_ROLE_BALLS = 30


def clean(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return " ".join(s.replace(".", "").replace("-", " ").split())


auction = pd.read_csv("data/manual/ipl_2026_auction.csv")
players = pd.read_csv("data/processed/players_2027.csv")

# same person, spelled differently in the two lists (checked by hand: same country, same age)
same_player = {"Pravin Dubey": "Praveen Dubey", "William Sutherland": "Will Sutherland"}

people = pd.read_csv(REG + "people.csv", usecols=["identifier", "name", "unique_name"])
alt = pd.read_csv(REG + "names.csv")
spell = pd.concat([people[["identifier", "name"]],
                   people[["identifier", "unique_name"]].rename(columns={"unique_name": "name"}), alt]).dropna()
spell["key"] = spell["name"].map(clean)
spell = spell.drop_duplicates(["identifier", "key"])
first = spell["key"].str.split().str[0]
last = spell["key"].str.split().str[-1]
reg_name = people.drop_duplicates("identifier").set_index("identifier")["name"]

# balls each id has in our data (IPL + leagues + T20Is), used for the role check
cols = ["batter_id", "bowler_id", "wides", "noballs", "super_over"]
ipl = pd.read_csv("data/processed/deliveries_2020_2026.csv", usecols=cols)
lg = pd.read_csv("data/processed/league_deliveries_2020_2026.csv", usecols=cols + ["league"])
t20 = pd.read_csv("data/processed/t20i_deliveries_2020_2026.csv", usecols=cols + ["batting_team", "bowling_team"])
allb = pd.concat([ipl, lg, t20], ignore_index=True)
allb = allb[~allb["super_over"]]
faced = allb[allb["wides"] == 0].groupby("batter_id").size()
bowled = allb[(allb["wides"] == 0) & (allb["noballs"] == 0)].groupby("bowler_id").size()
data_ids = set(faced.index) | set(bowled.index)
smat = lg[lg["league"] == "Syed Mushtaq Ali Trophy"]
smat_ids = set(smat["batter_id"]) | set(smat["bowler_id"])
ipl_ids = set(ipl["batter_id"]) | set(ipl["bowler_id"])
t20 = t20[~t20["super_over"]]
t20_teams = pd.concat([t20[["batter_id", "batting_team"]].set_axis(["id", "team"], axis=1),
                       t20[["bowler_id", "bowling_team"]].set_axis(["id", "team"], axis=1)]).drop_duplicates().groupby("id")["team"].agg(set)


def find_ids(name):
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


by_name = {}
for i in players.index:
    by_name.setdefault(clean(players.at[i, "name"]), []).append(i)

rows = []
for _, a in auction.iterrows():
    name, country, role = a["name"], a["country"], a["role"]
    out = {"name": name, "cricsheet_id": "", "method": "", "reason": ""}
    # 1. already in the 2027 list?
    keys = {clean(name), clean(a["list_name"]), clean(same_player.get(name, name))}
    hits = sorted({i for k in keys for i in by_name.get(k, [])})
    if len(hits) == 1 and pd.notna(players.at[hits[0], "cricsheet_id"]):
        out.update(cricsheet_id=players.at[hits[0], "cricsheet_id"], method="2027 list: " + str(players.at[hits[0], "match_method"]))
        rows.append(out)
        continue
    if len(hits) == 1:
        out.update(method="unmatched", reason="in the 2027 list but he has no id there")
        rows.append(out)
        continue
    # 2. register
    ids, how = find_ids(name)
    if len(ids) == 0:
        ids, how = find_ids(a["list_name"])
    reason = ""
    if len(ids) == 0:
        reason = "name not in the Cricsheet register"
    elif len(ids) > 1:
        reason = str(len(ids)) + " people with this name in the register"
    else:
        pid = ids[0]
        f, b = int(faced.get(pid, 0)), int(bowled.get(pid, 0))
        teams = t20_teams.get(pid, set())
        if pid not in data_ids:
            reason = "the register id has no balls in our data"
        elif pid in set(players["cricsheet_id"].dropna()):
            reason = "id already used by another player in the 2027 list"
        elif country == "India" and not (pid in smat_ids or pid in ipl_ids or "India" in teams):
            reason = "no SMAT, IPL or India T20I balls, could be another person"
        elif country != "India" and pid in smat_ids and country not in teams:
            reason = "id played SMAT but the player is overseas"
        elif country != "India" and how != "exact" and country not in teams:
            reason = "initial+surname and no T20Is for his country"
        elif how != "exact" and not ((role == "Bowler" and b >= MIN_ROLE_BALLS)
                                      or (role in ["Batter", "Wicket-keeper"] and f >= MIN_ROLE_BALLS)
                                      or (role == "All-rounder" and (f >= MIN_ROLE_BALLS or b >= MIN_ROLE_BALLS))):
            reason = "role does not fit the balls (faced " + str(f) + ", bowled " + str(b) + ")"
        else:
            out.update(cricsheet_id=pid, method="register " + how)
    if reason:
        out.update(method="unmatched", reason=reason)
        if len(ids) > 0:
            out["reason"] += " [" + " | ".join(str(reg_name.get(x, "?")) + " " + x for x in ids[:4]) + "]"
    rows.append(out)

res = auction.merge(pd.DataFrame(rows), on="name")
res.to_csv("data/processed/ipl_2026_auction_ids.csv", index=False)
matched = res["cricsheet_id"].notna() & (res["cricsheet_id"] != "")
print("total:", len(res), " matched:", matched.sum(), " duplicate ids:", res.loc[matched, "cricsheet_id"].duplicated().sum())
print(pd.crosstab(res["status"], matched))
print(res.loc[~matched, ["name", "status", "reason"]].to_string(index=False))
