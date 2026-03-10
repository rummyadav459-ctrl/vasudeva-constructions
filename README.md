# BuildWise – Generative AI Powered Construction Planning Platform

BuildWise is a single-file Streamlit app that leverages the Groq LLM (llama3-8b-8192) to help engineers and planners generate cost estimates, resource plans, construction schedules, blueprint insights, and optimization suggestions.

## Project Structure

buildwise/
│
├── app.py
├── requirements.txt
├── .env
└── README.md

## Features

- Cost estimation with metrics and pie chart
- Resource planning tables
- Schedule generator with timeline chart
- Blueprint upload and AI-driven insights
- Project optimization suggestions
- Streamlit UI with a modern SaaS-like appearance

## Environment Setup

1. Create virtual environment

```bash
python -m venv .venv
```

2. Activate environment

Windows:

```bash
.venv\Scripts\activate
```

Mac/Linux:

```bash
source .venv/bin/activate
```

3. Install dependencies

```bash
pip install -r requirements.txt
```

4. Add your Groq API key to `.env`

```
GROQ_API_KEY=your_groq_api_key_here
```

## Running the app

```bash
streamlit run app.py
```

The app runs from a single file `app.py` which contains the UI, Groq integration, prompt engineering, data parsing, and visualization.

## Notes

- The code attempts to use the `groq` Python SDK. If the SDK or API key is unavailable, BuildWise will show fallback behavior and still render the UI and placeholder estimates.
- The app asks the model to return JSON to make parsing robust; however, model SDK surfaces may vary. If you encounter SDK errors, adjust the `generate_ai_response` function to match the installed SDK's usage.

## Example Usage

1. Fill in project details in the sidebar (name, type, area, floors, budget, materials, labor availability).
2. Click `Generate Plan` to request the AI-generated plan.
3. View tabs for Cost Estimation, Resource Planning, Schedule, Blueprint Insights, and Optimization.

## Troubleshooting

- If AI calls fail, confirm `GROQ_API_KEY` in `.env` and that the `groq` package is installed.
- For local preview of PDF blueprints, use external PDF viewers; the Streamlit demo displays images but not PDF renderings.
