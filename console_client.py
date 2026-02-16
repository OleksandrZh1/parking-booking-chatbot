# uvicorn mcp_server:app --port 8002 --reload
# uvicorn admin_api:app --port 8001 --reload
# uvicorn orchestrator_api:app --port 8000 --reload
# console_client.py
# http://localhost:8001/docs




import requests

API_URL = "http://localhost:8000/chat"

print("🤖 Console Demo Client")
print("Type 'exit' to quit.\n")

while True:
    msg = input("You: ")

    if msg.lower() == "exit":
        break

    payload = {"message": msg}

    if "брон" in msg.lower():
        payload["name"] = input("Імʼя: ")
        payload["car_number"] = input("Номер авто: ")
        payload["period"] = input("Період: ")

    r = requests.post(API_URL, json=payload)
    print("Bot:", r.json()["response"])
