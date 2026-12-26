import json
import urllib.request
import urllib.error

from core.config import (
    OLLAMA_BASE_URL,
    MODEL_NAME,
    REQUEST_TIMEOUT
)


class OllamaLLMProvider:

    def __init__(self):

        self.base_url = OLLAMA_BASE_URL.rstrip("/")
        self.model = MODEL_NAME
        self.timeout = REQUEST_TIMEOUT

        self.max_retries = 3
        self.num_predict = 4096
        self.num_ctx = 8192
        self.temperature = 0.1

    def check_connection(self):

        url = f"{self.base_url}/api/tags"

        try:

            with urllib.request.urlopen(
                url,
                timeout=10
            ) as response:

                result = json.loads(
                    response.read().decode("utf-8")
                )

            models = [
                item["name"]
                for item in result.get("models", [])
            ]

            return self.model in models

        except Exception:

            return False

    def generate(self, prompt):

        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Prompt cannot be empty")

        url = f"{self.base_url}/api/chat"

        last_error = None
        current_prompt = prompt

        for attempt in range(1, self.max_retries + 1):

            payload = {
                "model": self.model,
                "messages": [
                    {
                        "role": "user",
                        "content": current_prompt
                    }
                ],
                "stream": False,
                "think": False,
                "format": "json",
                "options": {
                    "num_predict": self.num_predict,
                    "num_ctx": self.num_ctx,
                    "temperature": self.temperature
                }
            }

            data = json.dumps(payload).encode("utf-8")

            request = urllib.request.Request(
                url,
                data=data,
                headers={
                    "Content-Type": "application/json"
                },
                method="POST"
            )

            try:

                with urllib.request.urlopen(
                    request,
                    timeout=self.timeout
                ) as response:

                    result = json.loads(
                        response.read().decode("utf-8")
                    )

                # Validate Ollama response
                if not isinstance(result, dict):

                    raise ValueError(
                        "Invalid Ollama response structure"
                    )

                # Detect server-side errors
                if result.get("error"):

                    raise RuntimeError(
                        f"Ollama error: {result['error']}"
                    )

                # Detect truncated output
                if result.get("done_reason") == "length":

                    raise ValueError(
                        "Ollama output truncated: "
                        "token limit reached"
                    )

                # Extract assistant message
                message = result.get("message")

                if not isinstance(message, dict):

                    raise ValueError(
                        "Ollama response has no valid message"
                    )

                content = message.get("content", "")

                # Validate message content
                if not isinstance(content, str):

                    raise ValueError(
                        "Invalid response content type"
                    )

                if not content.strip():

                    raise ValueError(
                        "Ollama returned empty content"
                    )

                # Validate JSON returned by the model
                parsed_content = json.loads(content)

                if not isinstance(parsed_content, dict):

                    raise ValueError(
                        "Ollama must return a JSON object"
                    )

                return content

            # Handle HTTP errors with detailed response
            except urllib.error.HTTPError as error:

                details = error.read().decode(
                    "utf-8",
                    errors="replace"
                )

                print("\n[OLLAMA HTTP ERROR]")
                print(f"Status code: {error.code}")
                print(f"Reason: {error.reason}")
                print(f"Details: {details}")
                print(f"Model: {self.model}")
                print(f"Prompt length: {len(current_prompt)}")
                print(f"Context size: {self.num_ctx}")
                print(f"Output limit: {self.num_predict}")

                raise RuntimeError(
                    f"Ollama HTTP {error.code}: {details}"
                ) from error

            # Handle connection errors
            except urllib.error.URLError as error:

                raise RuntimeError(
                    f"Ollama connection failed: {error}"
                ) from error

            # Handle timeout errors
            except TimeoutError as error:

                raise RuntimeError(
                    f"Ollama request timed out after "
                    f"{self.timeout} seconds"
                ) from error

            # Retry invalid or incomplete JSON
            except ValueError as error:

                last_error = str(error)

                print(
                    f"[OLLAMA] Invalid response "
                    f"({attempt}/{self.max_retries})"
                )

                print(f"[OLLAMA] Error: {last_error}")

                if attempt < self.max_retries:

                    print(
                        "[OLLAMA] Retrying generation..."
                    )

                    current_prompt = (
                        prompt
                        + "\n\nIMPORTANT:"
                        + "\nThe previous response was invalid "
                          "or incomplete."
                        + "\nReturn exactly one complete "
                          "valid JSON object."
                        + "\nKeep your response concise."
                        + "\nInclude all required fields."
                        + "\nDo not truncate source code."
                        + "\nDo not include Markdown."
                        + "\nDo not include explanations "
                          "outside JSON."
                    )

        raise RuntimeError(
            f"Ollama failed after {self.max_retries} attempts. "
            f"Last error: {last_error}"
        )