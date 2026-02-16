from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END
import requests
import uuid
import time


# =========================
# CONFIG
# =========================

ADMIN_API_URL = "http://localhost:8001"
MCP_URL = "http://localhost:8002/store"


# =========================
# STATE DEFINITION
# =========================

class BookingState(TypedDict):
    user_input: str
    intent: str
    rag_response: Optional[str]
    booking_data: Optional[dict]
    reservation_id: Optional[str]
    admin_status: Optional[str]
    mcp_status: Optional[str]
    final_response: Optional[str]


# =========================
# NODE 1 — INTENT + RAG
# =========================

def rag_node(state: BookingState) -> BookingState:
    user_input = state["user_input"].lower()

    # Простий intent detection
    if "брон" in user_input:
        state["intent"] = "booking"
        return state

    # Імітація RAG відповіді
    if "адрес" in user_input:
        state["rag_response"] = "Паркінг знаходиться: м. Київ, вул. Хрещатик, 1."
    elif "ціна" in user_input:
        state["rag_response"] = "Ціна: 50 грн/год."
    else:
        state["rag_response"] = "Я відповідаю лише на питання про паркінг."

    state["intent"] = "info"
    state["final_response"] = state["rag_response"]
    return state


# =========================
# NODE 2 — BOOKING
# =========================

def booking_node(state: BookingState) -> BookingState:
    print("\n📋 Введіть дані для бронювання:")

    name = input("Імʼя: ")
    car_number = input("Номер авто: ")
    period = input("Період: ")

    reservation_id = str(uuid.uuid4())

    payload = {
        "name": name,
        "car_number": car_number,
        "period": period
    }

    try:
        r = requests.post(
            f"{ADMIN_API_URL}/reservations",
            json=payload,
            timeout=5
        )
        r.raise_for_status()
    except Exception as e:
        state["final_response"] = f"Помилка створення бронювання: {e}"
        return state

    state["reservation_id"] = reservation_id
    state["booking_data"] = payload
    state["final_response"] = (
        f"Бронювання створено. ID: {reservation_id}\n"
        f"Очікуємо підтвердження адміністратора..."
    )

    return state


# =========================
# NODE 3 — ADMIN APPROVAL POLLING
# =========================

def admin_node(state: BookingState) -> BookingState:
    reservation_id = state["reservation_id"]

    print("\n⏳ Очікуємо рішення адміністратора...")

    timeout = 60  # секунд
    start_time = time.time()

    while time.time() - start_time < timeout:
        try:
            r = requests.get(
                f"{ADMIN_API_URL}/reservations/{reservation_id}",
                timeout=5
            )
            data = r.json()

            if data.get("status") == "APPROVED":
                state["admin_status"] = "APPROVED"
                return state

            if data.get("status") == "REJECTED":
                state["admin_status"] = "REJECTED"
                state["final_response"] = "Бронювання відхилено адміністратором."
                return state

        except Exception:
            pass

        time.sleep(3)

    state["admin_status"] = "TIMEOUT"
    state["final_response"] = "Час очікування рішення адміністратора вичерпано."
    return state


# =========================
# NODE 4 — MCP WRITE
# =========================

def mcp_node(state: BookingState) -> BookingState:
    if state["admin_status"] != "APPROVED":
        return state

    payload = {
        "name": state["booking_data"]["name"],
        "car_number": state["booking_data"]["car_number"],
        "period": state["booking_data"]["period"],
        "status": "APPROVED"
    }

    try:
        r = requests.post(
            MCP_URL,
            json=payload,
            headers={"X-API-KEY": "mcp-secret-key"},
            timeout=5
        )
        r.raise_for_status()
        state["mcp_status"] = "STORED"
        state["final_response"] = "Бронювання підтверджено та збережено."
    except Exception as e:
        state["mcp_status"] = "ERROR"
        state["final_response"] = f"Помилка запису в MCP: {e}"

    return state


# =========================
# ROUTING LOGIC
# =========================

def route_after_rag(state: BookingState):
    if state["intent"] == "booking":
        return "booking"
    return END


def route_after_admin(state: BookingState):
    if state["admin_status"] == "APPROVED":
        return "mcp"
    return END


# =========================
# BUILD GRAPH
# =========================

builder = StateGraph(BookingState)

builder.add_node("rag", rag_node)
builder.add_node("booking", booking_node)
builder.add_node("admin", admin_node)
builder.add_node("mcp", mcp_node)

builder.set_entry_point("rag")

builder.add_conditional_edges("rag", route_after_rag)
builder.add_edge("booking", "admin")
builder.add_conditional_edges("admin", route_after_admin)
builder.add_edge("mcp", END)

graph = builder.compile()


# =========================
# RUN LOOP
# =========================

if __name__ == "__main__":
    print("🤖 Parking System (LangGraph Orchestrated)")
    print("Type 'exit' to quit.\n")

    while True:
        user_input = input("You: ")

        if user_input.lower() == "exit":
            break

        state = {
            "user_input": user_input,
            "intent": "",
            "rag_response": None,
            "booking_data": None,
            "reservation_id": None,
            "admin_status": None,
            "mcp_status": None,
            "final_response": None
        }

        result = graph.invoke(state)

        if result.get("final_response"):
            print("Bot:", result["final_response"])
