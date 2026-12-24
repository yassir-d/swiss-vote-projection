"""
Functions used by several stages (course requirement 4.9).

Origin (requirement 6.6): written with the help of claude, which was asked for
"functions that load the clean votes and turn past votes into PCA features".
"""

from pathlib import Path

import pandas as pd 
from sklearn.decomposition import PCA 

ROOT = Path(__file__).resolve().parents[1]


def load_votes():
    """The clean table from stage 2: one row per proposal and municipality."""
    return pd.read_csv(ROOT / "data" / "processed" / "votes_clean.csv.gz",
                        parse_dates=["vote_date"])
    
def vote_matrix(votes, municipalities):    
    """One row per municipality, one column per proposal, yes-shares inside.

    municipalities: each municipality's canton, indexed by geo_id. A municipality
    with no result for a proposal gets its canton's average yes-share for it.
    """
    matrix = votes.pivot(index="geo_id", columns="proposal_id", values="yes_pct")
    matrix = matrix.reindex(municipalities.index)
    canton_average = matrix.groupby(municipalities).transform("mean")
    return matrix.fillna(canton_average)

def pca_scores(matrix, n_components):
    """Fit a PCA on the matrix. Return each municipality's scores and the PCA."""
    pca = PCA(n_components=n_components, svd_solver="full")  # exact, same result every run
    scores = pca.fit_transform(matrix)
    names = [f"PC{i + 1}"for i in range(pca.n_components_)]
    return pd.DataFrame(scores, index=matrix.index, columns=names), pca
