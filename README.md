# IPL Auction Squad Optimizer

This is a small project where I try to pick the best 15-player IPL squad under auction rules using linear programming. The model has to stay inside the salary cap, use at most 8 overseas players, and still cover roles like keepers, death bowlers and finishers.

I'm using Python and PuLP, and only real public data (sources are credited below). I'm a 2nd year AI & Data Science student at RGU/IIT, so this is a learning project, not a perfect model.

## Status

All 6 stages are done: data cleaning, EDA, player ratings, the price model and squad optimizer, the Streamlit dashboard, and the 2026 backtest in notebook 06. The notebooks can be opened in Colab (see "How to check this project" below).

## Plan

**Stage 1 - Data collection and cleaning**
- [x] Collect IPL player and match data
- [x] Combine player stats across seasons (2020-2026)
- [x] Clean player names and team info
- [x] Handle missing values and duplicates
- [x] Build the 2027 player list (auction pool + retained players) with prices and roles
- [x] Match player names to Cricsheet ids
- [x] Clean T20 international data (2020 onwards)
- [x] Add role tags (death bowler, powerplay bowler, finisher, batting position)
- [x] Add more Cricsheet T20 leagues (BBL, SA20, SMAT, T20 Blast, PSL, CPL, ILT20, MLC, LPL, BPL) so more of the auction pool has data

**Stage 2 - Exploratory data analysis**
- [ ] Batting and bowling performance
- [ ] Find consistent players
- [ ] Powerplay and death-over performance
- [ ] Plot performance trends

**Stage 3 - Player rating system**
- [ ] Role-specific performance scores
- [ ] Normalise the metrics
- [ ] Value for money (score vs price)
- [ ] Find undervalued players

**Stage 4 - Optimization engine**
- [ ] PuLP model
- [ ] Salary cap constraint
- [ ] Overseas limit
- [ ] Squad composition (keepers, death bowlers, finishers etc.)
- [ ] Generate the optimal squad

**Stage 5 - Dashboard (Streamlit)**
- [ ] Show selected players, total spend and remaining budget
- [ ] Compare alternative squads and show weaknesses
- [ ] Let the user change the constraints

**Stage 6 - Evaluation**
- [ ] Compare optimised squads with real squads
- [ ] Try different budget limits
- [ ] Measure squad balance
- [ ] Check if picked players actually did well the next season (only using data up to season N to pick, then checking season N+1)

## Decisions so far

- Seasons 2020 onwards, using the year of the match date (not Cricsheet's season label).
- T20I data is used together with IPL data, but only T20I balls where the opposition is in the ICC men's T20I top 8: ENG, IND, AUS, NZ, SA, PAK, WI, BAN (ICC rankings, 4 Dec 2026).
- Death bowler: at least 120 death-over balls (overs 16-20) and at least 25% of his balls in the death overs.
- Powerplay bowler: at least 120 powerplay balls (overs 1-6) and at least 35% of his balls in the powerplay.
- Finisher: at least 120 death-over balls faced and at least 35% of his balls faced in the death overs, not counting tail-enders.
- Retention prices come from the official IPL retained players list.
- Extra T20 leagues (2020 onwards) are used too, with a weight per ball in the rating scores: 1.0 for BBL and SA20 (strong leagues with many international players), 0.5 for SMAT, T20 Blast, PSL, CPL, ILT20, MLC, LPL and BPL (weaker or less international, SMAT is Indian domestic cricket). IPL balls and the T20I balls vs the top 8 are 1.0. These weights are my own choice.
- The Hundred is not used. It has 5-ball overs, so the powerplay (overs 1-6) and death (overs 16-20) phases do not mean the same thing.
- The 120 ball minimum and the death / powerplay / finisher tags use real ball counts. The weights are only used for the rating scores, and the shrinking of small samples uses the weighted balls.
- Players are matched to the league data by name only if the name belongs to one person in the whole Cricsheet register (and Indian players must have SMAT or India T20I balls). If I was not sure, the player is left out and listed in data/processed/league_match_review.csv.

## Project structure

```
ipl-auction-optimizer/
├── data/
│   ├── raw/          (not in the repo, notebook 01 downloads it in Colab)
│   ├── manual/       (hand collected files, e.g. the 2026 auction results)
│   └── processed/    (only the files needed to run notebooks 02-06 and the dashboard)
├── notebooks/
│   ├── 01_data_cleaning.ipynb
│   ├── 02_eda.ipynb
│   ├── 03_player_ratings.ipynb
│   ├── 04_price_model.ipynb
│   ├── 05_squad_optimizer.ipynb
│   └── 06_evaluation.ipynb
├── src/
│   ├── download_data.py, clean_t20i.py, clean_leagues.py
│   ├── build_player_table.py, match_names.py, match_league_players.py
│   ├── fill_roles.py, check_players.py, make_tags.py, match_auction_2026.py
│   ├── optimizer.py
│   └── ratings.py
├── app.py            (Streamlit dashboard)
├── results/
├── requirements.txt
└── README.md
```

## How to check this project

- **Read on GitHub:** open the notebooks in the `notebooks/` folder. GitHub shows the saved outputs, so you don't need to run anything.
- **Run in Colab:** click a badge below. The first cell only does something in Colab: it clones this repo, installs PuLP and HiGHS if needed, and for notebook 01 downloads the raw Cricsheet files. Then use Runtime > Run all.
- **Run the dashboard:** see "Run the dashboard" below. Live dashboard: (link will be added after deploying)

| Notebook | Colab |
|---|---|
| [01 - Data cleaning](notebooks/01_data_cleaning.ipynb) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/vihangasathsara-75/ipl-auction-optimizer/blob/main/notebooks/01_data_cleaning.ipynb) |
| [02 - EDA](notebooks/02_eda.ipynb) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/vihangasathsara-75/ipl-auction-optimizer/blob/main/notebooks/02_eda.ipynb) |
| [03 - Player ratings](notebooks/03_player_ratings.ipynb) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/vihangasathsara-75/ipl-auction-optimizer/blob/main/notebooks/03_player_ratings.ipynb) |
| [04 - Price model](notebooks/04_price_model.ipynb) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/vihangasathsara-75/ipl-auction-optimizer/blob/main/notebooks/04_price_model.ipynb) |
| [05 - Squad optimizer](notebooks/05_squad_optimizer.ipynb) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/vihangasathsara-75/ipl-auction-optimizer/blob/main/notebooks/05_squad_optimizer.ipynb) |
| [06 - Evaluation (2026 backtest)](notebooks/06_evaluation.ipynb) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/vihangasathsara-75/ipl-auction-optimizer/blob/main/notebooks/06_evaluation.ipynb) |

The processed data the notebooks need is in `data/processed/`. The big ball-by-ball files are stored gzipped (`.csv.gz`) to keep the repo small, and pandas reads them directly. The raw Cricsheet files are not in the repo.

## Data sources

- [Cricsheet](https://cricsheet.org/) - ball-by-ball IPL and T20 international match data, and the player register used for name matching. Cricsheet data is licensed under the [Open Data Commons Attribution License (ODC-By) 1.0](https://opendatacommons.org/licenses/by/1.0/).
- Cricsheet men's T20 league data (same site and same ODC-By 1.0 licence): [Big Bash League](https://cricsheet.org/downloads/bbl_male_json.zip), [SA20](https://cricsheet.org/downloads/sat_male_json.zip), [Syed Mushtaq Ali Trophy](https://cricsheet.org/downloads/sma_male_json.zip), [T20 Blast](https://cricsheet.org/downloads/ntb_male_json.zip), [PSL](https://cricsheet.org/downloads/psl_male_json.zip), [CPL](https://cricsheet.org/downloads/cpl_male_json.zip), [ILT20](https://cricsheet.org/downloads/ilt_male_json.zip), [Major League Cricket](https://cricsheet.org/downloads/mlc_male_json.zip), [Lanka Premier League](https://cricsheet.org/downloads/lpl_male_json.zip), [Bangladesh Premier League](https://cricsheet.org/downloads/bpl_male_json.zip). The Hundred file was downloaded only to check its format and is not used. Data gap: the SMAT file has no matches in 2020 or 2025, and only 44, 39 and 8 matches in 2022, 2023 and 2024, so SMAT is patchy.
- [Official IPL website](https://www.iplt20.com/) - 2027 auction player list (roles, countries, base prices) and the retained players list (retention prices).
- [ESPNcricinfo IPL 2027 squads](https://www.cricinfo.com/series/ipl-2027-1559293/squads) - roles for 56 retained players that were missing a role.
- Wikipedia player pages - country for 13 overseas retained players (the "National side" in the info box).
- [ICC men's T20I team rankings](https://www.icc-cricket.com/rankings/team-rankings/mens/t20i) - used to pick the top 8 teams.
- 2026 IPL auction results (notebook 04, price model), saved in data/manual/ipl_2026_auction.csv:
  - [IPL 2026 sold players](https://www.iplt20.com/auction/2026/sold) - sold players with base price, sold price and team.
  - Wikipedia, [List of 2026 Indian Premier League personnel changes](https://en.wikipedia.org/wiki/List_of_2026_Indian_Premier_League_personnel_changes) - used to check the sold players.
  - Unsold players list: [Outlook India](https://www.outlookindia.com/sports/cricket/indian-premier-league-2026-mini-auction-sold-unsold-players-list), checked against [Wisden](https://www.wisden.com/series/ipl-2026/cricket-news/ipl-2026-auction-complete-list-of-players-unsold) and [The Economic Times](https://economictimes.indiatimes.com/news/new-updates/ipl-auction-2026-players-list-check-full-team-wise-sold-and-unsold-players-list-with-price/articleshow/126031646.cms).
  - [Official TATA IPL 2026 auction list (PDF)](https://www.iplt20.com/cms/files/jot2qw8s50z1/6I7aEzrceYYpeUVi2qZm3/ce1814c9d6d5b2a8e112f45202804884/TATA-IPL-2026-Auction-List-8.12.25.pdf) - country, role and reserve price.

## Findings so far

- Squad optimizer v1 (notebook 05): the squad minimums never bind for the real retained squads, because every team already meets them with its retained players. The budget only binds for Gujarat Titans (8.75 cr). Each team is solved separately against the full pool, so the picks overlap between teams, for example Blessing Muzarabani is picked by all 10 teams.

## Run the dashboard

Install the requirements, then start the app:

    pip install -r requirements.txt
    streamlit run app.py

## Evaluation

In notebook 06 I did a backtest on the 2026 auction. I picked for each team using only data from before the auction, then checked how those players did in IPL 2026.

- The optimizer's picks rated about the same as the real buys (mean season rating 54.55 vs 54.13).
- Fewer of the optimizer's picks played enough balls to get a season rating (28% vs 35%).
- The optimizer likes cheap unsold players at their reserve price, and a lot of them barely played in 2026.
- Each team is solved on its own from the same pool, so the picks overlap a lot. There are only 16 different players across the 75 picks.
- The samples are small. Only 28 of the 156 auction players got a season rating.

So on this one season, the optimizer did not clearly beat the teams' real choices.
