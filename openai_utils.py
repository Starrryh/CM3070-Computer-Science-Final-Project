# openai_utils.py
import os
import time
from typing import Optional
from dotenv import load_dotenv
from openai import AzureOpenAI, APIStatusError

# Load .env file
load_dotenv()

# Retrieve required environment variables
API_KEY = os.getenv("OPENAI_API_KEY")
API_BASE = os.getenv("OPENAI_API_BASE")          # e.g., https://xxxxxx.openai.azure.com/
API_VERSION = os.getenv("OPENAI_API_VERSION")    # e.g., 2025-01-01-preview
DEPLOYMENT = os.getenv("DEPLOYMENT_NAME")        # e.g., gpt-35-turbo (Azure deployment name)

if not all([API_KEY, API_BASE, API_VERSION, DEPLOYMENT]):
    missing = [k for k, v in {
        "OPENAI_API_KEY": API_KEY,
        "OPENAI_API_BASE": API_BASE,
        "OPENAI_API_VERSION": API_VERSION,
        "DEPLOYMENT_NAME": DEPLOYMENT
    }.items() if not v]
    raise RuntimeError(f"Missing environment variables: {', '.join(missing)}")

# Initialize Azure OpenAI client
_client = AzureOpenAI(
    api_key=API_KEY,
    api_version=API_VERSION,
    azure_endpoint=API_BASE
)

# System prompt (define role and stabilize output format)
_SYSTEM_PROMPT = (
    "You are a Japanese real estate consultant. "
    "Based on the user's situation, provide clear, practical, and non-overly-assertive advice in Japanese. "
    "Explicitly state assumptions for any uncertain points. "
    "Your output must include the following headings:\n"
    "【Summary】\n【Strategy】\n【Assumptions/Notes】\n【Next Steps】"
)

def _chat_once(user_text: str, timeout: Optional[float] = 30.0) -> str:
    """Send a single request to Azure OpenAI and return the response."""
    resp = _client.chat.completions.create(
        model=DEPLOYMENT,                  # In Azure, pass the deployment name as the "model" argument
        temperature=0.4,
        max_tokens=900,
        timeout=timeout,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": user_text}
        ],
    )
    return (resp.choices[0].message.content or "").strip()

def get_advice(user_text: str) -> str:
    """
    Generate advice text from user input.
    Implements light exponential backoff retries (for 429/5xx errors).
    """
    text = (user_text or "").strip()
    if not text:
        return "The input is empty. Please provide specific purchase conditions or concerns."

    # Retry up to 3 times (wait 0.5s → 1s → 2s)
    delay = 0.5
    for attempt in range(3):
        try:
            return _chat_once(text)
        except APIStatusError as e:
            # Retry for rate limit or temporary errors
            if e.status_code in (429, 500, 502, 503, 504) and attempt < 2:
                time.sleep(delay)
                delay *= 2
                continue
            # Otherwise, return error details
            return f"An error occurred ({e.status_code}). Please try again later."
        except Exception as e:
            # Unexpected exceptions
            if attempt < 2:
                time.sleep(delay)
                delay *= 2
                continue
            return f"An error occurred. Please try again later. Details: {e}"

    # Normally should not reach here
    return "Unable to respond due to temporary congestion. Please try again later."
