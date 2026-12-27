"""
Stage 2 - Clean the data.

Reads  data/processed/votes_municipal_long.csv.gz   (made by 01_get_data.py)
Makes  data/processed/votes_clean.csv.gz            one row per proposal and municipality
       data/processed/cleaning_log.csv              how much each step removed

Run from the project folder:   python code/02_clean_data.py      (a few seconds)

Origin (course requirement 6.6): written with the help of Claude (Anthropic), which was asked
for "a script that cleans the vote table, logs what each step removes and adds
the yes-shares the next stages need".
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
IN_FILE = ROOT / "data" / "processed" / "votes_municipal_long.csv.gz"
OUT_FILE = ROOT / "data" / "processed" / "votes_clean.csv.gz"
LOG_FILE = ROOT / "data" / "processed" / "cleaning_log.csv"

COUNTING_CIRCLE = "zaehlkreis"
FIRST_NON_PLACE_ID = 9000  # Swiss-abroad and postal-vote units have ids from 9000 up
DECIDING_QUESTION = 6  # the FSO's code (vorlagenArtId) for a deciding question

table = pd.read_csv(IN_FILE, parse_dates=["vote_date"])
log = []


def record(step, data):
    """Note how many rows, proposals and units are left after a step."""
    log.append({"step": step, "rows": len(data),
                "proposals": data["proposal_id"].nunique(),
                "units": data["geo_id"].nunique()})


# 1. Remove what is not a municipality, or not a yes/no question --------------

record("Table from stage 1", table)
table = table[table["level"] != COUNTING_CIRCLE]
record("Drop Zurich and Winterthur counting circles", table)
table = table[table["geo_id"] < FIRST_NON_PLACE_ID]
record("Drop Swiss-abroad and postal-vote units", table)
table = table[table["proposal_type"] != DECIDING_QUESTION]
record("Drop deciding questions", table)

# 2. Check what is left ---------------------------------------------------------

counts = ["yes", "no", "eligible"]
assert table[counts].notna().all().all(), "some counts are missing"
assert (table["yes"] + table["no"] > 0).all(), "a municipality has no yes or no votes"
table[counts] = table[counts].astype(int)  # whole numbers, now that none is missing

# 3. Add the yes-shares ------------------------------------------------------------
# A yes-share is yes / (yes + no), as the FSO computes it. The FSO's "valid votes"
# column is not used: when an initiative and its counter-proposal share a ballot,
# it also counts ballots that left the question blank (8 March 2026).

table["votes"] = table["yes"] + table["no"]
table["yes_pct"] = 100 * table["yes"] / table["votes"]

# The true national result the projections are judged against: the yes votes of
# all municipalities kept, divided by all their yes and no votes.
totals = table.groupby("proposal_id")[["yes", "votes"]].transform("sum")
table["true_national_yes"] = 100 * totals["yes"] / totals["votes"]

# 4. Save -----------------------------------------------------------------------------

columns = ["vote_date", "proposal_id", "title_fr", "proposal_type", "accepted",
           "double_majority", "national_yes_pct", "true_national_yes",
           "canton_id", "canton", "geo_id", "name",
           "yes", "no", "votes", "eligible", "yes_pct"]
table[columns].to_csv(OUT_FILE, index=False)
pd.DataFrame(log).to_csv(LOG_FILE, index=False)

# 5. Report ---------------------------------------------------------------------------

print(pd.DataFrame(log).to_string(index=False))

proposals = table.drop_duplicates("proposal_id")
gap = (proposals["true_national_yes"] - proposals["national_yes_pct"]).abs()
print(f"\nTrue national yes-share vs the official figure (the gap is the Swiss-abroad "
      f"votes we dropped): median {gap.median():.2f} points, largest {gap.max():.2f}")

per_muni = table.groupby(["geo_id", "name"])["proposal_id"].nunique()
incomplete = per_muni[per_muni < len(proposals)].sort_values()
print(f"Municipalities present in every proposal: {len(per_muni) - len(incomplete)} "
      f"of {len(per_muni)}. The others, with the number of proposals they appear in:")
print(incomplete.to_string())

recent = table[table["vote_date"] >= pd.Timestamp("2010-01-01")]
per_proposal = recent.groupby("proposal_id")["geo_id"].nunique()
print(f"\nSince 2010: {recent['proposal_id'].nunique()} proposals, "
      f"{per_proposal.min()} to {per_proposal.max()} municipalities each")
print(f"Saved {OUT_FILE.relative_to(ROOT)} and {LOG_FILE.relative_to(ROOT)}")
