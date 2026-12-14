# Specialist tags (death bowler, powerplay bowler, finisher) and usual batting position.
# Vihanga decided: use IPL balls + T20I balls, but only the T20I balls where the OPPOSITION
# is one of the ICC men's T20I top 8 teams. IPL and T20I balls are added together (equal weight).
# The old IPL-only tags are kept with an ipl_ prefix so we can compare.
#
# Added 14 Dec 2026: the extra Cricsheet T20 leagues (BBL, SA20, SMAT, Blast, PSL, CPL, ILT20, MLC, LPL, BPL)
# are added too (made by src/clean_leagues.py). Here every league ball counts as ONE real ball, because the
# tag cutoffs are about real ball counts. The league weights (1.0 / 0.5) are only used in the rating
# scores in notebook 03. League balls are not filtered by opposition (no top 8 rule for leagues).
#
# ICC men's T20I team rankings, top 8 (rank date 04 December 2026):
#   1 England, 2 India, 3 Australia, 4 New Zealand, 5 South Africa, 6 Pakistan, 7 West Indies, 8 Bangladesh
#   source: https://www.icc-cricket.com/rankings/team-rankings/mens/t20i
#   (the page itself did not load for me, I read the same table from the search engine copy of that
#   page, and Wikipedia's ICC rankings portal gives the same top 8, source "ICC, 5 December 2026")
import pandas as pd

TOP8 = ["England", "India", "Australia", "New Zealand", "South Africa", "Pakistan", "West Indies", "Bangladesh"]

# tag rules (the cutoffs Vihanga chose)
MIN_PHASE_BALLS = 120    # about 20 overs in the phase over 2020-2026
DEATH_BOWL_SHARE = 0.25  # share of a bowler's balls bowled in overs 16-20
PP_BOWL_SHARE = 0.35     # share of a bowler's balls bowled in overs 1-6
FINISH_SHARE = 0.35      # share of a batter's balls faced in overs 16-20
MAX_FINISHER_POS = 7     # average batting position worse than this = tail-ender, not a finisher
MIN_BAT_INNINGS = 5      # need this many innings to say what his usual position is


def bucket(pos):
    # batting position groups from the real batting order
    # (top order is 1-3 in the plan, but openers are taken out first, so "top" here is number 3 only)
    if pos <= 2:
        return "opener"
    if pos == 3:
        return "top"
    if pos <= 6:
        return "middle"
    if pos <= 8:
        return "lower"
    return "tail"


def add_ids(d):
    # the IPL file has names only for the non-striker, so map the name to the id
    if "non_striker_id" not in d.columns:
        names = pd.concat([d[["batter", "batter_id"]].set_axis(["n", "i"], axis=1),
                           d[["bowler", "bowler_id"]].set_axis(["n", "i"], axis=1)]).drop_duplicates()
        d = d.assign(non_striker_id=d["non_striker"].map(dict(zip(names.n, names.i))))
    return d


def batting_positions(d):
    # position = order in which a player first appears at the crease (striker or non-striker)
    # worked out on the full innings, before any filtering
    rows = []
    for (m, inn), g in d.groupby(["match_id", "innings"], sort=False):
        seen = []
        for a, b in zip(g["batter_id"], g["non_striker_id"]):
            for p in (a, b):
                if pd.notna(p) and p not in seen:
                    seen.append(p)
        rows += [(m, inn, p, i) for i, p in enumerate(seen, start=1)]
    pos = pd.DataFrame(rows, columns=["match_id", "innings", "player_id", "pos"])
    pos["bucket"] = pos["pos"].map(bucket)
    return pos


def make_tags(d, pos):
    # d = the balls that count, pos = batting positions for the innings that count
    d = d[~d["super_over"]].copy()
    d["legal_ball"] = (d["wides"] == 0) & (d["noballs"] == 0)
    d["ball_faced"] = d["wides"] == 0

    # bowlers
    lb = d[d["legal_ball"]]
    bowl = lb.groupby("bowler_id").agg(balls_bowled=("over", "size"))
    bowl["death_balls"] = lb[lb["over"] >= 16].groupby("bowler_id").size()
    bowl["pp_balls"] = lb[lb["over"] <= 6].groupby("bowler_id").size()
    bowl = bowl.fillna(0)
    bowl["death_bowler"] = (bowl["death_balls"] >= MIN_PHASE_BALLS) & (bowl["death_balls"] / bowl["balls_bowled"] >= DEATH_BOWL_SHARE)
    bowl["powerplay_bowler"] = (bowl["pp_balls"] >= MIN_PHASE_BALLS) & (bowl["pp_balls"] / bowl["balls_bowled"] >= PP_BOWL_SHARE)

    # batters
    fb = d[d["ball_faced"]]
    bat = fb.groupby("batter_id").agg(balls_faced=("over", "size"))
    bat["death_balls_faced"] = fb[fb["over"] >= 16].groupby("batter_id").size()
    bat = bat.fillna(0)

    pos_sum = pos.groupby("player_id").agg(avg_bat_pos=("pos", "mean"), bat_innings=("pos", "size"))
    pos_sum["avg_bat_pos"] = pos_sum["avg_bat_pos"].round(2)
    # usual bucket = the bucket he batted in most often
    usual = pos.groupby("player_id")["bucket"].agg(lambda s: s.value_counts().index[0])
    pos_sum["usual_bat_bucket"] = usual.where(pos_sum["bat_innings"] >= MIN_BAT_INNINGS, "")

    bat = bat.join(pos_sum, how="outer")
    bat["finisher"] = ((bat["death_balls_faced"] >= MIN_PHASE_BALLS)
                       & (bat["death_balls_faced"] / bat["balls_faced"] >= FINISH_SHARE)
                       & (bat["avg_bat_pos"] <= MAX_FINISHER_POS))

    tags = bowl.join(bat, how="outer", rsuffix="_bat")
    for col in ["death_bowler", "powerplay_bowler", "finisher"]:
        tags[col] = tags[col].fillna(False).astype(bool)
    tags["bat_innings"] = tags["bat_innings"].fillna(0).astype(int)
    tags["usual_bat_bucket"] = tags["usual_bat_bucket"].fillna("")
    tags.index.name = "player_id"
    return tags.reset_index()


# ---- load ----
ipl_d = add_ids(pd.read_csv("data/processed/deliveries_2020_2026.csv"))
t20_d = add_ids(pd.read_csv("data/processed/t20i_deliveries_2020_2026.csv"))
ipl_d = ipl_d[~ipl_d["super_over"]].copy()
t20_d = t20_d[~t20_d["super_over"]].copy()
# match ids could repeat between the two files, so keep them apart
ipl_d["match_id"] = "ipl_" + ipl_d["match_id"].astype(str)
t20_d["match_id"] = "t20_" + t20_d["match_id"].astype(str)

# extra leagues (real ball counts, no weights here)
lg_d = add_ids(pd.read_csv("data/processed/league_deliveries_2020_2026.csv"))
lg_d = lg_d[~lg_d["super_over"]].copy()
lg_d["match_id"] = "lg_" + lg_d["match_id"].astype(str)

ipl_pos = batting_positions(ipl_d)
t20_pos = batting_positions(t20_d)
lg_pos = batting_positions(lg_d)

# T20I filter: keep a ball only if the other team is top 8.
# For batting the opposition is the bowling team, for bowling it is the batting team.
t20_bat = t20_d[t20_d["bowling_team"].isin(TOP8)]
t20_bowl = t20_d[t20_d["batting_team"].isin(TOP8)]
print("T20I balls (no super over):", len(t20_d),
      "| kept for batting:", len(t20_bat), "| kept for bowling:", len(t20_bowl))

# innings that count for batting positions = innings where the bowling team is top 8
keep = t20_bat[["match_id", "innings"]].drop_duplicates()
t20_pos_kept = t20_pos.merge(keep, on=["match_id", "innings"])

# ---- IPL only (old tags) ----
ipl = make_tags(ipl_d, ipl_pos)

# ---- combined ----
# bowling columns come from IPL + league + T20I balls where the batting team is top 8
# batting columns come from IPL + league + T20I balls where the bowling team is top 8
bowl_balls = pd.concat([ipl_d, lg_d, t20_bowl], ignore_index=True)
bat_balls = pd.concat([ipl_d, lg_d, t20_bat], ignore_index=True)
comb_pos = pd.concat([ipl_pos, lg_pos, t20_pos_kept], ignore_index=True)
print("league balls added (no super over):", len(lg_d))

combined = make_tags(bowl_balls, comb_pos)
bat_part = make_tags(bat_balls, comb_pos)
bat_cols = ["balls_faced", "death_balls_faced", "avg_bat_pos", "bat_innings", "usual_bat_bucket", "finisher"]
combined = combined.drop(columns=bat_cols).merge(bat_part[["player_id"] + bat_cols], on="player_id", how="outer")
for col in ["death_bowler", "powerplay_bowler", "finisher"]:
    combined[col] = combined[col].fillna(False).astype(bool)
combined["bat_innings"] = combined["bat_innings"].fillna(0).astype(int)
combined["usual_bat_bucket"] = combined["usual_bat_bucket"].fillna("")

combined.to_csv("data/processed/player_tags_combined_2020_2026.csv", index=False)

# ---- put into players_2027.csv ----
players = pd.read_csv("data/processed/players_2027.csv")
old = ["death_bowler", "powerplay_bowler", "finisher", "avg_bat_pos", "bat_innings", "usual_bat_bucket"]
drop = [c for c in players.columns if c in old or c.startswith("ipl_") and c.replace("ipl_", "") in old]
players = players.drop(columns=drop)

cols = ["player_id"] + old
ipl_cols = ipl[cols].copy()
ipl_cols.columns = ["cricsheet_id"] + ["ipl_" + c for c in old]
comb_cols = combined[cols].copy()
comb_cols.columns = ["cricsheet_id"] + old
players = players.merge(ipl_cols, on="cricsheet_id", how="left").merge(comb_cols, on="cricsheet_id", how="left")

for c in ["death_bowler", "powerplay_bowler", "finisher"]:
    players[c] = players[c].fillna(False).astype(bool)          # no data = no tag
    players["ipl_" + c] = players["ipl_" + c].fillna(False).astype(bool)
for c in ["bat_innings", "ipl_bat_innings"]:
    players[c] = players[c].fillna(0).astype(int)
for c in ["usual_bat_bucket", "ipl_usual_bat_bucket"]:
    players[c] = players[c].fillna("")
players.to_csv("data/processed/players_2027.csv", index=False)

# ---- report ----
print("\ntag counts in the 2027 list:   IPL only -> IPL + leagues + T20I vs top 8")
for c in ["death_bowler", "powerplay_bowler", "finisher"]:
    gained = players[players[c] & ~players["ipl_" + c]]["name"].tolist()
    lost = players[~players[c] & players["ipl_" + c]]["name"].tolist()
    print(f"{c:17s} {players['ipl_' + c].sum():3d} -> {players[c].sum():3d}")
    print("   gained:", gained)
    print("   lost:  ", lost)
print("\nusual batting bucket, 2027 list:")
print("IPL only:", players["ipl_usual_bat_bucket"].replace("", "none/too few innings").value_counts().to_dict())
print("combined:", players["usual_bat_bucket"].replace("", "none/too few innings").value_counts().to_dict())
print("duplicate ids:", players["cricsheet_id"].dropna().duplicated().sum(), " rows:", len(players))
