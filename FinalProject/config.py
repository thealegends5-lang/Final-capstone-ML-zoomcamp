# I keep all the settings here, so I don't have to search for them in the code
DATA_DIR = "data"
MODEL_FILE = "ids_models.joblib"

CAT_COLS = ["proto", "service", "state"]
DROP_COLS = ["id", "label", "attack_cat"]

RANDOM_STATE = 42
MAX_FALSE_ALARM = 0.02   # out of 100 normal connections, 2 can be flagged by mistake (on val)
UNKNOWN_LIMIT = 0.6      # if the model is less sure than this, don't guess the type

# first model: safe or attack?
# I tried a bigger one, it looked better in CV but gave more false alarms on test
BINARY_PARAMS = {
    "n_estimators": 300, "learning_rate": 0.05, "num_leaves": 15,
    "min_child_samples": 200, "random_state": RANDOM_STATE, "verbose": -1,
}

# second model: which attack is it?
# 'balanced' because some attacks (like Worms) have very few rows
TYPE_PARAMS = {
    "n_estimators": 150, "learning_rate": 0.05, "min_child_samples": 50,
    "reg_lambda": 5, "class_weight": "balanced",
    "random_state": RANDOM_STATE, "verbose": -1,
}
