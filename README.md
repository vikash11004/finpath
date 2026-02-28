# 🏦 FinPath AI

**Regulatory-Aware Financial Navigation System with RAG-Powered Chatbot**

FinPath AI simplifies complex banking and financial processes into clear, structured, step-by-step guidance. It is powered by a Retrieval-Augmented Generation (RAG) pipeline using FAISS vector search and Llama 3 via Groq.

---

## Features

- **RAG Pipeline** — Retrieves relevant knowledge chunks from locally stored financial process documents using FAISS + Sentence Transformers.
- **Structured Responses** — Every answer follows a consistent format: Overview, Step-by-Step Process, Required Documents, Eligibility, Timeline, and Common Mistakes.
- **Context-Grounded** — Responses are based ONLY on the retrieved knowledge base. No hallucination.
- **Streaming Chat** — Real-time token streaming for a responsive chat experience.
- **Product-Aware** — Users select a financial product (Savings Account, Personal Loan, KYC) to scope their queries.
- **Profile-Aware** — Supports Salaried, Self-Employed, and Student user profiles.
- **Suggested Actions** — Quick-action buttons for common follow-up queries.

---

## Tech Stack

| Component         | Technology                              |
| ----------------- | --------------------------------------- |
| Frontend          | Streamlit                               |
| Vector Database   | FAISS (faiss-cpu)                       |
| Embeddings        | sentence-transformers/all-MiniLM-L6-v2  |
| LLM               | Llama 3 70B (via Groq API)              |
| Framework         | LangChain                               |
| Language          | Python 3.10+                            |

---

## Project Structure

```
finpath_ai/
├── app.py                 # Streamlit frontend
├── rag_pipeline.py        # RAG: load, chunk, embed, index, retrieve
├── llm_service.py         # LLM service layer (Groq API + system prompt)
├── data/
│   ├── savings_account.txt
│   ├── personal_loan.txt
│   └── kyc.txt
├── faiss_index/           # Auto-generated FAISS index files
├── .env                   # API key configuration
├── requirements.txt
└── README.md
```

---

## Quick Start

### 1. Clone & Navigate

```bash
cd finpath_ai
```

### 2. Create Virtual Environment (Recommended)

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API Key

Get a **free** Groq API key from [https://console.groq.com](https://console.groq.com).

Edit the `.env` file:

```env
GROQ_API_KEY=gsk_your_actual_key_here
```

### 5. Run the Application

```bash
streamlit run app.py
```

The app will open at `http://localhost:8501`.

---

## How It Works

```
User Question
      │
      ▼
┌─────────────┐
│  Product +   │
│  Query       │
│  Enrichment  │
└──────┬──────┘
       │
       ▼
┌─────────────┐      ┌──────────────┐
│   FAISS      │◄────│  Knowledge   │
│   Vector     │     │  Base (.txt) │
│   Search     │     └──────────────┘
└──────┬──────┘
       │ Top-4 Chunks
       ▼
┌─────────────┐
│  System      │
│  Prompt +    │
│  Context +   │
│  User Query  │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  Llama 3     │
│  (via Groq)  │
└──────┬──────┘
       │
       ▼
  Structured Response
```

1. User selects a financial product and asks a question.
2. The query is enriched with product context and sent to FAISS.
3. Top 4 relevant knowledge chunks are retrieved.
4. Chunks are injected into the system prompt alongside the user question.
5. Llama 3 generates a structured, context-grounded response.
6. Response is streamed to the Streamlit chat interface.

---

## Knowledge Base

Add new financial products by creating `.txt` files in the `data/` directory following this format:

```
Product: [Product Name]

Overview:
...

Eligibility Criteria:
...

Required Documents:
...

Step-by-Step Process:
1.
2.
3.

Timeline:
...

Common Rejection Reasons:
...
```

After adding new files, **delete the `faiss_index/` folder** and restart the app to rebuild the index.

---

## Configuration

All configuration is managed via the `.env` file:

| Variable          | Default              | Description                     |
| ----------------- | -------------------- | ------------------------------- |
| `GROQ_API_KEY`    | *(required)*         | Your Groq API key               |
| `LLM_MODEL`       | `llama3-70b-8192`    | Groq model identifier           |
| `LLM_TEMPERATURE` | `0.2`                | Response creativity (0.0–1.0)   |
| `LLM_MAX_TOKENS`  | `1024`               | Max tokens in response          |

---

## License

This project is for educational and demonstration purposes.

---

*Built with precision for the intersection of AI and financial services.*
