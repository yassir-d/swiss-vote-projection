"""
Stage 1 - Get the data.

Downloads the municipal results of every Swiss federal vote since 1981 from the
Federal Statistical Office (FSO) and saves them as one table.

    from:  the opendata.swiss catalogue (needs an internet connection)
    makes: data/raw/*.json                              one file per voting day
                                                        (about 370 MB, not in Git)
           data/processed/votes_municipal_long.csv.gz   one row per proposal and
                                                        reporting unit

Run from the project folder:   python code/01_get_data.py
Running time: about 5 minutes the first time. Files already downloaded are
skipped, so a second run takes seconds.

Origin (course requirement 6.6): written with the help of Claude (Anthropic), which was asked
for "a script that downloads every FSO federal-vote file listed on
opendata.swiss and turns it into one table of municipal results".
"""

import json
import time
from pathlib import Path

import pandas as pd
import requests

# 0. Settings -----------------------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]  # the project folder, one level above code/
RAW_DIR = ROOT / "data" / "raw"
OUT_FILE = ROOT / "data" / "processed" / "votes_municipal_long.csv.gz"

CATALOGUE = "https://ckan.opendata.swiss/api/3/action/package_show"
DATASET = "echtzeitdaten-am-abstimmungstag-zu-eidgenoessischen-abstimmungsvorlagen"
HEADERS = {"User-Agent": "UNIL student project (Advanced Data Analytics)"}

# 1. Ask the catalogue which files exist ---------------------------------------

reply = requests.get(CATALOGUE, params={"id": DATASET}, headers=HEADERS, timeout=60)
reply.raise_for_status()
resources = reply.json()["result"]["resources"]
files = [r for r in resources if "json" in (r.get("format") or "").lower()]
print(f"1. The catalogue lists {len(files)} JSON files.")

# 2. Download each file that is not on disk yet ---------------------------------

RAW_DIR.mkdir(parents=True, exist_ok=True)
failed = 0
for i, resource in enumerate(files, start=1):
    path = RAW_DIR / f"{resource['id']}.json"
    if path.exists():
        continue  # already downloaded in an earlier run
    url = resource.get("download_url") or resource["url"]
    print(f"   [{i}/{len(files)}] {url}")
    try:
        answer = requests.get(url, headers=HEADERS, timeout=120)
        answer.raise_for_status()
    except requests.RequestException as error:
        failed += 1
        print(f"   failed: {error}")
        continue
    path.write_bytes(answer.content)
    time.sleep(0.2)  # be gentle with the server
print(f"2. Downloads done ({failed} failed; if any did, run the script again).")

# 3. Read every file: one row per proposal and reporting unit -------------------

rows = []
for path in sorted(RAW_DIR.glob("*.json")):
    day = json.loads(path.read_text(encoding="utf-8-sig"))
    for proposal in day["schweiz"]["vorlagen"]:
        titles = {t["langKey"]: t["text"] for t in proposal["vorlagenTitel"]}
        for canton in proposal["kantone"]:
            units = [("gemeinde", u) for u in canton.get("gemeinden") or []]
            units += [("zaehlkreis", u) for u in canton.get("zaehlkreise") or []]
            for level, unit in units:
                result = unit.get("resultat") or {}
                rows.append({
                    "vote_date": day["abstimmtag"],
                    "proposal_id": proposal["vorlagenId"],
                    "title_fr": titles.get("fr"),
                    "proposal_type": proposal["vorlagenArtId"],
                    "accepted": proposal["vorlageAngenommen"],
                    "double_majority": proposal["doppeltesMehr"],
                    "national_yes_pct": proposal["resultat"]["jaStimmenInProzent"],
                    "canton_id": int(canton["geoLevelnummer"]),
                    "canton": canton["geoLevelname"],
                    "level": level,
                    "geo_id": int(unit["geoLevelnummer"]),
                    "name": unit["geoLevelname"],
                    "yes": result.get("jaStimmenAbsolut"),
                    "no": result.get("neinStimmenAbsolut"),
                    "valid": result.get("gueltigeStimmen"),
                    "eligible": result.get("anzahlStimmberechtigte"),
                })
print(f"3. Read {len(rows):,} rows.")

# 4. Turn the rows into a table, check it, save it ------------------------------

table = pd.DataFrame(rows)
table["vote_date"] = pd.to_datetime(table["vote_date"], format="%Y%m%d")
key = ["vote_date", "proposal_id", "level", "geo_id"]
assert not table.duplicated(key).any(), "a unit appears twice in the same proposal"
OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
table.to_csv(OUT_FILE, index=False)  # the .gz ending makes pandas compress the file
print(f"4. Saved {OUT_FILE.relative_to(ROOT)}")

# 5. Summary, and a check against the official national results -----------------

munis = table[table["level"] == "gemeinde"]
last_day = munis["vote_date"].max()
latest = munis[munis["vote_date"] == last_day]
since_2010 = munis[munis["vote_date"] >= pd.Timestamp("2010-01-01")]
print(f"\nVoting days: {munis['vote_date'].nunique()} "
      f"({munis['vote_date'].min():%d.%m.%Y} to {last_day:%d.%m.%Y})")
print(f"Proposals: {munis['proposal_id'].nunique()} "
      f"(since 2010: {since_2010['proposal_id'].nunique()})")
print(f"Reporting units in the latest vote: {latest['geo_id'].nunique()}")

# The FSO's yes-share is yes / (yes + no). "valid" can be larger when the ballot
# holds an initiative and its counter-proposal, because voters may leave one blank.
per_proposal = munis.groupby("proposal_id").agg(
    yes=("yes", "sum"), no=("no", "sum"), official=("national_yes_pct", "first"))
rebuilt = 100 * per_proposal["yes"] / (per_proposal["yes"] + per_proposal["no"])
gap = (rebuilt - per_proposal["official"]).abs()
print(f"Check, national yes-share rebuilt from the units vs the official figure: "
      f"median gap {gap.median():.2f} points, largest {gap.max():.2f}")

print(f"\nLatest voting day ({last_day:%d.%m.%Y}):")
for _, p in latest.drop_duplicates("proposal_id").iterrows():
    print(f"  {p['national_yes_pct']:.2f}% yes   {p['title_fr']}")
