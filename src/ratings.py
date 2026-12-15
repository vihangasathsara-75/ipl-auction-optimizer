# rating_table() from notebook 04, moved here so notebook 06 can use it too.
# Same method as notebook 03: weighted leagues, T20Is only vs the top 8, 60 ball minimum,
# percentile scores, shrink with k=300, overall rating by primary role.
import os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(ROOT, "data", "processed")

TOP8 = ["England", "India", "Australia", "New Zealand", "South Africa", "Pakistan", "West Indies", "Bangladesh"]
MIN_GENERAL_BALLS = 60
SHRINK_BALLS = 300
BOWLER_WICKETS = ["caught", "bowled", "lbw", "caught and bowled", "stumped", "hit wicket"]
KEEP = ["match_id", "weight", "date", "innings", "over", "batting_team", "bowling_team", "batter_id", "bowler_id",
        "batter_runs", "wides", "noballs", "player_out", "player_out_id", "dismissal_kind"]

_balls = {}   # loaded once


def load_balls():
    if _balls:
        return _balls
    ipl = pd.read_csv(os.path.join(PROC, "deliveries_2020_2026.csv.gz"))
    t20 = pd.read_csv(os.path.join(PROC, "t20i_deliveries_2020_2026.csv.gz"))
    league = pd.read_csv(os.path.join(PROC, "league_deliveries_2020_2026.csv.gz"),
                         usecols=[c for c in KEEP if c != "weight"] + ["weight", "super_over"])
    ipl, t20, league = ipl[~ipl.super_over].copy(), t20[~t20.super_over].copy(), league[~league.super_over].copy()
    ipl["match_id"] = "ipl_" + ipl["match_id"].astype(str)
    t20["match_id"] = "t20_" + t20["match_id"].astype(str)
    league["match_id"] = "lg_" + league["match_id"].astype(str)
    ipl["weight"] = 1.0
    t20["weight"] = 1.0
    # the IPL file only has the name of the player who got out, so map name -> id
    names = pd.concat([ipl[["batter", "batter_id"]].set_axis(["n", "i"], axis=1),
                       ipl[["bowler", "bowler_id"]].set_axis(["n", "i"], axis=1)]).drop_duplicates()
    _balls["name_to_id"] = dict(zip(names.n, names.i))
    ipl["player_out_id"] = None
    _balls["ipl"], _balls["t20"], _balls["league"] = ipl[KEEP], t20[KEEP], league[KEEP]
    return _balls


def percentile_score(series, higher_better=True):
    return series.rank(pct=True, ascending=higher_better) * 100


def shrink_score(score, balls, k=SHRINK_BALLS):
    w = balls / (balls + k)
    return w * score + (1 - w) * score.mean()


def bowler_stats(x):
    x = x.copy()
    x["wicket_bowler"] = x.dismissal_kind.isin(BOWLER_WICKETS)
    x["dot"] = x.bowler_runs == 0
    x["runs_w"] = x.bowler_runs * x.weight
    x["wickets_w"] = x.wicket_bowler * x.weight
    x["dots_w"] = x["dot"] * x.weight
    s = x.groupby("bowler_id").agg(balls_bowled=("over", "size"), balls_bowled_w=("weight", "sum"),
                                   runs_w=("runs_w", "sum"), wickets_w=("wickets_w", "sum"), dots_w=("dots_w", "sum"))
    s["economy"] = 6 * s["runs_w"] / s["balls_bowled_w"]
    s["wickets_per_over"] = 6 * s["wickets_w"] / s["balls_bowled_w"]
    s["dot_ball_pct"] = 100 * s["dots_w"] / s["balls_bowled_w"]
    return s


def rating_table(roles, cutoff=None, start=None, ipl_only=False):
    # roles = Series: cricsheet_id -> primary role (Batter / Wicketkeeper / Bowler / All-Rounder).
    #         Only these players are ranked against each other.
    # cutoff = last match date that counts, start = first match date that counts (None = no limit)
    # ipl_only = True -> only IPL balls (used for the season outcome in notebook 06)
    b = load_balls()
    parts = [b["ipl"]] if ipl_only else [b["ipl"], b["league"], b["t20"]]
    if cutoff:
        parts = [p[p.date <= cutoff] for p in parts]
    if start:
        parts = [p[p.date >= start] for p in parts]
    if ipl_only:
        bowl_balls = bat_balls = parts[0].copy()
    else:
        i, l, t = parts
        bowl_balls = pd.concat([i, l, t[t.batting_team.isin(TOP8)]], ignore_index=True)
        bat_balls = pd.concat([i, l, t[t.bowling_team.isin(TOP8)]], ignore_index=True)
    bat_balls = bat_balls.copy()
    bat_balls["player_out_id"] = bat_balls.player_out_id.fillna(bat_balls.player_out.map(b["name_to_id"]))

    f = bat_balls[bat_balls.wides == 0].copy()
    f["runs_w"] = f.batter_runs * f.weight
    bat = f.groupby("batter_id").agg(balls_faced=("over", "size"), balls_faced_w=("weight", "sum"), runs_w=("runs_w", "sum"))
    outs = bat_balls[bat_balls.player_out_id.notna() & (bat_balls.dismissal_kind != "retired hurt")]
    bat["outs_w"] = outs.groupby("player_out_id").weight.sum()
    bat["outs_w"] = bat["outs_w"].fillna(0)
    bat["strike_rate"] = 100 * bat["runs_w"] / bat["balls_faced_w"]
    bat["average"] = bat["runs_w"] / bat["outs_w"].where(bat["outs_w"] > 0, 1)
    be = bat[bat.index.isin(roles.index) & (bat.balls_faced >= MIN_GENERAL_BALLS)].copy()
    be["batting_score"] = 0.5 * percentile_score(be["strike_rate"]) + 0.5 * percentile_score(be["average"])
    be["batting_score_adj"] = shrink_score(be["batting_score"], be["balls_faced_w"])

    lb = bowl_balls[(bowl_balls.wides == 0) & (bowl_balls.noballs == 0)].copy()
    lb["bowler_runs"] = lb.batter_runs + lb.wides + lb.noballs
    bowl = bowler_stats(lb)
    wl = bowl[bowl.index.isin(roles.index) & (bowl.balls_bowled >= MIN_GENERAL_BALLS)].copy()
    wl["bowling_score"] = (0.45 * percentile_score(wl["economy"], higher_better=False)
                           + 0.30 * percentile_score(wl["wickets_per_over"])
                           + 0.25 * percentile_score(wl["dot_ball_pct"]))
    wl["bowling_score_adj"] = shrink_score(wl["bowling_score"], wl["balls_bowled_w"])

    out = pd.DataFrame({"role": roles})
    out["balls_faced"] = bat["balls_faced"].reindex(out.index).fillna(0).astype(int)
    out["balls_bowled"] = bowl["balls_bowled"].reindex(out.index).fillna(0).astype(int)
    out["batting_score_adj"] = be["batting_score_adj"].round(2)
    out["bowling_score_adj"] = wl["bowling_score_adj"].round(2)

    def overall(r):
        if r.role in ["Batter", "Wicketkeeper"]:
            return r.batting_score_adj
        if r.role == "Bowler":
            return r.bowling_score_adj
        vals = [v for v in [r.batting_score_adj, r.bowling_score_adj] if pd.notna(v)]
        return sum(vals) / len(vals) if vals else float("nan")
    out["overall_rating"] = out.apply(overall, axis=1).round(2)
    return out
