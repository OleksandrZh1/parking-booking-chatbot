\# Parking Booking Chatbot — Stage 1 Report



\## Overview

This project implements an intelligent chatbot for parking information retrieval and booking.

Stage 1 focuses on building a Retrieval-Augmented Generation (RAG) system with basic booking

interaction and data protection mechanisms.



\## Architecture

\- Language: Python 3.10

\- LLM: Google Gemini (gemini-flash-latest)

\- Embeddings: sentence-transformers/all-MiniLM-L6-v2

\- Vector Database: FAISS

\- Frameworks: LangChain



Static parking information is stored in a vector database and retrieved using semantic search.

Dynamic interaction (booking flow) is handled via a state-based dialog.



\## Implemented Features

\- RAG-based question answering

\- FAISS vector storage

\- Interactive booking flow (name, car number, booking period)

\- PII guardrails using regex-based detection

\- Human-in-the-loop ready booking confirmation



\## Evaluation

The RAG system was evaluated using a small set of test questions.



Metrics:

\- Recall@2: 1.00

\- Precision@2: 0.50

\- Average retrieval latency: ~0.07 seconds



Evaluation confirms that the system retrieves relevant documents accurately

with low response latency.



\## Limitations

\- Booking data is not persisted

\- Rule-based PII detection

\- Manual test dataset



\## Next Steps

\- Persistent storage for bookings

\- LangGraph-based dialog management

\- Advanced PII detection

\- Administrator confirmation workflow



