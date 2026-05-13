# LexAI

LexAI is a small full-stack project I built to handle messy, real-world documents and turn them into something actually useful.

The idea is simple you upload documents (PDFs, scanned files, etc.), the system extracts whatever it can, finds the relevant parts, and generates a draft based only on what’s actually in the document. On top of that, it also learns from edits over time.


---

## What it does

* Takes in messy documents (PDF, text, OCR-supported files)
* Extracts text and tries to structure it
* Stores and searches content using embeddings
* Generates drafts based on retrieved evidence (not guesses)
* Lets users edit drafts and uses those edits to improve later outputs

---

## How it works (high level)

```
Upload → Extract text → Clean + split into chunks
       → Create embeddings → Store in vector DB
       → Retrieve relevant parts → Generate draft
       → User edits → Store feedback
```

---

## Tech stack

**Backend**

* FastAPI
* SQLAlchemy
* MySQL (can be swapped easily)
* ChromaDB (for embeddings)
* Optional LLM (Groq)

**Frontend**

* React
* Tailwind

---

## Running locally

### 1. Create virtual environment

You can use either:

**Standard way**

```bash
cd Backend
python -m venv venv
venv\Scripts\activate   # Windows
```

**or (faster)**

```bash
cd Backend
uv venv venv
venv\Scripts\activate
```

---

### 2. Setup environment variables

Before running the backend, create a .env file inside the Backend folder and add:

GROQ_API_KEY=your_api_key_here
DATABASE_URL=your_database_url

You can get your Groq API key from the Groq Playground.

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

---

### 4. Start backend

```bash
uvicorn app.main:app --reload --port 8000
```

---

### 5. Start frontend

```bash
cd Frontend
npm install
npm run dev
```

---

## Main API endpoints

* `POST /documents/upload` → upload + process document
* `POST /drafts/generate` → generate draft
* `POST /edits/submit` → save edited version
* `GET /analytics` → basic stats

---

## Notes

* If no LLM key is set, it falls back to a basic template so the app still works
* Sample docs are included in the repo
* Focus was more on pipeline + grounding than UI polish

---

## Why I built this

The goal was to show:

* handling of messy/unstructured input
* retrieval-based (grounded) generation
* simple feedback loop from user edits
* clean separation between components

---

## Final thought

This is not meant to be production-ready, but the core idea and pipeline are there and can be extended further if needed.
