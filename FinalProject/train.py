# trains both models and saves them in one file
import joblib
import numpy as np
from lightgbm import LGBMClassifier
from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier

from config import *
from data_utils import load_data, make_features

train_df, test_df = load_data()

# id is just a row number. lots of rows are repeated, so drop them
# (only in training, I don't touch the test data)
data = train_df.drop(columns="id").drop_duplicates()

tr, val = train_test_split(data, test_size=0.2, stratify=data["attack_cat"],
                           random_state=RANDOM_STATE)

X_tr = make_features(tr)
X_val = make_features(val, X_tr.columns)

# first model: safe or attack
binary_model = XGBClassifier(**BINARY_PARAMS)
binary_model.fit(X_tr, tr["label"])

# 0.5 gave too many false alarms, so pick the threshold from
# the scores of the normal rows in val
val_proba = binary_model.predict_proba(X_val)[:, 1]
threshold = np.quantile(val_proba[val["label"] == 0], 1 - MAX_FALSE_ALARM)

# if train is much higher than val, the model is overfitting
# (here it is a bit higher: about 0.93 on train and 0.90 on val)
tr_proba = binary_model.predict_proba(X_tr)[:, 1]
print("threshold:", round(threshold, 3))
print("train F1:", round(f1_score(tr["label"], tr_proba >= threshold), 4))
print("val   F1:", round(f1_score(val["label"], val_proba >= threshold), 4))

# second model: only sees attacks, "Normal" is the first model's job
is_attack = tr["label"] == 1
type_model = LGBMClassifier(**TYPE_PARAMS)
type_model.fit(X_tr[is_attack], tr.loc[is_attack, "attack_cat"])

joblib.dump({"binary_model": binary_model, "type_model": type_model,
             "threshold": threshold, "columns": list(X_tr.columns)}, MODEL_FILE)
print("saved to", MODEL_FILE)
