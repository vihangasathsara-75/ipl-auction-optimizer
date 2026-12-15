# Streamlit dashboard for the squad optimizer. Run with: streamlit run app.py
import os
import sys
import matplotlib.pyplot as plt
import streamlit as st

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))
from optimizer import PURSE_LEFT, load_data, solve_team, minimum_check

st.set_page_config(page_title="IPL Squad Optimizer", layout="wide")
st.title("IPL Auction Squad Optimizer")
st.write("Pick a team and a budget. The optimizer buys players from the rated auction pool to get the most total worth.")

pool, retained = load_data()

team = st.sidebar.selectbox("Team", list(PURSE_LEFT), index=list(PURSE_LEFT).index("Lucknow Super Giants"))
purse = PURSE_LEFT[team]
budget = st.sidebar.slider("Budget (cr)", 0.0, float(purse), float(purse), step=0.05)

status, ret, buys = solve_team(team, budget, pool, retained)
st.subheader(team)
st.write(f"Retained: {len(ret)} ({int(ret.overseas.astype(bool).sum())} overseas). Purse left before the auction: {purse} cr. "
         f"Can buy up to {25 - len(ret)}, at most {8 - int(ret.overseas.astype(bool).sum())} overseas.")

if status != "Optimal":
    st.error(f"No solution: {status}")
else:
    spent = buys.cost_cr.sum()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Players bought", len(buys))
    c2.metric("Spent (cr)", f"{spent:.2f}")
    c3.metric("Left (cr)", f"{budget - spent:.2f}")
    c4.metric("Total worth (cr)", f"{buys.worth_cr.sum():.2f}")

    st.write("**Bought players**")
    cols = ["name", "primary_role", "overseas", "opener", "middle", "finisher", "death_bowler", "powerplay_bowler",
            "cost_cr", "worth_cr", "overall_rating"]
    st.dataframe(buys[cols].round(2), hide_index=True)

    st.write("**Minimum check** (squad = retained + bought)")
    st.dataframe(minimum_check(ret, buys), hide_index=True)

    st.write("**Worth vs cost of the rated pool**")
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.scatter(pool.cost_cr, pool.worth_cr, color="lightgray", label="rated pool")
    ax.scatter(buys.cost_cr, buys.worth_cr, color="tab:red", label="bought")
    for _, r in buys.iterrows():
        ax.annotate(r["name"], (r.cost_cr, r.worth_cr), fontsize=7)
    ax.set_xlabel("predicted cost (cr)")
    ax.set_ylabel("worth (cr)")
    ax.legend()
    st.pyplot(fig)

st.caption("Data: Cricsheet ball-by-ball data, the official IPL 2027 auction and retained player lists, and the 2026 IPL auction results "
           "(iplt20.com, Wikipedia, Outlook India). Limits: only the 174 rated pool players can be picked; worth assumes rating rank = 2026 price rank; "
           "cost is an expected price (reserve x the 2026 mean markup); the minimums never bind for the real retained squads; "
           "each team is solved on its own against the full pool, so picks overlap between teams.")
