import joblib
import pandas as pd

model = joblib.load("models/phishing_pipeline.joblib")
df = pd.read_csv("data/messages.csv")

vectorizer = next(
    step for step in model.named_steps.values()
    if hasattr(step, "vocabulary_")
)

print("VOCABULARY:", len(vectorizer.vocabulary_))

for label, name in [("0", "LEGITIMATE"), ("1", "PHISHING")]:
    part = df[df["label"].astype(str) == label]

    print("\n===", name, "===")

    for _, row in part.head(5).iterrows():
        text = str(row["text"])
        features = vectorizer.transform([text])
        probability = model.predict_proba([text])[0][1]

        print("\nID:", row["id"])
        print("FEATURES:", features.nnz)
        print("PHISHING PROBABILITY:", round(float(probability), 6))
        print("TEXT:", ascii(text[:120]))

print("\n=== DIAGNOSTIC COMPLETE ===")
