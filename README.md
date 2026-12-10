# IPL Auction Squad Optimizer

This is a small project where I try to pick the best 15-player IPL squad under auction rules using linear programming. The model has to stay inside the salary cap, use at most 8 overseas players, and still cover roles like keepers, death bowlers and finishers.

I'm using Python and PuLP, and only real public data (sources are credited below). I'm a 2nd year AI & Data Science student at RGU/IIT, so this is a learning project, not a perfect model.

## Status

Just getting started. Data and model coming soon.

## Plan

**Stage 1 - Data collection and cleaning**
- [ ] Collect IPL player and match data
- [ ] Combine player stats across seasons
- [ ] Clean player names and team info
- [ ] Handle missing values and duplicates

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

- [Cricsheet](https://cricsheet.org/) - ball-by-ball IPL match data. Cricsheet match data is licensed under the [Open Data Commons Attribution License (ODC-By) 1.0](https://opendatacommons.org/licenses/by/1.0/).
- Auction prices - source to be added
