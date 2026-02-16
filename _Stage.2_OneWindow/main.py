'''
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

llm = ChatGoogleGenerativeAI(
    model="gemini-flash-latest",
    temperature=0.3,
)

while True:
    user_input = input("You: ")
    if user_input.lower() in ["exit", "quit"]:
        print("Bot: Bye!!!")
        break

    response = llm.invoke(user_input)
    print("Bot:", response.content)
'''
import re
from dotenv import load_dotenv

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings

from data import PARKING_DOCUMENTS
from admin_agent import send_to_admin

# --------------------
# INIT
# --------------------

load_dotenv()

llm = ChatGoogleGenerativeAI(
    model="gemini-flash-latest",
    temperature=0.2
)

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

vectorstore = FAISS.from_texts(
    texts=PARKING_DOCUMENTS,
    embedding=embeddings
)

# --------------------
# BOOKING STATE
# --------------------

booking_state = None
booking_data = {}

def start_booking():
    global booking_state, booking_data
    booking_state = "ASK_NAME"
    booking_data = {}
    return "Чудово! Як вас звати?"

def handle_booking_input(user_input: str) -> str:
    global booking_state, booking_data

    if booking_state == "ASK_NAME":
        booking_data["name"] = user_input
        booking_state = "ASK_CAR"
        return "Вкажіть номер автомобіля"

    if booking_state == "ASK_CAR":
        booking_data["car"] = user_input
        booking_state = "ASK_PERIOD"
        return "На який період ви хочете забронювати місце?"

    if booking_state == "ASK_PERIOD":
        booking_data["period"] = user_input
        booking_state = "CONFIRM"
        return (
            "Підтвердіть бронювання:\n"
            f"Імʼя: {booking_data['name']}\n"
            f"Авто: {booking_data['car']}\n"
            f"Період: {booking_data['period']}\n"
            "Напишіть 'так' або 'ні'"
        )

    if booking_state == "CONFIRM":
        if user_input.lower() == "так":
            reservation = booking_data.copy()
            booking_state = None
            
            print("Бот: ⏳ Запит передано адміністратору...")
            
            approved = send_to_admin(reservation)
            
            if approved:
                return "✅ Ваше бронювання ПІДТВЕРДЖЕНО адміністратором."
            else:
                return "❌ Ваше бронювання ВІДХИЛЕНО адміністратором."
            
    booking_state = None
    booking_data.clear()
    return "⚠️ Сталася помилка. Почнімо спочатку."

# --------------------
# PII GUARDRAILS
# --------------------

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

# --------------------
# CHAT LOOP
# --------------------

print("🤖 RAG Parking Bot (exit — для виходу)\n")

while True:
    user_input = input("Ти: ")

    if user_input.lower() == "exit":
        break

    # Guardrail: блокуємо PII поза бронюванням
    if booking_state is None and contains_pii(user_input):
        print(
            "Бот: ⚠️ З міркувань безпеки я не можу обробляти персональні дані. "
            "Будь ласка, не надсилайте конфіденційну інформацію."
        )
        continue

    # Активне бронювання
    if booking_state is not None:
        response = handle_booking_input(user_input)
        print("Бот:", response)
        continue

    # Тригер бронювання
    if "броню" in user_input.lower():
        print("Бот:", start_booking())
        continue

    # --------------------
    # RAG
    # --------------------

    docs = vectorstore.similarity_search(user_input, k=2)
    context = "\n".join(d.page_content for d in docs)

    prompt = f"""
Використовуй ТІЛЬКИ інформацію з контексту нижче.
Якщо відповіді немає — скажи "Я не маю такої інформації".

Контекст:
{context}

Питання:
{user_input}
"""

    answer = llm.invoke(prompt)
    print("Бот:", answer.content)
