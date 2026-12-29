# train and predict both need these, so I put them here
import os
import pandas as pd
from config import DATA_DIR, CAT_COLS, DROP_COLS


def load_data():
    first = pd.read_csv(os.path.join(DATA_DIR, "train.csv"), encoding="utf-8-sig")
    second = pd.read_csv(os.path.join(DATA_DIR, "test.csv"), encoding="utf-8-sig")
    # careful: the names are swapped on the source site!
    # so I just take the bigger file for training
    if len(first) > len(second):
        return first, second
    return second, first


def make_features(df, columns=None):
    # new files may not have label or attack_cat, that is fine
    X = df.drop(columns=DROP_COLS, errors="ignore")
    X = pd.get_dummies(X, columns=CAT_COLS)
    if columns is not None:
        # the model needs the same columns in the same order as training.
        # a proto it never saw is dropped, a missing one becomes 0
        X = X.reindex(columns=columns, fill_value=0)
    return X
