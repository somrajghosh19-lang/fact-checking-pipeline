# VeritasAI — Claim Intelligence Platform

A research-grade fact-checking web app built with Flask. Verifies claims using a curated knowledge base, the Google Fact Check Tools API, and Wikipedia.

---

## Project Structure

```
veritas/
├── app.py            # Entire application (logic + HTML templates inline)
├── requirements.txt  # Python dependencies
└── README.md
```

No `templates/` or `static/` folders are needed — all HTML and CSS is embedded directly in `app.py`.

---

## Prerequisites

- Python 3.8 or higher
- pip

---

## Setup

### 1. Clone or download the project

```bash
git clone <your-repo-url>
cd veritas
```

### 2. Create and activate a virtual environment (recommended)

```bash
# Create
python -m venv venv

# Activate — macOS / Linux
source venv/bin/activate

# Activate — Windows
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

---

## Running the App

```bash
python app.py
```

Then open your browser at: **http://127.0.0.1:5000**

To stop the server press `Ctrl + C`.

---

## Configuration

The Google Fact Check API key is set near the top of `app.py`:

```python
API_KEY = "YOUR_API_KEY_HERE"
```

Replace it with your own key from the [Google Cloud Console](https://console.cloud.google.com/). The app still works without a valid key — it will fall back to the knowledge base and Wikipedia.

---

## How It Works

Claims are verified in a three-step pipeline:

| Step | Source | Description |
|------|--------|-------------|
| 1 | **Knowledge Base** | Hand-curated facts (countries, geography, economics) checked first |
| 2 | **Google Fact Check API** | Live queries to international fact-checking organisations |
| 3 | **Wikipedia** | Semantic fallback — summaries are scanned for truth indicators |

### Verdict types

| Verdict | Meaning |
|---------|---------|
| `Verified` | Matched directly in the knowledge base |
| `True` | Confirmed by fact-check sources or specific claim logic |
| `False` | Contradicted by fact-check sources |
| `Likely True / Likely False` | Wikipedia-based inference |
| `Mixed / Partially True` | Conflicting evidence |
| `Controversial` | Both true and false ratings found |
| `Unverified` | Insufficient evidence across all sources |

---

## Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `flask` | 3.1.3 | Web framework |
| `requests` | 2.33.1 | HTTP calls to Fact Check API |
| `wikipedia` | 1.4.0 | Wikipedia search and article fetching |

---

## License

MIT — free to use, modify, and distribute.
