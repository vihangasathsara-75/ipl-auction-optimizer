# IPL Auction Squad Optimizer

This is a small project where I try to pick the best 15-player IPL squad under auction rules using linear programming. The model has to stay inside the salary cap, use at most 8 overseas players, and still cover roles like keepers, death bowlers and finishers.

I'm using Python and PuLP, and only real public data (sources are credited below). I'm a 2nd year AI & Data Science student at RGU/IIT, so this is a learning project, not a perfect model.

## Status

Stage 1 (data collection and cleaning) is mostly done. The model is not started yet.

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

## Project structure (planned)

```
ipl-auction-optimizer/
├── data/
│   ├── raw/
│   └── processed/
├── notebooks/
│   ├── 01_data_cleaning.ipynb
│   ├── 02_exploratory_analysis.ipynb
│   ├── 03_player_ratings.ipynb
│   └── 04_optimizer_results.ipynb
├── src/
│   ├── data_processing.py
│   ├── performance_scoring.py
│   ├── player_valuation.py
│   ├── squad_optimizer.py
│   └── squad_evaluation.py
├── dashboard/
│   └── app.py
├── results/
├── requirements.txt
└── README.md
```

## Data sources

- [Cricsheet](https://cricsheet.org/) - ball-by-ball IPL and T20 international match data, and the player register used for name matching. Cricsheet data is licensed under the [Open Data Commons Attribution License (ODC-By) 1.0](https://opendatacommons.org/licenses/by/1.0/).
- [Official IPL website](https://www.iplt20.com/) - 2027 auction player list (roles, countries, base prices) and the retained players list (retention prices).
- [ESPNcricinfo IPL 2027 squads](https://www.cricinfo.com/series/ipl-2027-1559293/squads) - roles for 56 retained players that were missing a role.
- Wikipedia player pages - country for 13 overseas retained players (the "National side" in the info box).
- [ICC men's T20I team rankings](https://www.icc-cricket.com/rankings/team-rankings/mens/t20i) - used to pick the top 8 teams.
