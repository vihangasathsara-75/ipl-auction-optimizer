"""Build the player table for the IPL 2027 auction.

Sources are the official iplt20.com auction and retained lists, saved as files on my computer
(folder data/raw/ipl_lists/, copied there by hand from an earlier project):
- auction_2027_pool_full.csv : auction pool (country, specialism, reserve price)
- iplt20_2027_ret.html       : retained players by team (* = overseas)
- auction_2025_sold.csv, auction_2026_sold.csv : used only to fill country and
  role for retained players
"""

import re
from pathlib import Path

import pandas as pd

SRC = Path("data/raw/ipl_lists")   # official IPL list files, copied here by hand
OUT = Path(__file__).resolve().parent.parent / "data" / "processed" / "players_2027.csv"

TEAMS = ["Chennai Super Kings", "Delhi Capitals", "Gujarat Titans",
         "Kolkata Knight Riders", "Lucknow Super Giants", "Mumbai Indians",
         "Punjab Kings", "Rajasthan Royals", "Royal Challengers Bengaluru",
         "Sunrisers Hyderabad"]


def clean_name(name):
    # some names have double spaces, e.g. "Jos  Buttler"
    return re.sub(r"\s+", " ", str(name)).strip()


def load_pool():
    pool = pd.read_csv(SRC / "auction_2027_pool_full.csv")
    df = pd.DataFrame({
        "name": pool["name"].map(clean_name),
        "country": pool["country"],
        "overseas": pool["country"] != "India",
        "primary_role": pool["specialism"].str.title(),  # BATTER -> Batter
        "status": "auction_pool",
        "price_cr": pool["reserve_lakh"] / 100,  # reserve price is in lakh
        "team": "",
        "source": "auction_2027_pool_full.csv",
    })
    return df


def load_retained():
    html = (SRC / "iplt20_2027_ret.html").read_text(encoding="utf-8")
    text = re.sub(r"<script.*?</script>|<style.*?</style>", "", html, flags=re.S)
    text = re.sub(r"<[^>]+>", "\n", text)
    lines = [l.strip() for l in text.split("\n") if l.strip()]

    start = lines.index("A franchise-wise list of retained players is as follows:") + 1
    rows, team = [], None
    for line in lines[start:]:
        if line == "Franchise":  # start of the summary table
            break
        if line.rstrip(":") in TEAMS:
            team = line.rstrip(":")
            continue
        for part in line.split(","):
            part = part.strip().rstrip(".")
            if not part:
                continue
            rows.append({
                "name": clean_name(part.replace("*", "").replace("(T)", "")),
                "overseas": "*" in part,
                "team": team,
            })
    df = pd.DataFrame(rows)
    # the page only marks overseas players, so the others are Indian
    df["country"] = df["overseas"].map({True: "", False: "India"})
    return df


def load_sold():
    sold = pd.concat([pd.read_csv(SRC / "auction_2025_sold.csv"),
                      pd.read_csv(SRC / "auction_2026_sold.csv")])
    sold["key"] = sold["name"].map(lambda n: clean_name(n).lower())
    # keep the latest row if a player was sold in both years
    sold = sold.drop_duplicates("key", keep="last")
    return sold.set_index("key")


def fill_retained(ret, sold):
    roles, countries, sources = [], [], []
    for _, r in ret.iterrows():
        key = r["name"].lower()
        role, country, src = "", r["country"], "iplt20_2027_ret.html"
        if key in sold.index:
            s = sold.loc[key]
            role = s["role"]
            if r["overseas"] and s["nationality"] != "Overseas":
                country = s["nationality"]
            src += "; " + s["src"]
        roles.append(role)
        countries.append(country)
        sources.append(src)
    ret["primary_role"] = roles
    ret["country"] = countries
    ret["source"] = sources
    ret["status"] = "retained"
    ret["price_cr"] = ""  # retention prices are not in these files
    return ret


def main():
    pool = load_pool()
    sold = pd.concat([pd.read_csv(SRC / f).assign(src=f)
                      for f in ["auction_2025_sold.csv", "auction_2026_sold.csv"]])
    sold["key"] = sold["name"].map(lambda n: clean_name(n).lower())
    sold = sold.drop_duplicates("key", keep="last").set_index("key")

    ret = fill_retained(load_retained(), sold)
    cols = ["name", "country", "overseas", "primary_role", "status",
            "price_cr", "team", "source"]
    players = pd.concat([pool[cols], ret[cols]], ignore_index=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    players.to_csv(OUT, index=False)

    print(players["status"].value_counts())
    print("overseas:", players.groupby("status")["overseas"].sum().to_dict())
    print("roles:", players["primary_role"].value_counts(dropna=False).to_dict())
    print("saved", OUT, len(players), "rows")


if __name__ == "__main__":
    main()
