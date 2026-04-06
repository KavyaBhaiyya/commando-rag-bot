# Commando Networks RAG WhatsApp Bot

An AI-powered WhatsApp chatbot built using Retrieval-Augmented Generation (RAG) architecture for COMMANDO Networks product support.

---

## Architecture Overview

    User (WhatsApp)
          ↓
    Twilio Sandbox (webhook)
          ↓
    ngrok tunnel → FastAPI Backend (port 8001)
          ↓
    LangChain RAG Pipeline
          ↓
    ChromaDB Vector Store ← HuggingFace Embeddings
          ↓
    Groq LLM (Llama 3.3 70B)
          ↓
    Formatted Response with Memory and Context

---

## Architecture Diagram

![Architecture Diagram](docs/images/architecture.svg)

---

## Tech Stack

| Component | Tool | Purpose |
|---|---|---|
| LLM | Groq — Llama 3.3 70B | Answer generation |
| Embeddings | sentence-transformers/all-MiniLM-L6-v2 | Semantic search |
| Vector DB | ChromaDB | Store and retrieve chunks |
| Framework | LangChain | RAG orchestration |
| Web Scraping | BeautifulSoup + requests | Data collection |
| Backend | FastAPI | API server |
| WhatsApp | Twilio Sandbox | Messaging integration |
| Tunneling | ngrok | Expose localhost |
| OCR | Tesseract + Pillow | Image text extraction |
| Voice | OpenAI Whisper + ffmpeg | Voice transcription |

---

## Features

- RAG-based accurate product Q&A
- Semantic search using vector embeddings
- Multi-user conversation memory per phone number
- Pronoun resolution (it / they / those / that)
- Short reply handling (yes / no / explain / more)
- Contextual follow-up questions after every answer
- Out-of-domain polite rejection
- Abusive language filter with hardcoded safe reply
- Image input via Tesseract OCR
- Voice note transcription via OpenAI Whisper
- 12 second async timeout handler for Twilio safety
- Groq rate limit handler with friendly message
- Clean WhatsApp bullet point formatting
- Reset conversation anytime with "reset"
- 23 out of 23 automated test cases passing

---

## Project Structure

    commando-rag-bot/
    │
    ├── data/
    │   ├── scraped/               ← scraped product text files
    │   └── vectorstore/           ← ChromaDB persistent storage
    │
    ├── ingestion/
    │   ├── scraper.py             ← web scraper for commandonetworks.com
    │   ├── pdf_loader.py          ← document loader and text chunker
    │   ├── embedder.py            ← embedding generation pipeline
    │   └── add_manual_data.py     ← manual data injection for gaps
    │
    ├── rag/
    │   ├── retriever.py           ← ChromaDB MMR retriever with entity lock
    │   ├── chain.py               ← LangChain RAG chain with memory
    │   └── memory.py              ← per-user conversation memory store
    │
    ├── api/
    │   └── main.py                ← FastAPI server and WhatsApp webhook
    │
    ├── utils/
    │   ├── formatter.py           ← WhatsApp response formatter
    │   ├── image_handler.py       ← OCR image processing pipeline
    │   └── voice_handler.py       ← Whisper voice transcription pipeline
    │
    ├── tests/
    │   ├── test_bot.py            ← 23 automated test cases
    │   ├── test_image.py          ← image OCR pipeline tests
    │   ├── test_voice.py          ← voice transcription tests
    │   ├── test_unseen.py         ← unseen query test suite
    │   ├── diagnostic.py          ← conversation chain debugger
    │   └── generate_test_audio.py ← Windows TTS audio generator
    │
    ├── .env                       ← API keys — never commit this file
    ├── .gitignore                 ← blocks .env and sensitive files from Git
    ├── requirements.txt           ← all Python dependencies
    ├── ngrok.yml                  ← ngrok configuration
    └── README.md

---

## Prerequisites

Before setting up this project, install the following on your machine:

**Python 3.11**
Download from https://www.python.org/downloads/release/python-3119/
During installation check "Add Python to PATH"

**Tesseract OCR**
Download from https://github.com/UB-Mannheim/tesseract/wiki
Install to default path: C:\Program Files\Tesseract-OCR\
After install add C:\Program Files\Tesseract-OCR\ to Windows PATH

**FFmpeg**
Download from https://www.gyan.dev/ffmpeg/builds/
Extract to C:\ffmpeg
Add C:\ffmpeg\bin to Windows PATH

Verify all three are installed by running in terminal:

    python --version
    tesseract --version
    ffmpeg -version

---

## Accounts Required

All accounts below are free:

**Groq Account**
Sign up at https://console.groq.com
Go to API Keys and create a new key
Copy the key for use in .env

**Twilio Account**
Sign up at https://www.twilio.com/try-twilio
Go to Messaging → Try it out → Send a WhatsApp message
Note your Account SID and Auth Token from the dashboard

**ngrok Account**
Sign up at https://ngrok.com
Download ngrok.exe for Windows
Go to dashboard and copy your authtoken

---

## Installation

**Step 1 — Clone the repository**

    git clone https://github.com/yourusername/commando-rag-bot.git
    cd commando-rag-bot

**Step 2 — Create virtual environment**

    py -3.11 -m venv venv
    venv\Scripts\activate

**Step 3 — Install Python dependencies**

    pip install -r requirements.txt

---

## Configuration

**Step 1 — Create .env file**

Create a file named `.env` in the project root and add:

    GROQ_API_KEY=your_groq_api_key_here
    TWILIO_ACCOUNT_SID=your_twilio_account_sid_here
    TWILIO_AUTH_TOKEN=your_twilio_auth_token_here
    TWILIO_WHATSAPP_NUMBER=whatsapp:+14155238886
    TESSERACT_PATH=C:\Program Files\Tesseract-OCR\tesseract.exe

Replace each value with your actual credentials.
Never commit this file to GitHub — it is in .gitignore.
A .gitignore is included that blocks .env from being tracked by Git.

If your Tesseract is installed in a different location, update
TESSERACT_PATH to match your actual installation path.

**Step 2 — Configure ngrok**

Open ngrok.yml and add your authtoken:

    version: "2"
    authtoken: your_ngrok_authtoken_here

---

## Data Ingestion

Run these four commands in order to scrape, process, and store product data:

    python ingestion/scraper.py

Expected output: Scraping complete, files saved to data/scraped/

    python ingestion/pdf_loader.py

Expected output: 453 chunks created, average size 370 chars

    python ingestion/embedder.py

Expected output: Vector store built, 453 vectors stored
Note: First run downloads the embedding model (~90MB)

    python ingestion/add_manual_data.py

Expected output: Manual chunks added, total 471 vectors

---

## Running the Bot

**Step 1 — Start FastAPI server (Terminal 1)**

    python api/main.py

Wait for this output before proceeding:

    RAG pipeline ready
    INFO: Uvicorn running on http://0.0.0.0:8001

**Step 2 — Start ngrok tunnel (Terminal 2)**

    .\ngrok http 8001

Copy the Forwarding URL shown:

    Forwarding   https://xxxx.ngrok-free.app → localhost:8001

**Step 3 — Configure Twilio webhook**

Go to Twilio Console → Messaging → Try it out → Send a WhatsApp message → Sandbox Settings

Set the following:

    When a message comes in: https://xxxx.ngrok-free.app/webhook
    Method: HTTP POST

Click Save.

**Step 4 — Join the WhatsApp sandbox**

From your WhatsApp, send this message to +1 415 523 8886:

    join pen-natural

You will receive a confirmation reply from Twilio.

**Step 5 — Test the bot**

Send any of these to +1 415 523 8886 on WhatsApp:

    hello
    What is the C3500 switch?
    Which switches support stacking?

---

## Testing Without WhatsApp

Run the full automated test suite:

    python tests/test_bot.py

Expected output:

    Results: 23 passed / 0 failed / 23 total

Run unseen query tests:

    python tests/test_unseen.py

Test image pipeline:

    python tests/test_image.py

Test voice pipeline:

    python tests/generate_test_audio.py
    python tests/test_voice.py

Test a single question via API:

    Invoke-RestMethod -Uri "http://localhost:8001/ask" `
      -Method POST `
      -ContentType "application/json" `
      -Body '{"question": "What is C3500?", "user_id": "test"}'

---

## API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| / | GET | Basic health check and status |
| /health | GET | Detailed pipeline status |
| /webhook | POST | WhatsApp Twilio webhook receiver |
| /ask | POST | Direct API testing without WhatsApp |

Access interactive API documentation at:

    http://localhost:8001/docs

---

## WhatsApp Capabilities

| Input Type | Supported | How It Works |
|---|---|---|
| Text questions | Yes | Direct RAG pipeline |
| Voice notes | Yes | Whisper transcription then RAG |
| Images with text | Yes | Tesseract OCR then RAG |
| Follow-up questions | Yes | Memory resolved |
| Pronoun references | Yes | Context resolved from history |
| Multiple users | Yes | Isolated memory per phone number |

---

## Data Sources

Product data scraped from commandonetworks.com:

| Product | Category | Data Size |
|---|---|---|
| C3500 Marshall Series | Switches | 35KB |
| C3000 Soldier Series | Switches | 23KB |
| C2000 Soldier Series | Switches | 22KB |
| E3000 Soldier Series | Switches | 25KB |
| E2000 Soldier Series | Switches | 20KB |
| E1100 Scout Series | Switches | 14KB |
| E300 Scout Series | Switches | 9KB |
| E100 Scout Series | Switches | 6KB |

Total vectors in ChromaDB: 471

---

## Key Technical Decisions

**Why RAG instead of fine-tuning?**
Fine-tuning is expensive and static. RAG retrieves fresh information at query time, costs nothing to update, and is more accurate for domain-specific product Q&A.

**Why ChromaDB over Pinecone?**
ChromaDB runs fully locally with zero cost and no cloud dependency. For a single-domain dataset of 471 vectors it provides the same semantic search quality as managed cloud services.

**Why Groq with Llama 3.3 70B?**
Free tier with extremely low latency inference. Comparable accuracy to GPT-4o for domain-specific tasks. Swapping LLMs requires changing one line of code.

**Why sentence-transformers locally?**
Runs with no API cost. all-MiniLM-L6-v2 produces 384-dimensional vectors and is well-benchmarked for semantic similarity on technical content.

**Why LangChain?**
Pre-built components for retrieval, memory, and chain orchestration. Reduces boilerplate and follows industry standard RAG patterns.

---

## Known Limitations

- Twilio sandbox requires rejoining every 72 hours of inactivity
- ngrok URL changes on every restart unless permanent domain configured
- Groq free tier allows 100k tokens per day on the 70B model
- Dataset covers COMMANDO switches only — routers and wireless not included
- Image OCR is configured for Windows by default. Linux/Mac users must update TESSERACT_PATH in .env accordingly
- In-memory conversation storage resets when server restarts

---

## Future Improvements

- Deploy to Railway or Render for 24/7 uptime without keeping laptop open
- Upgrade to Twilio WhatsApp Business API for custom branding
- Replace in-memory memory store with Redis for persistence
- Add conversation analytics and logging dashboard
- Expand dataset to all product categories including routers and wireless
- Add multilingual support for regional language queries
- Implement user-level rate limiting to prevent abuse

---

## License

MIT License — free to use and modify for educational and commercial purposes.

---

## Example Usage

See below for a sample interaction with the WhatsApp bot demonstrating
how it responds to queries using the RAG pipeline.

![Chat Screenshot](docs/images/Chat screenshot1.png)
![Chat Screenshot](docs/images/Chat screenshot2.png)