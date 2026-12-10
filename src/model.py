"""OpenAI-compatible model interface.

Only sanitised, approved conversation data may be
passed to this module. The model has no financial tools.
"""

import os
import httpx
from dotenv import load_dotenv

load_dotenv()


class ModelUnavailable(Exception):
    pass


def complete(system, messages, timeout=20):
    api_key = os.getenv("MODEL_API_KEY")
    model = os.getenv("MODEL_NAME")
    base_url = os.getenv(
        "MODEL_BASE_URL",
        "https://api.openai.com/v1",
    ).rstrip("/")

    if not api_key or not model:
        raise ModelUnavailable(
            "Model configuration is incomplete"
        )

    if not isinstance(system, str):
        raise ModelUnavailable("Invalid system prompt")

    if not isinstance(messages, list):
        raise ModelUnavailable("Invalid messages")

    for message in messages:
        if not isinstance(message, dict):
            raise ModelUnavailable("Invalid message")

        if message.get("role") not in {
            "user", "assistant"
        }:
            raise ModelUnavailable("Invalid message role")

        if not isinstance(message.get("content"), str):
            raise ModelUnavailable("Invalid message content")

    try:
        timeout = min(
            float(timeout),
            float(os.getenv("MODEL_TIMEOUT", "20")),
            30.0,
        )

        if timeout <= 0:
            raise ValueError("Invalid timeout")

        response = httpx.post(
            f"{base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": [
                    {
                        "role": "system",
                        "content": system,
                    },
                    *messages,
                ],
                "temperature": 0,
                "max_completion_tokens": 600,
            },
            timeout=timeout,
            follow_redirects=False,
        )

        response.raise_for_status()
        result = response.json()

        choice = result["choices"][0]
        text = choice["message"]["content"]

        if not isinstance(text, str) or not text.strip():
            raise ModelUnavailable("Empty model response")

        if choice.get("finish_reason") != "stop":
            raise ModelUnavailable(
                "Incomplete model response"
            )

        usage = result.get("usage") or {}

        return text.strip(), {
            "input_tokens": int(
                usage.get("prompt_tokens", 0)
            ),
            "output_tokens": int(
                usage.get("completion_tokens", 0)
            ),
        }

    except ModelUnavailable:
        raise

    except httpx.TimeoutException:
        raise ModelUnavailable(
            "Model request timed out"
        ) from None

    except httpx.HTTPStatusError as exc:
        raise ModelUnavailable(
            f"Model HTTP error: {exc.response.status_code}"
        ) from None

    except Exception:
        raise ModelUnavailable(
            "Model request failed"
        ) from None
