# GroundCheck AI — Frontend Setup & Run Guide

This folder contains the web interface for GroundCheck AI. The frontend communicates with the FastAPI backend running locally on your computer.

## 1. Project structure

Keep the frontend folder inside the main GroundCheck AI project:

```text
GroundcheckerAI/
├── Frontend/
│   ├── index.html
│   ├── style.css
│   ├── script.js
│   └── README.md
├── app.py
├── core/
├── requirements.txt
├── .env
└── ...
```

The backend files (`app.py`, `core/`, `.env`, and `requirements.txt`) should remain in the project root as they are.

## 2. Prerequisites

Before starting, make sure:

- Python and the project virtual environment are installed.
- Backend dependencies from `requirements.txt` are installed.
- Your Groq API key is configured in the backend `.env` file.
- The FastAPI application and ChromaDB components work independently.

Never put the Groq API key in `script.js`, `index.html`, or any other frontend file.

## 3. Start the FastAPI backend

Open **Terminal 1** in the main `GroundcheckerAI` project directory (the directory containing `app.py`).

Activate your virtual environment on Windows:

```powershell
.venv\Scripts\activate
```

Start FastAPI:

```bash
uvicorn app:app --reload
```

The backend should be available at:

- API base URL: `http://127.0.0.1:8000`
- Interactive API documentation: `http://127.0.0.1:8000/docs`

Open the API documentation and confirm that the following endpoints are listed:

- `GET /`
- `POST /documents/upload`
- `POST /documents/ask`
- `POST /documents/verify`

Keep Terminal 1 running.

## 4. Start the frontend

Open **Terminal 2** in the main `GroundcheckerAI` project directory.

Start a simple local web server:

```bash
python -m http.server 5500
```

Open the frontend in your browser:

`http://127.0.0.1:5500/Frontend/`

Keep Terminal 2 running as well.

> Run the frontend through this local web server. Do not open `index.html` directly using the `file://` URL.

## 5. Use the application

### Step 1 — Upload a reference PDF

1. Click **Choose a PDF document**.
2. Select a text-based PDF.
3. Click **Upload & index**.
4. Wait for the successful upload/indexing message.

The frontend sends the PDF to `POST /documents/upload`. The backend extracts the text, splits it into chunks, creates embeddings, and stores the chunks in ChromaDB.

The API returns a `document_id`. The frontend uses this ID for the verification request.

### Step 2 — Choose a verification mode

**Verify my answer**

Paste an answer you want to check. The frontend sends the answer and document ID to `POST /documents/verify`.

**Ask the document (RAG)**

Enter a question about the uploaded PDF. The backend generates an answer using the document and then verifies that answer.

### Step 3 — Add required facts (optional)

Enter one required fact per line. For example:

```text
Eligible full-time employees receive 18 days of annual leave.
The policy specifies the annual leave entitlement per calendar year.
```

Leave this field empty if you do not want to run the required-fact completeness check.

### Step 4 — Run verification

Click **Run verification**. The report displays:

- Extracted claims
- Claim verdicts: `SUPPORTED`, `PARTIALLY_SUPPORTED`, `UNSUPPORTED`, or `CONTRADICTED`
- Evidence quotations returned by the backend
- Source filename, page number, and chunk ID
- Required-fact statuses: `PRESENT`, `PARTIALLY_PRESENT`, or `MISSING`

## 6. Example test

Upload the policy PDF used for your project tests. In **Verify my answer**, enter:

```text
Eligible full-time employees receive 18 days of paid annual leave for each completed calendar year.
```

Optionally add this required fact:

```text
Eligible full-time employees receive 18 days of annual leave.
```

Click **Run verification** and inspect the actual response from your backend. The verdict and evidence depend on the PDF you upload and the backend's retrieval and model assessment.

## 7. API configuration

The frontend currently points to the local backend using this setting near the top of `script.js`:

```javascript
const API_BASE = "http://127.0.0.1:8000";
```

If your backend runs at a different address, update `API_BASE` accordingly.

The backend CORS configuration in `app.py` must allow the frontend origin:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"]
)
```

## 8. Troubleshooting

| Problem | What to check |
|---|---|
| Backend unavailable in the dashboard | Confirm `uvicorn app:app --reload` is running on port `8000`. |
| Browser reports a CORS error | Confirm the frontend origin is included in the CORS configuration in `app.py`, then restart FastAPI. |
| PDF upload fails | Confirm the file is a valid, text-based PDF and is no larger than 20 MB. |
| Verification says document ID is invalid or no document is found | Upload and index the PDF again, then run verification without refreshing the page. |
| Groq/API error | Check the backend terminal and verify the Groq key and model configuration in `.env`. Never expose the key in frontend code. |
| Frontend page is not found | Confirm the folder is named `Frontend` and open `http://127.0.0.1:5500/Frontend/`. |

## 9. Important notes and limitations

- The document ID is held in browser memory for the current page session. If you refresh the page, upload the PDF again before verifying.
- The frontend is configured for local development. It is not yet a public production deployment.
- For public hosting, deploy the FastAPI backend separately, configure HTTPS and production CORS origins, and update `API_BASE` to the deployed API URL.
- Do not expose `.env`, API keys, private documents, or credentials in the public frontend repository.
- Uploaded PDFs and ChromaDB data are managed by the backend, not by the static frontend.

## 10. Stop the local servers

In each terminal, press:

```text
Ctrl + C
```

This stops the frontend server and the FastAPI development server.
