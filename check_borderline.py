import requests

text = (
    "Срочно! Ваш банковский аккаунт заблокирован. "
    "Подтвердите пароль прямо сейчас: "
    "https://account-review.example/verify"
)

response = requests.post(
    "http://localhost:8000/predict",
    json={
        "id": "borderline_phishing",
        "text": text
    },
    timeout=10
)

response.raise_for_status()
result = response.json()

print("=== BORDERLINE PHISHING API TEST ===")
print("Class:", result["class_name"])
print("Phishing probability:", result["phishing_probability"])
print("Threshold:", result["decision_threshold"])
print("Latency:", result["latency_ms"], "ms")
