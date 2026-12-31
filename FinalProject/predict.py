# check new connections:  python predict.py my_file.csv
import sys
import joblib
import numpy as np
import pandas as pd

from config import MODEL_FILE, UNKNOWN_LIMIT
from data_utils import make_features


def predict(df, saved):
    X = make_features(df, saved["columns"])
    proba = saved["binary_model"].predict_proba(X)[:, 1]
    is_attack = proba >= saved["threshold"]

    # start with everything normal, then fill in the attacks
    attack_type = np.full(len(X), "Normal", dtype=object)
    # lightgbm fails on an empty table, so check first
    if is_attack.any():
        type_model = saved["type_model"]
        type_proba = type_model.predict_proba(X[is_attack])
        best = type_model.classes_[type_proba.argmax(axis=1)]
        sure = type_proba.max(axis=1) >= UNKNOWN_LIMIT
        attack_type[is_attack] = np.where(sure, best, "Unknown attack")

    return pd.DataFrame({
        "result": np.where(is_attack, "Attack", "Safe"),
        "attack_type": attack_type,
        # careful: this is the model's score, not a real probability.
        # 70 can still be "Safe" because the threshold is higher
        "attack_score_percent": (proba.astype(float) * 100).round(1),
    }, index=df.index)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        file_path = "data/test.csv"
    elif len(sys.argv) == 2:
        file_path = sys.argv[1]
    else:
        print("usage: python predict.py [my_file.csv]")
        sys.exit(1)

    df = pd.read_csv(file_path, encoding="utf-8-sig")
    result = predict(df, joblib.load(MODEL_FILE))
    result.to_csv("predictions.csv", index=False)
    print(result.head(10))
    print("saved to predictions.csv")
