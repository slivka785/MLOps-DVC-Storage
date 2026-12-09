import csv
import json
import urllib.request

with open("data/messages.csv", encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

phishing = [r for r in rows if str(r["label"]) == "1"][:5]

print("=== API PHISHING VERIFICATION ===")

for row in phishing:
    payload = {
        "id": row["id"],
        "text": row["text"]
    }

    request = urllib.request.Request(
        "http://localhost:8000/predict",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request) as response:
        result = json.loads(response.read().decode("utf-8"))

    print("\nID:", row["id"])
    print("EXPECTED: PHISHING")
    print("PREDICTED:", result["class_name"])
    print("PROBABILITY:", result["phishing_probability"])
    print("THRESHOLD:", result["decision_threshold"])

print("\n=== VERIFICATION COMPLETE ===")
