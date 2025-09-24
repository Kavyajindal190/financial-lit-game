# MoneyMoves — AI Financial Literacy Game (Streamlit)

A playful, educational game that generates day-to-day financial scenarios with 5 choices per turn
and scores you on **Wealth**, **Risk** (lower is safer → positive delta = risk reduced), and **Literacy**.

## Features
- 💻 Streamlit front-end with progress bars, confetti, and toasts
- 🧠 Deterministic offline scenario generator (no API keys required)
- 🤖 Optional OpenAI adapter hook (if you want LLM-generated scenarios)
- ✅ Strict schema validation using Pydantic
- 🔁 Session history and turn-based loop

## Quickstart

```bash
# 1) Create and activate a virtual environment (optional but recommended)
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 2) Install dependencies
pip install -r requirements.txt

# 3) Run the app
streamlit run app.py
```

The app will open at http://localhost:8501/

## Optional: OpenAI Adapter
1. Ensure the `openai` package is installed (it’s already in `requirements.txt`).
2. Set your API key in your environment:
   - macOS/Linux: `export OPENAI_API_KEY=sk-...`
   - Windows (Powershell): `$Env:OPENAI_API_KEY="sk-..."`
3. In the app sidebar, switch **Scenario Engine** to “OpenAI (if configured)”.

> If the adapter fails or `OPENAI_API_KEY` is not set, the app automatically falls back to the deterministic engine.

## Project Structure
```
ai_finlit_game/
├── app.py
├── requirements.txt
├── .streamlit/
│   └── config.toml
├── engine/
│   ├── __init__.py
│   ├── schemas.py
│   ├── utils.py
│   ├── llm_adapter.py
│   └── scenario_engine.py
└── seeds/
    └── default.json
```

## How it works
- **DeterministicScenarioAdapter** builds sensible scenarios per persona and cash-on-hand, with five choices (A–E) and integer deltas in [-15, +15].
- **ScenarioEngine** is a thin wrapper that delegates to either the deterministic adapter or the optional OpenAI adapter.
- The Streamlit UI stores **player**, **scores**, **scenario**, and **history** in `st.session_state` and drives the game loop.

## Notes
- This is an educational game, not financial advice.
- All numbers are illustrative and simplified.
