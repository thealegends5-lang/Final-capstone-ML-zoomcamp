# how good are we on the test data?
# try not to tune anything from these numbers, or they stop being honest
import joblib
import matplotlib.pyplot as plt
from sklearn.metrics import classification_report, ConfusionMatrixDisplay

from config import MODEL_FILE
from data_utils import load_data
from predict import predict

_, test_df = load_data()
result = predict(test_df, joblib.load(MODEL_FILE))

y = test_df["label"]
pred = (result["result"] == "Attack").astype(int)
print(classification_report(y, pred, target_names=["Normal", "Attack"], digits=4))
print("false alarm rate:", round(pred[y == 0].mean(), 4))
print("recall          :", round(pred[y == 1].mean(), 4))

# only look at the rows where the model actually gave a type
named = ~result["attack_type"].isin(["Normal", "Unknown attack"])
correct = result.loc[named, "attack_type"] == test_df.loc[named, "attack_cat"]
print("named attacks:", named.sum())
print("correct type :", round(correct.mean(), 4))
print("unknown type :", (result["attack_type"] == "Unknown attack").sum())

ConfusionMatrixDisplay.from_predictions(y, pred, display_labels=["Normal", "Attack"])
plt.savefig("confusion_matrix.png")
print("saved confusion_matrix.png")
