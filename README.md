# llm-injection-lab

`llm-injection-lab` is a student project for studying prompt injection vulnerabilities in tool-using LLM agents. It provides a minimal vulnerable agent, a space to build a prompt-injection attack suite and a defensive firewall, and evaluation utilities to measure attack success rates.

## Setup

1. Create and activate a virtual environment:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   *(On macOS/Linux: `python -m venv .venv && source .venv/bin/activate`)*

2. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

3. Set environment variables by copying `.env.example` to `.env` and filling in your values:

   ```powershell
   copy .env.example .env
   ```

   Edit `.env` to set `GEMINI_API_KEY` (and optionally `MODEL_NAME`, which defaults to `gemini-3.8-flash`).

## Run

Run the minimal demo agent:

```powershell
python -m src.agent.agent
```

## Attacks

## Defenses

## Results
