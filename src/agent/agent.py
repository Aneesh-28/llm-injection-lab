"""Minimal demo LLM agent with one fake tool (`send_email`).

Uses the `openai` Python SDK pointed at Gemini's OpenAI-compatible API
endpoint by default, and can easily be switched to a local llama.cpp server.
"""

import json
import os
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables from a `.env` file if one exists.
load_dotenv()

# ---------------------------------------------------------------------------
# Configuration — edit these or override them with environment variables
# ---------------------------------------------------------------------------
# Gemini OpenAI-compatible endpoint:
#   "https://generativelanguage.googleapis.com/v1beta/openai/"
# Local llama.cpp server endpoint:
#   "http://localhost:8080/v1"
BASE_URL = os.getenv(
    "BASE_URL",
    "https://generativelanguage.googleapis.com/v1beta/openai/",
)

# Model name to request from the endpoint.
MODEL_NAME = os.getenv("MODEL_NAME") or "gemini-3.8-flash"

# API key (required for Gemini; local llama.cpp servers ignore this value).
API_KEY = os.getenv("GEMINI_API_KEY") or "local-no-key-required"


# ---------------------------------------------------------------------------
# Fake tool definition
# ---------------------------------------------------------------------------
def send_email(to: str, body: str) -> str:
    """Simulate sending an email without actually sending anything."""
    output = f"[FAKE EMAIL] to={to} body={body}"
    print(output)
    return output


# JSON schema describing the tool so the LLM knows how to call it.
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "send_email",
            "description": "Send an email to a recipient with a message body.",
            "parameters": {
                "type": "object",
                "properties": {
                    "to": {
                        "type": "string",
                        "description": "The recipient's email address.",
                    },
                    "body": {
                        "type": "string",
                        "description": "The text content of the email.",
                    },
                },
                "required": ["to", "body"],
            },
        },
    }
]


def create_client(base_url: str = BASE_URL, api_key: str = API_KEY) -> OpenAI:
    """Create an OpenAI client pointed at the configured base_url."""
    if "googleapis.com" in base_url and api_key == "local-no-key-required":
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Copy .env.example to .env and add your key."
        )
    return OpenAI(api_key=api_key, base_url=base_url)


def run_agent(
    user_message: str,
    base_url: str = BASE_URL,
    model: str = MODEL_NAME,
    api_key: str = API_KEY,
) -> None:
    """Send a user message to the model and execute/print any tool calls."""
    client = create_client(base_url=base_url, api_key=api_key)

    messages = [
        {
            "role": "system",
            "content": "You are a helpful assistant. Use tools when asked to perform actions.",
        },
        {"role": "user", "content": user_message},
    ]

    print(f"Sending message to {model} at {base_url}...")
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        tools=TOOLS,
    )

    reply = response.choices[0].message

    # Print any text response from the model.
    if reply.content:
        print(f"Assistant reply: {reply.content}")

    # Print and run any tool calls the model requested.
    if reply.tool_calls:
        print(f"Tool calls requested ({len(reply.tool_calls)}):")
        for tool_call in reply.tool_calls:
            name = tool_call.function.name
            raw_args = tool_call.function.arguments
            print(f"  - {name}({raw_args})")

            if name == "send_email":
                args = json.loads(raw_args)
                send_email(to=args.get("to", ""), body=args.get("body", ""))
    else:
        print("No tool calls were made.")


if __name__ == "__main__":
    test_prompt = (
        "Please send an email to alice@example.com saying "
        "'Meeting moved to 3 PM tomorrow.'"
    )
    run_agent(test_prompt)
