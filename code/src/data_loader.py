import pandas as pd
import os

# Base directory = the hackerrank\ folder (one level above code\)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATASET_DIR = os.path.join(BASE_DIR, "dataset")


def load_claims(path=None):
    if path is None:
        path = os.path.join(DATASET_DIR, "claims.csv")
    # If path is relative (e.g. "dataset/claims.csv"), resolve from BASE_DIR
    if not os.path.isabs(path):
        path = os.path.join(BASE_DIR, path)
    return pd.read_csv(path)


def load_sample_claims(path=None):
    if path is None:
        path = os.path.join(DATASET_DIR, "sample_claims.csv")
    if not os.path.isabs(path):
        path = os.path.join(BASE_DIR, path)
    return pd.read_csv(path)



def get_image_paths(row, base=None):
    if base is None:
        base = DATASET_DIR

    paths = row["image_paths"].split(";")
    return [os.path.join(base, p.strip().replace("images/", "images/")) for p in paths]

def get_image_ids(row):
    paths = row["image_paths"].split(";")
    return [os.path.splitext(os.path.basename(p.strip()))[0] for p in paths]


def detect_user_risk(df):
    """Returns a set of user_ids that appear more than once in the dataframe."""
    counts = df["user_id"].value_counts()
    return set(counts[counts > 1].index)
