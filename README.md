# Projecting Swiss vote results from the first municipalities to report

Ali Yassir Dhina · Advanced Data Analytics, HEC Lausanne, autumn 2026

On a federal voting Sunday, small municipalities finish counting first. This project tests how accurately the national result can be projected from them, using past votes to learn which municipalities vote alike.

## Paper and recording

- Paper: [PDF](Advanced_Data_analytics_Swiss_votes_Ali_Yassir_Dhina.pdf)
- Recording (16 minutes): [video](Project_presentation_Ali_Yassir_Dhina.mp4)

Running times were measured on a laptop (M4 Pro).

## Install

    pip install -r requirements.txt

## Run, in this order

From the project folder:

| Stage | Command | What it makes | Time |
|---|---|---|---|
| 1. Get the data | `python code/01_get_data.py` | `data/raw/` (the vote files, about 370 MB, not in Git) and `data/processed/votes_municipal_long.csv.gz` | about 5 min the first time |
| 2. Clean the data | `python code/02_clean_data.py` | `data/processed/votes_clean.csv.gz` and `data/processed/cleaning_log.csv` | about 15 s |
| 3. Structure of past votes | open `code/03_pca.ipynb`, click Run All | `figures/pca_variance.png`, `figures/pca_map.png` | about 10 s |
| 4. Projections | open `code/04_projection.ipynb`, click Run All | `data/processed/projection.csv`, `projections_robustness.csv`, `projections_validation.csv` | about 25 min |
| 5. Figures and tables | open `code/05_results.ipynb`, click Run All | three figures in `figures/`, five LaTeX tables in `tables/` | about 10 s |


## Data

Swiss Federal Statistical Office (FSO), real-time results of federal popular votes, on opendata.swiss:
https://opendata.swiss/en/dataset/echtzeitdaten-am-abstimmungstag-zu-eidgenoessischen-abstimmungsvorlagen

One JSON file per voting day since 14 June 1981, with past results matched to today's municipalities. The processed table is in this repository. The raw files are not (too large), but `code/01_get_data.py` downloads them again.

Terms of use (opendata.swiss): open use; commercial use requires the FSO's permission. This is non-commercial coursework, and the source is cited above.


