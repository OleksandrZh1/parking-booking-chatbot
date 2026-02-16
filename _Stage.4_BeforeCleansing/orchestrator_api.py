import os
import re
import time
import uuid
import logging
import requests
from datetime import datetime

from typing import TypedDict, Optional
from fastapi import FastAPI
from pydantic import BaseModel
from dotenv import load_dotenv

from langgraph.graph import StateGraph, END

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings


# =====================================================
# INIT
# =====================================================

load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
if not GOOGLE_API_KEY:
    raise ValueError("GOOGLE_API_KEY not found in .env")

# =====================================================
# LOGGING
# =====================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# =====================================================
# CONFIG
# =====================================================

ADMIN_API_URL = "http://localhost:8001"
MCP_URL = "http://localhost:8002/store"

FAISS_PATH = "data/faiss_index"
SIMILARITY_THRESHOLD = 0.80
ADMIN_TIMEOUT = 60


# =====================================================
# LLM
# =====================================================

llm = ChatGoogleGenerativeAI(
    model="gemini-flash-latest",
    temperature=0.2,
    max_output_tokens=200 #for improving performance
)

# =====================================================
# EMBEDDINGS + FAISS
# =====================================================

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

vectorstore = FAISS.load_local(
    FAISS_PATH,
    embeddings,
    allow_dangerous_deserialization=True
)

# =====================================================
# STATE
# =====================================================

class BookingState(TypedDict):
    user_input: str
    intent: Optional[str]
    booking_data: Optional[dict]
    reservation_id: Optional[str]
    admin_status: Optional[str]
    final_response: Optional[str]

# =====================================================
# REQUEST MODEL
# =====================================================

class ChatRequest(BaseModel):
    message: str
    name: Optional[str] = None
    car_number: Optional[str] = None
    period: Optional[str] = None

# =====================================================
# GUARDRAILS
# =====================================================

PII_PATTERNS = {
    "phone": r"\b(\+?\d{10,13})\b",
    "email": r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+",
    "card": r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b"
}

def contains_pii(text: str) -> bool:
    for pattern in PII_PATTERNS.values():
        if re.search(pattern, text):
            return True
    return False


def guardrails_node(state: BookingState) -> BookingState:
    if contains_pii(state["user_input"]):
        state["intent"] = "blocked"
        state["final_response"] = (
            "⚠️ З міркувань безпеки персональні дані заборонені."
        )
    return state

# =====================================================
# RAG NODE
# =====================================================

def rag_node(state: BookingState) -> BookingState:
    query = state["user_input"].lower()

    # Booking intent detection
    if "брон" in query:
        state["intent"] = "booking"
        return state

    docs = vectorstore.similarity_search_with_score(query, k=2)

    if not docs:
        state["intent"] = "info"
        state["final_response"] = "Я відповідаю лише на питання про паркінг."
        return state

    best_score = docs[0][1]

    logging.info(f"Query: {query}")
    logging.info(f"Best similarity score: {best_score}")

    if best_score > SIMILARITY_THRESHOLD:
        state["intent"] = "info"
        state["final_response"] = "Я відповідаю лише на питання про паркінг."
        return state

    context = "\n".join(doc.page_content for doc, _ in docs)

    prompt = f"""
Використовуй ТІЛЬКИ інформацію з контексту нижче.
Якщо відповіді немає — скажи "Я не маю такої інформації".

Контекст:
{context}

Питання:
{query}
"""

    try:
        response = llm.invoke(prompt)

        content = response.content

        if isinstance(content, str):
            state["final_response"] = content.strip()

        elif isinstance(content, list):
            text_parts = []
            for part in content:
                if isinstance(part, dict):
                    if "text" in part:
                        text_parts.append(part["text"])
                elif isinstance(part, str):
                    text_parts.append(part)

            state["final_response"] = "".join(text_parts).strip()

        else:
            state["final_response"] = str(content).strip()
    except Exception as e:
        logging.error(f"LLM error: {e}")
        state["final_response"] = "Помилка генерації відповіді."

    state["intent"] = "info"
    return state


# =====================================================
# BOOKING NODE
# =====================================================

def booking_node(state: BookingState) -> BookingState:
    data = state["booking_data"]

    if not data:
        state["final_response"] = "Будь ласка, надайте всі дані для бронювання."
        return state

    reservation_id = str(uuid.uuid4())

    try:
        requests.post(
            f"{ADMIN_API_URL}/reservations",
            json={
                "reservation_id": reservation_id,
                **data
            },
            timeout=5
        )
    except Exception as e:
        state["final_response"] = f"Admin API error: {e}"
        return state

    state["reservation_id"] = reservation_id
    state["final_response"] = (
        f"Бронювання створено. ID: {reservation_id}. "
        "Очікуємо підтвердження адміністратора."
    )

    return state


# =====================================================
# ADMIN NODE
# =====================================================

def admin_node(state: BookingState) -> BookingState:
    reservation_id = state["reservation_id"]
    start = time.time()

    while time.time() - start < ADMIN_TIMEOUT:
        try:
            r = requests.get(
                f"{ADMIN_API_URL}/reservations/{reservation_id}",
                timeout=5
            )

            status = r.json().get("status")

            if status == "APPROVED":
                state["admin_status"] = "APPROVED"
                return state

            if status == "REJECTED":
                state["admin_status"] = "REJECTED"
                state["final_response"] = "❌ Бронювання відхилено."
                return state

        except Exception as e:
            logging.error(f"Admin polling error: {e}")

        time.sleep(3)

    state["admin_status"] = "TIMEOUT"
    state["final_response"] = "⏳ Час очікування рішення адміністратора вичерпано."
    return state


# =====================================================
# MCP NODE
# =====================================================

def mcp_node(state: BookingState) -> BookingState:
    if state.get("admin_status") != "APPROVED":
        return state

    payload = {
        "name": state["booking_data"]["name"],
        "car_number": state["booking_data"]["car_number"],
        "period": state["booking_data"]["period"],
        "approval_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    try:
        response = requests.post(
            MCP_URL,
            json=payload,
            headers={"X-API-KEY": "mcp-secret-key"},
            timeout=5
        )

        if response.status_code != 200:
            state["final_response"] = f"MCP error: {response.text}"
            return state

        state["final_response"] = "✅ Бронювання підтверджено та збережено."

    except Exception as e:
        state["final_response"] = f"MCP connection error: {e}"

    return state


# =====================================================
# ROUTING
# =====================================================

def route_after_guardrails(state):
    if state.get("intent") == "blocked":
        return END
    return "rag"


def route_after_rag(state):
    if state.get("intent") == "booking":
        return "booking"
    return END


def route_after_admin(state):
    if state.get("admin_status") == "APPROVED":
        return "mcp"
    return END


# =====================================================
# BUILD GRAPH
# =====================================================

builder = StateGraph(BookingState)

builder.add_node("guardrails", guardrails_node)
builder.add_node("rag", rag_node)
builder.add_node("booking", booking_node)
builder.add_node("admin", admin_node)
builder.add_node("mcp", mcp_node)

builder.set_entry_point("guardrails")

builder.add_conditional_edges("guardrails", route_after_guardrails)
builder.add_conditional_edges("rag", route_after_rag)
builder.add_edge("booking", "admin")
builder.add_conditional_edges("admin", route_after_admin)
builder.add_edge("mcp", END)

graph = builder.compile()

# =====================================================
# FASTAPI
# =====================================================

app = FastAPI(title="Parking Bot - Stage 4 Orchestrator")


@app.post("/chat")
def chat(request: ChatRequest):

    state: BookingState = {
        "user_input": request.message,
        "intent": None,
        "booking_data": None,
        "reservation_id": None,
        "admin_status": None,
        "final_response": None
    }

    if request.name:
        state["booking_data"] = {
            "name": request.name,
            "car_number": request.car_number,
            "period": request.period
        }

    result = graph.invoke(state)

    return {
        "response": result.get("final_response"),
        "reservation_id": result.get("reservation_id"),
        "admin_status": result.get("admin_status")
    }
