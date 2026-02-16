import time
import requests

from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings

from knowledge_base import DOCUMENTS
from guardrails import contains_pii, allowed_by_policy


# ========================
# CONFIG
# ========================

ADMIN_API = "http://localhost:8001"
BOOKING_TIMEOUT = 60  # seconds


# ========================
# EMBEDDINGS + FAISS
# ========================

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

vectorstore = FAISS.from_texts(DOCUMENTS, embeddings)


# ========================
# RULE-BASED INTENTS
# ========================

def rule_based_answer(query: str) -> str | None:
    q = query.lower()

    if "ціна" in q or "вартість" in q:
        return "Вартість паркування становить 50 грн за годину."

    if "де" in q or "знаход" in q or "адрес" in q:
        return "Паркінг знаходиться за адресою: м. Київ, вул. Хрещатик, 1."

    if "годин" in q or "працює" in q:
        return "Паркінг працює щоденно з 08:00 до 22:00."

    return None


# ========================
# RAG ANSWER
# ========================

def rag_answer(query: str) -> str:
    results = vectorstore.similarity_search_with_score(query, k=3)

    if not results:
        return "Я не маю такої інформації."

    best_doc, score = results[0]

    # lower score = better similarity
    if score > 0.85:
        return "Я не впевнений, що маю точну інформацію з цього питання."

    return best_doc.page_content


# ========================
# ADMIN REST INTEGRATION
# ========================

def send_to_admin(reservation: dict) -> str:
    r = requests.post(
        f"{ADMIN_API}/reservations",
        json=reservation,
        timeout=5
    )
    r.raise_for_status()
    return r.json()["reservation_id"]


def wait_for_decision(reservation_id: str) -> str:
    start = time.time()

    while time.time() - start < BOOKING_TIMEOUT:
        r = requests.get(
            f"{ADMIN_API}/reservations/{reservation_id}",
            timeout=5
        )
        r.raise_for_status()

        status = r.json()["status"]

        if status in ["APPROVED", "REJECTED"]:
            return status

        time.sleep(5)

    return "TIMEOUT"


# ========================
# MAIN LOOP
# ========================

print("🤖 RAG Parking Bot (exit — для виходу)")

while True:
    query = input("\nYou: ").strip()

    if query.lower() == "exit":
        break

    # =================================================
    # BOOKING FLOW — FIRST (business logic priority)
    # =================================================

    if "забронювати" in query.lower():
        name = input("Імʼя: ").strip()
        car = input("Номер авто: ").strip()
        period = input("Період бронювання: ").strip()

        reservation = {
            "name": name,
            "car_number": car,
            "period": period
        }

        print("⏳ Надсилаю запит адміністратору...")

        try:
            reservation_id = send_to_admin(reservation)
        except Exception:
            print("⚠️ Не вдалося звʼязатися з адміністратором.")
            continue

        print("⏳ Очікуємо рішення адміністратора...")
        decision = wait_for_decision(reservation_id)

        if decision == "APPROVED":
            print("✅ Бронювання підтверджено адміністратором.")
        elif decision == "REJECTED":
            print("❌ Бронювання відхилено адміністратором.")
        else:
            print("⚠️ Адміністратор не відповів вчасно.")

        continue

    # =================================================
    # GUARDRAILS — AFTER booking
    # =================================================

    if contains_pii(query):
        print("❌ Заборонено вводити персональні дані.")
        continue

    if not allowed_by_policy(query):
        print("ℹ️ Я відповідаю лише на питання про паркінг.")
        continue

    # =================================================
    # INFORMATION FLOW (Rule-based → RAG)
    # =================================================

    answer = rule_based_answer(query)

    if answer:
        print("Bot:", answer)
    else:
        print("Bot:", rag_answer(query))
