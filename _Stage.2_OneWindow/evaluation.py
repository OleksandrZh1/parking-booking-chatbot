import time
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from data import PARKING_DOCUMENTS

# --------------------
# INIT
# --------------------

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

vectorstore = FAISS.from_texts(
    texts=PARKING_DOCUMENTS,
    embedding=embeddings
)

# --------------------
# TEST DATA
# --------------------

test_cases = [
    {
        "question": "Яка ціна за годину?",
        "keywords": ["грн", "ціна", "вартість"]
    },
    {
        "question": "До котрої години працює паркінг?",
        "keywords": ["працює", "годин", "від", "до"]
    },
    {
        "question": "Де знаходиться паркінг?",
        "keywords": ["знаход", "адрес"]
    },
    {
        "question": "Як забронювати місце?",
        "keywords": ["заброн", "броню"]
    },
]


K = 2

# --------------------
# METRICS
# --------------------

def evaluate():
    recall_hits = 0
    precision_hits = 0
    total_latency = 0

    for case in test_cases:
        start = time.time()

        docs = vectorstore.similarity_search(case["question"], k=K)

        latency = time.time() - start
        total_latency += latency

        contents = [d.page_content for d in docs]

        hit = any(
            any(keyword.lower() in content.lower() for keyword in case["keywords"])
            for content in contents
        )


        if hit:
            recall_hits += 1
            precision_hits += 1  # simplified for MVP

        print(f"\nQ: {case['question']}")
        print(f"Latency: {latency:.3f}s")
        print(f"Hit: {hit}")

    recall = recall_hits / len(test_cases)
    precision = precision_hits / (len(test_cases) * K)
    avg_latency = total_latency / len(test_cases)

    print("\n--- RESULTS ---")
    print(f"Recall@{K}: {recall:.2f}")
    print(f"Precision@{K}: {precision:.2f}")
    print(f"Avg latency: {avg_latency:.3f}s")

if __name__ == "__main__":
    evaluate()
