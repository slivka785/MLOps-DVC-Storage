import joblib

model = joblib.load("models/phishing_pipeline.joblib")

text = (
    "Срочно! Ваш банковский аккаунт заблокирован. "
    "Подтвердите пароль прямо сейчас: "
    "https://account-review.example/verify"
)

vectorizer = next(
    step for step in model.named_steps.values()
    if hasattr(step, "vocabulary_")
)

features = vectorizer.transform([text])
probability = model.predict_proba([text])[0][1]

print("=== NEW PHISHING DIAGNOSTIC ===")
print("Recognized features:", features.nnz)
print("Vocabulary size:", len(vectorizer.vocabulary_))
print("Phishing probability:", round(float(probability), 6))
print("Decision threshold:", 0.5)

print("\n=== RECOGNIZED WORDS ===")

names = vectorizer.get_feature_names_out()

for index in features.indices:
    print(names[index])

print("\n=== DIAGNOSTIC COMPLETE ===")
