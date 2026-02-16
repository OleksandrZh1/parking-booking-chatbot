import re

PII_PATTERNS = [
    r"\b\d{10}\b",              # phone
    r"\b\d{16}\b",              # card
    r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}"  # email
]

ALLOWED_TOPICS = [
    "паркінг",
    "адрес",
    "де",
    "знаход",
    "локац",
    "ціна",
    "варт",
    "годин",
    "працює",
    "броню"
]



def contains_pii(text: str) -> bool:
    for pattern in PII_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return True
    return False


def allowed_by_policy(text: str) -> bool:
    return any(topic in text.lower() for topic in ALLOWED_TOPICS)
