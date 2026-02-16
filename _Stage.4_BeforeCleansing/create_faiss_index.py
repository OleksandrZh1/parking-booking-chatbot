from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document
import os

# 1️⃣ Parking knowledge base
docs = [
    Document(page_content="Паркінг знаходиться за адресою: м. Київ, вул. Хрещатик, 1."),
    Document(page_content="Ціна паркування: 50 грн за годину."),
    Document(page_content="Паркінг працює 24/7."),
    Document(page_content="Є відеоспостереження та охорона."),
    Document(page_content="Адреса перкінга: м. Київ, вул. Хрещатик, 1."),    
]

# 2️⃣ Embeddings
embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

# 3️⃣ Create FAISS index
vectorstore = FAISS.from_documents(docs, embeddings)

# 4️⃣ Save locally
os.makedirs("data", exist_ok=True)
vectorstore.save_local("data/faiss_index")

print("✅ FAISS index created successfully.")
