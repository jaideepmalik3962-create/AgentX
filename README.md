# AgentX — Intelligent Student Workflow Assistant

<p align="center">
  <strong>Learn smarter. Organise better. Work efficiently.</strong>
</p>

AgentX is an AI-powered student workflow assistant built with Python and Streamlit. It brings academic assistance, document understanding, study preparation, and task management together in one workspace.

## Overview

Students often use multiple applications to manage their studies, understand academic material, and organise assignments. AgentX aims to simplify this workflow by bringing useful academic tools into one application.

## Features

### AI Assistant
- Ask academic and programming questions.
- Get beginner-friendly explanations.
- Use Google Gemini for AI-powered responses.

### Document Intelligence
- Upload and manage PDF documents.
- Search across multiple documents.
- Ask questions using retrieved document content.
- View relevant source and page references.
- Generate document summaries.

### Smart Study Workspace
- Generate study material.
- Create flashcards and practice questions.
- Prepare revision material.
- Get support for viva preparation.

### Task Management
- Create, update, and delete tasks.
- Organise academic priorities.
- Track task progress and deadlines.
- Persist tasks locally using SQLite.

### Additional Tools
- Mathematical calculator.
- Conversation management and persistence.
- Advanced agent orchestration and tool routing.
- Offline document retrieval and study utilities.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Streamlit | Web application interface |
| LangChain | AI application framework |
| Google Gemini | Generative AI |
| SQLite | Local data persistence |
| PyPDF | PDF text extraction |
| Pytest | Automated testing |

## Project Structure

```text
AgentX/
├── app.py
├── core/
├── services/
├── tools/
├── tests/
├── data/
├── .streamlit/
├── requirements.txt
└── README.md
```

Local data and secret configuration are excluded from the public repository.

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/jaideepmalik3962-create/AgentX.git
cd AgentX
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Configure Gemini

Create `.streamlit/secrets.toml` locally:

```toml
GOOGLE_API_KEY = "YOUR_GEMINI_API_KEY"
AGENTX_MODEL = "YOUR_SUPPORTED_GEMINI_MODEL"
```

Never publish your API key.

### 6. Run AgentX

```bash
python -m streamlit run app.py
```

The application will open in your browser.

## Running Tests

Run the automated test suite:

```bash
python -m pytest -v
```

## Project Status

**Version:** 1.0.0  
**Status:** Initial release

AgentX has passed its automated test suite with 115 tests passing in the development environment.

## Known Limitations

- Generative AI features require a configured AI provider.
- Offline document summaries and retrieval may miss context.
- Scanned PDFs may require OCR.
- The current application is designed as a local student application and is not yet hardened for secure multi-user production deployment.

## Security

- Do not commit API keys or credentials.
- Do not upload private PDFs or local databases.
- Configure credentials using supported secrets mechanisms.

## Author

Developed as an independent student software project.

---

**AgentX — Learn smarter. Organise better. Work efficiently.**
