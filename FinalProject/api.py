# small web service around predict.py
# run it with:  uvicorn api:app --reload
import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException

from config import MODEL_FILE, CAT_COLS
from predict import predict

app = FastAPI(title="Intrusion detection")

# load the models once when the server starts, not on every request
# (run train.py first, or this file won't exist)
saved = joblib.load(MODEL_FILE)

# every column that is not made by get_dummies is a number
prefixes = tuple(col + "_" for col in CAT_COLS)
NUM_COLS = [c for c in saved["columns"] if not c.startswith(prefixes)]


@app.get("/")
def home():
    return {"status": "ok"}


@app.post("/predict")
def predict_connections(connections: list[dict]):
    if not connections:
        raise HTTPException(400, "send at least one connection")

    # without this check a missing column turns into 0 and we'd answer anyway
    for i, row in enumerate(connections):
        missing = [c for c in CAT_COLS + NUM_COLS if c not in row]
        if missing:
            raise HTTPException(400, f"row {i} is missing: {missing}")

    df = pd.DataFrame(connections)
    try:
        df[NUM_COLS] = df[NUM_COLS].apply(pd.to_numeric)
    except (ValueError, TypeError):
        raise HTTPException(400, "some number columns have text in them")

    return predict(df, saved).to_dict(orient="records")
