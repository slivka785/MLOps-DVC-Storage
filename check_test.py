import json
import joblib
import pandas as pd
import yaml
from sklearn.metrics import classification_report, confusion_matrix

from src.train import validate_dataset, grouped_splits

cfg = yaml.safe_load(open("params.yaml", encoding="utf-8"))["model"]

df, y, groups = validate_dataset(
    pd.read_csv("data/messages.csv"),
    cfg
)

train_idx, val_idx, test_idx = grouped_splits(
    y, groups, cfg["random_state"]
)

model = joblib.load("models/phishing_pipeline.joblib")

with open("models/decision_threshold.json", encoding="utf-8") as f:
    threshold = json.load(f)["threshold"]

test_df = df.iloc[test_idx]
y_true = y.iloc[test_idx].to_numpy()

probabilities = model.predict_proba(
    test_df["text"].astype(str)
)[:, 1]

predictions = (probabilities >= threshold).astype(int)

print("\n=== INDEPENDENT TEST RESULTS ===")
print("Test messages:", len(test_idx))
print("Threshold:", threshold)

print("\n=== CLASSIFICATION REPORT ===")
print(classification_report(
    y_true,
    predictions,
    target_names=["LEGITIMATE", "PHISHING"],
    zero_division=0
))

print("=== CONFUSION MATRIX ===")
print(confusion_matrix(y_true, predictions))

print("\n=== MISCLASSIFIED MESSAGES ===")
errors = test_df.iloc[(predictions != y_true).nonzero()[0]]

if len(errors) == 0:
    print("No classification errors!")
else:
    for _, row in errors.iterrows():
        print("ID:", row["id"])
        print("TRUE LABEL:", row["label"])
        print("TEXT:", row["text"][:150])
        print("---")

print("\n=== TEST COMPLETE ===")


