# Hybrid Legal Document Simplification & Risk Highlighting System

> **PlainSense** — AI-powered legal document simplification with clause-by-clause analysis, risk highlighting, and multilingual output.

---

## 🧠 Architecture Overview

```
User uploads PDF/Image or pastes text
         ↓
[Backend: FastAPI]
  ├── Hybrid OCR (pdfplumber + pytesseract)
  ├── Clause Segmentation (regex patterns)
  ├── Gemini AI (simplification + risk analysis)
  ├── Entity Validation (spaCy NLP)
  └── Risk Aggregation
         ↓
[Frontend: React + Vite]
  ├── File Upload (drag & drop)
  ├── Clause Cards (collapsible)
  ├── Entity Preservation Indicator
  ├── Risk Summary Panel
  └── JSON Export
```

---

## 📁 Project Structure

```
Plainsense/
├── backend/
│   ├── main.py                         # FastAPI app entry point
│   ├── .env.example                    # Environment variables template
│   ├── requirements.txt                # Python dependencies
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── document_router.py          # /api/document/upload
│   │   └── simplification_router.py   # /api/simplify/process
│   ├── services/
│   │   ├── __init__.py
│   │   ├── ocr_service.py             # Hybrid OCR (pdfplumber + tesseract)
│   │   ├── clause_segmentation_service.py  # Legal clause splitting
│   │   ├── gemini_service.py          # Google Gemini AI integration
│   │   ├── entity_validator_service.py     # spaCy entity preservation
│   │   └── risk_aggregator_service.py      # Document risk summarization
│   ├── models/
│   │   ├── __init__.py
│   │   ├── document_models.py         # Upload response models
│   │   └── simplification_models.py   # Simplification models
│   └── utils/
│       ├── __init__.py
│       ├── text_utils.py              # Text cleaning helpers
│       └── file_utils.py              # File validation helpers
│
└── frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.js
    ├── tailwind.config.js
    └── src/
        ├── main.jsx
        ├── App.jsx
        ├── index.css
        ├── components/
        │   ├── Header.jsx
        │   ├── Footer.jsx
        │   ├── InputSection.jsx        # File upload + text input
        │   ├── ResultsSection.jsx      # Results container
        │   ├── ClauseCard.jsx          # Individual clause display
        │   └── RiskSummary.jsx         # Risk highlights panel
        ├── services/
        │   └── api.js                  # API client (axios)
        └── utils/
            └── helpers.js              # Utility functions
```

---

## ⚙️ Prerequisites

Before running this project, install:

### 1. Python (3.10+)
Download from https://python.org

### 2. Node.js (18+)
Download from https://nodejs.org

### 3. Tesseract OCR
- **Windows**: Download installer from https://github.com/UB-Mannheim/tesseract/wiki
  - Install to `C:\Program Files\Tesseract-OCR\`
  - Add to PATH or set `TESSERACT_CMD` in `.env`
- **macOS**: `brew install tesseract`
- **Ubuntu/Debian**: `sudo apt install tesseract-ocr`

### 4. Google Gemini API Key
Get your free API key from: https://makersuite.google.com/app/apikey

---

## 🚀 Setup & Run Instructions

### Step 1: Clone / Open the project

```bash
cd d:/Plainsense
```

---

### Step 2: Backend Setup

```bash
# Navigate to backend directory
cd backend

# Create a virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt

# Download spaCy English model
python -m spacy download en_core_web_sm
```

---

### Step 3: Configure Environment Variables

```bash
# Copy the example file
cp .env.example .env

# Edit .env and add your Gemini API key
# Windows:
notepad .env
# macOS/Linux:
nano .env
```

In `.env`, set:
```
GEMINI_API_KEY=your_actual_api_key_here
```

If Tesseract is not in PATH (Windows), also set:
```
TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
```

---

### Step 4: Start the Backend Server

```bash
# Make sure you're in the backend/ directory with venv activated
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Backend will be available at: **http://localhost:8000**
API docs (Swagger UI): **http://localhost:8000/docs**

---

### Step 5: Frontend Setup

```bash
# Open a new terminal
cd d:/Plainsense/frontend

# Install Node.js dependencies
npm install
```

---

### Step 6: Start the Frontend Dev Server

```bash
npm run dev
```

Frontend will be available at: **http://localhost:5173**

---

## 🌐 API Reference

### POST `/api/document/upload`
Upload PDF or image for OCR text extraction.

**Request:** `multipart/form-data` with `file` field

**Response:**
```json
{
  "success": true,
  "filename": "contract.pdf",
  "extracted_text": "This agreement...",
  "extraction_method": "pdfplumber",
  "character_count": 3420
}
```

---

### POST `/api/simplify/process`
Process document text for simplification and risk analysis.

**Request:**
```json
{
  "document_text": "This Agreement is entered into...",
  "target_language": "en"
}
```

**Response:**
```json
{
  "clauses": [
    {
      "original": "Notwithstanding anything...",
      "simplified": "Even if other parts say otherwise...",
      "translation": "",
      "entities_preserved": true,
      "risks": ["This clause limits your rights to dispute charges"]
    }
  ],
  "document_risk_summary": [
    "⚠️ HIGH ALERT: 2 high-severity risks require attention",
    "💰 Financial Risks [HIGH]: Automatic debit without notice"
  ]
}
```

**Supported Languages:**
| Code | Language |
|------|----------|
| `en` | Plain English |
| `ta` | Tamil |
| `hi` | Hindi |

---

## 🔍 How It Works

### 1. Hybrid OCR
- **Digital PDFs**: `pdfplumber` directly extracts embedded text (fast, accurate)
- **Scanned PDFs**: `PyMuPDF` renders pages → `pytesseract` performs OCR
- **Images**: Direct OCR via `pytesseract`
- Auto-detection based on extracted text length threshold

### 2. Clause Segmentation
Splits legal text using:
- Numbered sections: `1.`, `1.1`, `2.3.1`
- Legal starters: `"Provided that"`, `"Notwithstanding"`, `"Subject to"`
- List items: `a)`, `(i)`, bullet points
- Article/Section headers
- Paragraph fallback for unstructured text

### 3. AI Simplification (Gemini)
- Temperature: `0.2` (consistent, accurate output)
- Structured JSON prompt with strict entity preservation rules
- Risk category analysis: financial, termination, liability, restriction, rights, dispute, modification, privacy

### 4. Entity Validation (spaCy)
- Extracts: organizations, persons, locations, dates, money values, percentages
- Compares entity sets between original and simplified text
- Calculates preservation rate (threshold: 80%)
- Returns `true/false` with detailed comparison

### 5. Risk Aggregation
- Deduplicates similar risks via Jaccard similarity
- Categorizes into 8 risk types
- Assesses severity: High / Medium / Low
- Generates human-readable document summary

---

## 🛠️ Troubleshooting

### Tesseract not found
```
TesseractNotFoundError: tesseract is not installed or not in PATH
```
**Fix**: Set `TESSERACT_CMD` in `.env`:
```
TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
```
Or add Tesseract to your system PATH.

### spaCy model not found
```
OSError: [E050] Can't find model 'en_core_web_sm'
```
**Fix**: Run with venv activated:
```bash
python -m spacy download en_core_web_sm
```

### Gemini API errors
```
ValueError: Gemini API key not configured
```
**Fix**: Ensure `.env` file exists in `backend/` with valid `GEMINI_API_KEY`

### CORS errors in browser
**Fix**: Ensure backend is running on port 8000, and Vite proxy is configured (already set in `vite.config.js`)

### PDF extraction returns no text
The PDF may be scanned. The system will automatically retry with OCR. Ensure Tesseract is installed.

---

## 📦 Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend Framework | React 18 + Vite |
| Styling | Tailwind CSS |
| HTTP Client | Axios |
| File Upload | react-dropzone |
| Backend Framework | FastAPI (Python) |
| AI Model | Google Gemini 1.5 Flash |
| Digital PDF OCR | pdfplumber |
| Scanned PDF OCR | PyMuPDF + pytesseract |
| Image OCR | pytesseract (Tesseract) |
| NLP / Entity Extraction | spaCy en_core_web_sm |
| Data Validation | Pydantic v2 |
| Server | uvicorn |

---

## ⚠️ Disclaimer

This tool is for **informational and educational purposes only**. It does not constitute legal advice. Always consult a qualified legal professional before making decisions based on AI-generated document analysis.

---

## 📄 License

MIT License — Free to use, modify, and distribute.
