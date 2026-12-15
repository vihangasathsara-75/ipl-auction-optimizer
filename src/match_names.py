# Match auction list names (e.g. "Virat Kohli") to Cricsheet player ids (e.g. "V Kohli").
# Uses the Cricsheet register (names.csv has the other spellings of each player).
import pandas as pd

# Cricsheet people register, downloaded from https://cricsheet.org/register/
REG = "data/raw/register/"   # people.csv and names.csv from src/download_data.py


def clean(s):
    return str(s).lower().replace(".", "").replace("-", " ").strip()


players = pd.read_csv("data/processed/players_2027.csv")
bat = pd.read_csv("data/processed/player_batting_2020_2026.csv")
bowl = pd.read_csv("data/processed/player_bowling_2020_2026.csv")
ipl = pd.concat([bat[["player_id", "player"]], bowl[["player_id", "player"]]]).drop_duplicates("player_id")

# T20I players (made by src/clean_t20i.py). Same Cricsheet ids, so they can be used as extra candidates
t_bat = pd.read_csv("data/processed/player_batting_t20i_2020_2026.csv")
t_bowl = pd.read_csv("data/processed/player_bowling_t20i_2020_2026.csv")
t20i = pd.concat([t_bat[["player_id", "player"]], t_bowl[["player_id", "player"]]]).drop_duplicates("player_id")

people = pd.read_csv(REG + "people.csv", usecols=["identifier", "name", "unique_name"])
alt = pd.read_csv(REG + "names.csv")
# every known spelling for each id
spellings = pd.concat([
    people[["identifier", "name"]],
    people[["identifier", "unique_name"]].rename(columns={"unique_name": "name"}),
    alt,
])
spellings["key"] = spellings["name"].map(clean)
spellings = spellings.drop_duplicates(["identifier", "key"])
ipl_spellings = spellings[spellings.identifier.isin(ipl.player_id)]
# IPL ids first, T20I-only ids are only tried for players that are still unmatched
t20i_spellings = spellings[spellings.identifier.isin(set(ipl.player_id) | set(t20i.player_id))]

def find_id(name, table, loose_table=None):
    # exact spelling first, then initial + surname. Only a single hit counts.
    key = clean(name)
    hit = table[table.key == key].identifier.unique()
    method = "exact"
    if len(hit) != 1:
        # initial + surname, e.g. "Virat Kohli" -> "v kohli"
        parts = key.split()
        short = parts[0][0] + " " + parts[-1] if len(parts) > 1 else key
        hit = table[table.key == short].identifier.unique()
        if loose_table is not None and len(hit) == 0 and len(parts) > 1:
            # T20I names often have two initials, e.g. "Dunith Wellalage" -> "DN Wellalage"
            first = loose_table.key.str.split().str[0]
            last = loose_table.key.str.split().str[-1]
            hit = loose_table[(first.str[0] == parts[0][0]) & (last == parts[-1]) & (first.str.len() <= 3)].identifier.unique()
        method = "initial+surname"
    if len(hit) == 1:
        return hit[0], method
    return None, ("no IPL data" if len(hit) == 0 else "ambiguous")


ids, how = [], []
for name in players["name"]:
    i, method = find_id(name, ipl_spellings)
    ids.append(i); how.append(method)

# fixes I checked by hand. None = the initial+surname match picked the wrong player
manual = {
    "Sai Sudharsan": "B Sai Sudharsan", "Varun Chakaravarthy": "CV Varun",
    "Mayank Yadav": "MP Yadav", "Vaibhav Arora": "VG Arora", "Jitesh Sharma": "JM Sharma",
    "Nitish Kumar Reddy": "Nithish Kumar Reddy", "Mohd. Arshad Khan": "Arshad Khan",
    "Rasikh Dar": "Rasikh Salam", "Auqib Dar": "Auqib Nabi", "Vyshak Vijaykumar": "Vijaykumar Vyshak",
    "Digvesh Rathi": "DS Rathi", "Raj Angad Bawa": "RA Bawa", "Gurnoor Singh Brar": "Gurnoor Brar",
    "Manav Suthar": "MJ Suthar", "Praful Hinge": "PP Hinge", "Finn Allen": "FH Allen",
    "Sarfaraz Khan": "SN Khan", "Vaibhav Sooryavanshi": "V Suryavanshi",
    "Arshin Kulkarni": "AA Kulkarni", "Ramakrishna Ghosh": "RS Ghosh", "Prashant Solanki": "PH Solanki",
    "Sachin Yadav": None, "Rituraj Sharma": None, "Anmol Sharma": None,
    "Rajandeep Singh": None, "Sumit Sharma": None, "Karthik B Nair": None,
}
name_to_id = dict(zip(ipl.player, ipl.player_id))
for i, name in enumerate(players["name"]):
    if name in manual:
        ids[i] = name_to_id.get(manual[name]) if manual[name] else None
        how[i] = "manual" if manual[name] else "no IPL data"

# which countries each id played for in T20Is, used to check the T20I-only matches
td = pd.read_csv("data/processed/t20i_deliveries_2020_2026.csv", usecols=["batter_id", "batting_team", "bowler_id", "bowling_team"])
t20i_teams = pd.concat([
    td[["batter_id", "batting_team"]].set_axis(["id", "team"], axis=1),
    td[["bowler_id", "bowling_team"]].set_axis(["id", "team"], axis=1),
]).drop_duplicates().groupby("id")["team"].agg(set)

# second pass: players without a match yet, try the ids that only appear in T20I data.
# A T20I-only id must have played T20Is for the player's own country, otherwise two different
# people with the same name get mixed up (e.g. an Indian auction player and a Romania player).
ipl_ids = set(ipl.player_id)
for i, name in enumerate(players["name"]):
    if ids[i] is not None:
        continue
    country = players["country"][i]
    country = {"USA": "United States of America"}.get(country, country)  # Cricsheet team name
    ok = t20i_spellings[t20i_spellings.identifier.map(lambda x: x in ipl_ids or country in t20i_teams[x])]
    # the looser two-initials match is only trusted if the id played T20Is for his country,
    # or for overseas players (for Indians it is too easy to pick the wrong "S Kumar")
    loose = ok[ok.identifier.map(lambda x: country in t20i_teams.get(x, set()) or (country != "India" and x in ipl_ids))]
    new_id, method = find_id(name, ok, loose_table=loose)
    if new_id is not None and new_id in ids:   # never give two players the same id
        how[i] = "ambiguous"
    elif new_id is not None:
        ids[i] = new_id
        how[i] = "t20i " + method
    elif method == "ambiguous":
        how[i] = "ambiguous"
    else:
        # is there a T20I player with this name from another country? (just for the report)
        other, _ = find_id(name, t20i_spellings)
        how[i] = "name only matches other country" if other is not None else "no IPL or T20I data"

players["cricsheet_id"] = ids
players["match_method"] = how
players.to_csv("data/processed/players_2027.csv", index=False)
print(players.match_method.value_counts())

print("duplicate ids:", players.cricsheet_id.dropna().duplicated().sum())
print("linked:", players.cricsheet_id.notna().sum(), "of", len(players))
