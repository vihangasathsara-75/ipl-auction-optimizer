# Squad optimizer used by the dashboard (app.py). Same logic as notebook 05.
# cost  = predicted price from notebook 04 (reserve x 2026 mean markup by nationality)
# worth = rating rank matched to the same rank of the real 2026 sold prices
import os
import numpy as np
import pandas as pd
import pulp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

# salary cap available (cr) per team, from the official TATA IPL 2027 retained player list (iplt20.com, 18 Nov 2026)
PURSE_LEFT = {
    "Chennai Super Kings": 28.05, "Delhi Capitals": 39.50, "Gujarat Titans": 8.75,
    "Kolkata Knight Riders": 41.65, "Lucknow Super Giants": 47.45, "Mumbai Indians": 32.60,
    "Punjab Kings": 18.60, "Rajasthan Royals": 27.05, "Royal Challengers Bengaluru": 14.15,
    "Sunrisers Hyderabad": 40.15,
}
MINS = {"opener": 2, "middle": 3, "finisher": 1, "death_bowler": 2, "powerplay_bowler": 2}


def add_flags(df):
    df = df.copy()
    df["opener"] = df.usual_bat_bucket == "opener"    # usual positions 1-2
    df["middle"] = df.usual_bat_bucket == "middle"    # usual positions 4-6, number 3 is not counted
    for c in ["finisher", "death_bowler", "powerplay_bowler"]:
        df[c] = df[c].fillna(False).astype(bool)
    return df


def load_data():
    ratings = pd.read_csv(os.path.join(DATA, "processed", "player_ratings.csv"))
    players = pd.read_csv(os.path.join(DATA, "processed", "players_2027.csv"))
    prices = pd.read_csv(os.path.join(DATA, "processed", "predicted_prices_2027.csv"))
    auction = pd.read_csv(os.path.join(DATA, "manual", "ipl_2026_auction.csv"))

    pool = ratings[(ratings.status == "auction_pool") & ratings.overall_rating.notna()].copy()
    pool = pool.merge(prices[["name", "predicted_price_cr"]], on="name", how="left").rename(columns={"predicted_price_cr": "cost_cr"})
    sold = auction[auction.status == "sold"]
    pool["worth_cr"] = np.quantile(sold.sold_price_cr.values, pool.overall_rating.rank(pct=True).values)
    pool = add_flags(pool)
    retained = add_flags(players[players.status == "retained"])
    return pool, retained


def solve_team(team, budget, pool, retained, max_buys=None, max_overseas=None, mins=MINS):
    # returns (status, retained squad of the team, bought players). mins={} = no squad minimums
    ret = retained[retained.team == team]
    if max_buys is None:
        max_buys = 25 - len(ret)
    if max_overseas is None:
        max_overseas = 8 - int(ret.overseas.astype(bool).sum())

    prob = pulp.LpProblem("buys", pulp.LpMaximize)
    x = {i: prob.add_variable(f"buy_{i}", cat="Binary") for i in pool.index}
    prob += pulp.lpSum(pool.worth_cr[i] * x[i] for i in pool.index)
    prob += pulp.lpSum(x.values()) <= max_buys
    prob += pulp.lpSum(x[i] for i in pool.index if pool.overseas[i]) <= max_overseas
    prob += pulp.lpSum(pool.cost_cr[i] * x[i] for i in pool.index) <= budget + 1e-6
    for k, need in mins.items():
        have = int(ret[k].sum())
        if have < need:
            prob += pulp.lpSum(x[i] for i in pool.index if pool[k][i]) >= need - have
    stats = prob.solve(pulp.getSolver("HiGHS", msg=False))
    status = stats.status.name
    chosen = [i for i in pool.index if x[i].value() is not None and x[i].value() > 0.5] if status == "Optimal" else []
    return status, ret, pool.loc[chosen].sort_values("worth_cr", ascending=False)


def minimum_check(ret, buys):
    rows = []
    for k, need in MINS.items():
        have, got = int(ret[k].sum()), int(buys[k].sum())
        rows.append({"minimum": k, "need": need, "retained": have, "bought": got, "total": have + got, "met": have + got >= need})
    return pd.DataFrame(rows)
