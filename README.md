# AKGEC RAG Chatbot

An AI-powered Retrieval-Augmented Generation (RAG) chatbot designed to provide information about Ajay Kumar Garg Engineering College (AKGEC) using official college information and documents.

The chatbot retrieves relevant information from the knowledge base and generates answers using Google Gemini. It is designed to provide source-grounded responses and reduce unsupported answers.

## Project Overview

The AKGEC RAG Chatbot helps students, parents, and other users find college-related information through natural-language questions.

Users can ask questions about college information, courses, admission, fees, facilities, and other available topics.

## Key Features

- AI-powered question answering using Google Gemini.
- Retrieval-Augmented Generation (RAG) architecture.
- Hybrid search using BM25 and dense semantic retrieval.
- Reciprocal Rank Fusion (RRF) for combining retrieval results.
- MMR-based result diversification.
- Table-aware retrieval support.
- Source references for answer verification.
- FastAPI backend.
- React-based frontend.
- Docker support for local backend deployment.

## Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React, JavaScript, Vite |
| Backend | Python, FastAPI |
| LLM | Google Gemini |
| Embeddings | Sentence Transformers |
| Vector Database | ChromaDB |
| Keyword Retrieval | BM25 |
| Retrieval Optimization | RRF, MMR, FlashRank |
| Data Processing | Python, BeautifulSoup, JSON |
| Deployment | Vercel (frontend), Docker (local backend) |
| Version Control | Git, GitHub |

## RAG Pipeline

1. **Data Collection:** Collect information from the official AKGEC website and selected official documents.
2. **Data Processing:** Extract and clean relevant text, headings, lists, and tables.
3. **Data Storage:** Organize the processed information into structured JSON data.
4. **Chunking:** Divide information into smaller chunks for retrieval.
5. **Embedding Generation:** Generate semantic embeddings using Sentence Transformers.
6. **Hybrid Retrieval:** Combine BM25 keyword retrieval and dense semantic retrieval.
7. **Ranking:** Apply retrieval techniques such as RRF, MMR, and table-aware ranking.
8. **Answer Generation:** Provide relevant retrieved context to Google Gemini.
9. **Source Verification:** Return source references with the generated answer.

## Project Structure

```text
AKGEC_RAG/
│
├── backend/
│   └── main.py
│
├── frontend/
│   ├── src/
│   ├── package.json
│   └── ...
│
├── rag/
│   ├── answer_generator_v2_table_test.py
│   └── ...
│
├── data/
│   ├── akgec_rag_chunks_v2_merged.json
│   └── ...
│
├── requirements.txt
├── Dockerfile
├── .gitignore
└── README.md
```

## Local Setup and Installation

### 1. Clone the repository

```bash
git clone https://github.com/sonu-saah/AKGEC_RAG.git
cd AKGEC_RAG
```

### 2. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
```

Never upload your actual API key to GitHub.

### 5. Start the backend

From the project root:

```bash
uvicorn backend.main:app --reload --port 8000
```

Backend API:

```text
http://127.0.0.1:8000
```

API health check:

```text
http://127.0.0.1:8000/health
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

### 6. Start the frontend

Open another terminal:

```powershell
cd frontend
npm install
```

Create `frontend/.env.local`:

```env
VITE_API_URL=http://127.0.0.1:8000/chat
```

Start the frontend:

```bash
npm run dev
```

Open the local URL displayed in the terminal.

## API Usage

**Endpoint:** `POST /chat`

Example request:

```json
{
  "question": "What branches are available at AKGEC?"
}
```

The API returns an answer along with source information.

## Deployment Status

- **GitHub Repository:** Source code is available on GitHub.
- **Frontend:** Deployed on Vercel.
- **Backend:** Tested locally using Docker.
- **Public Backend:** Not yet deployed.

### Project Links

- GitHub: https://github.com/sonu-saah/AKGEC_RAG
- Frontend: https://akgec-rag-chatbot.vercel.app

*Note: The public frontend is deployed, but chatbot responses require a publicly accessible backend. The backend is currently tested locally.*

## Security

- API keys are stored in environment variables.
- `.env` files should not be committed to GitHub.
- Never expose private credentials in source code.

## Author

**Sonu Sah**

B.Tech Student | AI & Generative AI Enthusiast

**Project:** AKGEC RAG Chatbot

