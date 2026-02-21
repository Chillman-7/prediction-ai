# Claim Prediction Backend

This FastAPI backend accepts a claim form, sends the data to an OpenAI model to extract structured information, then applies prudential policy rules to return an approve/deny/review prediction.

Setup

1. Create a virtual environment and install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

2. Set your OpenAI API key:

```bash
export OPENAI_API_KEY="sk-..."
```

Run

```bash
# from repository root
uvicorn backend.main:app --reload --port 8000
```

Endpoint

- `POST /predict` accepts JSON matching the `FormData` schema and returns a structured `PredictionResponse`.

Notes

- The app expects `OPENAI_API_KEY` in environment. The `openai_client` will call the ChatCompletion API and expects a JSON object in the model response. You can tune the prompt and model in `openai_client.py`.
