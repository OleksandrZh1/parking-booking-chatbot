import requests

API = "http://localhost:8001"

while True:
    r = requests.get(f"{API}/reservations")
    data = r.json()

    if not data:
        print("No reservations")
        continue

    for rid, info in data.items():
        print("\nID:", rid)
        print("Data:", info["data"])
        print("Status:", info["status"])

        if info["status"] == "PENDING":
            d = input("Approve (a) / Reject (r) / Skip (s): ")
            if d == "a":
                requests.post(f"{API}/reservations/{rid}/decision?decision=APPROVED")
            elif d == "r":
                requests.post(f"{API}/reservations/{rid}/decision?decision=REJECTED")
