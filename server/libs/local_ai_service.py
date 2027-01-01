from __future__ import annotations

import json
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from loguru import logger

from libs.custom_effects import generate_local_variations, patterns_for_category, sanitize_definition
from libs.secret_store import SecretStore

_LM_STUDIO_URLS = (
    "http://127.0.0.1:1235/v1",
    "http://127.0.0.1:1234/v1",
)
_OLLAMA_TAGS_URL = "http://127.0.0.1:11434/api/tags"
_OLLAMA_CHAT_URL = "http://127.0.0.1:11434/api/chat"
_GROK_RESPONSES_URL = "https://api.grok.com/v1/responses"
_GROK_MODEL = "grok-4.7"
_REQUEST_TIMEOUT = 45
_GROK_TIMEOUT = 60
_SKIP_MODEL_MARKERS = ("embed", "embedding", "nomic")
_PREFERRED_MODEL_MARKERS = ("qwen", "llama", "mistral", "gemma", "phi", "instruct", "chat")
_SPECIALIST_MODEL_MARKERS = ("cyber", "security", "lily", "seneca", "baron")


class LocalAIService:
    """Generate effect variations with Grok, then a local OpenAI-compatible or Ollama server."""

    def __init__(self, secret_store: SecretStore | None = None) -> None:
        self._secret_store = secret_store or SecretStore()

    def generate_variations(self, description: str, category: str) -> dict:
        """Return three sanitized variations, using Grok or local AI when they produce usable JSON."""
        prompt = self._build_prompt(description, category)
        ai_result = self._try_grok(prompt) or self._try_local_ai(prompt)
        variations = []
        parsed = []
        source = "local_generator"
        model = None

        if ai_result is not None:
            parsed = self._parse_variations(ai_result["content"], category, description)
            if parsed:
                variations = parsed
                source = ai_result.get("source", "local_ai")
                model = ai_result["model"]

        if len(variations) < 3:
            fallback = generate_local_variations(description, category)
            for variation in fallback:
                if len(variations) >= 3:
                    break
                if variation and variation["name"] not in {item["name"] for item in variations}:
                    variations.append(variation)
            if source in {"grok", "local_ai"} and len(variations) > len(parsed):
                source = "mixed"
            elif source not in {"grok", "local_ai"}:
                source = "local_generator"

        return {
            "variations": variations[:3],
            "source": source,
            "model": model,
        }

    def _try_grok(self, prompt: str) -> dict | None:
        """Call the Grok Responses API when an API key is configured."""
        api_key = self._secret_store.get_grok_api_key()
        if not api_key:
            return None

        body = {
            "model": _GROK_MODEL,
            "instructions": "You design LED strip effects. Reply with JSON only.",
            "input": prompt,
            "temperature": 0.7,
            "max_output_tokens": 1800,
            "store": False,
            "text": {"format": {"type": "json_object"}},
        }
        payload = self._post_json(
            _GROK_RESPONSES_URL,
            body,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=_GROK_TIMEOUT,
        )
        content = self._grok_output_text(payload) if payload else None
        if content and self._extract_json(content) is not None:
            return {"content": content, "model": payload.get("model") or _GROK_MODEL, "source": "grok"}
        if content:
            logger.warning("Grok returned text that was not usable effect JSON.")
        return None

    @staticmethod
    def _grok_output_text(payload: dict) -> str | None:
        """Extract visible text from a Grok Responses API payload."""
        output_text = payload.get("output_text")
        if isinstance(output_text, str) and output_text.strip():
            return output_text.strip()

        chunks = [
            str(part["text"])
            for item in payload.get("output") or []
            if isinstance(item, dict) and item.get("type") == "message"
            for part in item.get("content") or []
            if isinstance(part, dict) and part.get("type") in {"output_text", "text"} and part.get("text")
        ]
        text = "\n".join(chunks).strip()
        return text or None

    def _try_local_ai(self, prompt: str) -> dict | None:
        """Call the first reachable local AI server that returns text."""
        for base_url in _LM_STUDIO_URLS:
            models = self._list_openai_models(base_url)
            for model in models:
                content = self._chat_openai(base_url, model, prompt)
                if content and self._extract_json(content) is not None:
                    return {"content": content, "model": model, "source": "local_ai"}

        ollama_models = self._list_ollama_models()
        for model in ollama_models:
            content = self._chat_ollama(model, prompt)
            if content:
                return {"content": content, "model": model, "source": "local_ai"}

        return None

    def _list_openai_models(self, base_url: str) -> list[str]:
        """Return chat model ids from an OpenAI-compatible local server."""
        payload = self._get_json(f"{base_url}/models")
        if not payload:
            return []

        model_ids = [item.get("id", "") for item in payload.get("data", []) if item.get("id")]
        return self._rank_models(model_ids)

    def _list_ollama_models(self) -> list[str]:
        """Return Ollama model names when a local Ollama server is running."""
        payload = self._get_json(_OLLAMA_TAGS_URL)
        if not payload:
            return []
        model_ids = [item.get("name", "") for item in payload.get("models", []) if item.get("name")]
        return self._rank_models(model_ids)

    def _rank_models(self, model_ids: list[str]) -> list[str]:
        """Prefer general chat models over embeddings or unrelated specialist models."""
        usable = [
            model_id
            for model_id in model_ids
            if not any(marker in model_id.lower() for marker in _SKIP_MODEL_MARKERS)
        ]
        preferred = [
            model_id
            for model_id in usable
            if any(marker in model_id.lower() for marker in _PREFERRED_MODEL_MARKERS)
            and not any(marker in model_id.lower() for marker in _SPECIALIST_MODEL_MARKERS)
        ]
        remaining = [
            model_id
            for model_id in usable
            if model_id not in preferred
            and not any(marker in model_id.lower() for marker in _SPECIALIST_MODEL_MARKERS)
        ]
        return [*preferred, *remaining][:2]

    def _chat_openai(self, base_url: str, model: str, prompt: str) -> str | None:
        """Send a chat completion request to an OpenAI-compatible local server."""
        body = {
            "model": model,
            "temperature": 0.7,
            "max_tokens": 1800,
            "messages": [
                {
                    "role": "system",
                    "content": "You design LED strip effects. Reply with JSON only.",
                },
                {"role": "user", "content": prompt},
            ],
        }
        payload = self._post_json(f"{base_url}/chat/completions", body)
        if not payload:
            return None

        try:
            message = payload["choices"][0]["message"]
        except (KeyError, IndexError, TypeError):
            logger.warning(f"Local AI response from {model} did not include a chat message.")
            return None

        content = (message.get("content") or "").strip()
        if content:
            return content

        reasoning = (message.get("reasoning_content") or "").strip()
        return reasoning or None

    def _chat_ollama(self, model: str, prompt: str) -> str | None:
        """Send a chat request to a local Ollama server."""
        body = {
            "model": model,
            "stream": False,
            "messages": [
                {
                    "role": "system",
                    "content": "You design LED strip effects. Reply with JSON only.",
                },
                {"role": "user", "content": prompt},
            ],
        }
        payload = self._post_json(_OLLAMA_CHAT_URL, body)
        if not payload:
            return None
        message = payload.get("message") or {}
        content = (message.get("content") or "").strip()
        return content or None

    def _build_prompt(self, description: str, category: str) -> str:
        """Build the generation prompt for three effect variations."""
        patterns = ", ".join(patterns_for_category(category))
        return (
            "Create 3 different LED strip effect variations for this request.\n"
            f"User description: {description}\n"
            f"Category: {category}\n"
            f"Allowed patterns: {patterns}\n"
            "Return JSON with this shape:\n"
            '{"variations":[{"name":"Short Name","summary":"One sentence","pattern":"allowed_pattern",'
            '"colors":[[r,g,b],[r,g,b]],"speed":40,"intensity":0.8,"density":0.4,"width":6,'
            '"reverse":false,"audio_reactive":false}]}\n'
            "Rules: exactly 3 variations, different patterns or motion, RGB values 0-255, "
            "speed 1-100, intensity 0.1-1, density 0.05-1, width 1-40. "
            "Music category variations must react to audio. "
            "Do not include markdown."
        )

    def _parse_variations(self, content: str, category: str, description: str) -> list[dict]:
        """Extract and sanitize up to three variations from model text."""
        payload = self._extract_json(content)
        if payload is None:
            return []

        raw_variations = payload.get("variations") if isinstance(payload, dict) else payload
        if not isinstance(raw_variations, list):
            return []

        variations = []
        for index, raw in enumerate(raw_variations):
            sanitized = sanitize_definition(raw, category, description, f"Variation {index + 1}")
            if sanitized is not None:
                variations.append(sanitized)
            if len(variations) == 3:
                break
        return variations

    def _extract_json(self, content: str):
        """Parse a JSON object or array from model text."""
        text = content.strip()
        fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
        if fenced:
            text = fenced.group(1).strip()

        for candidate in (text, self._slice_json(text)):
            if not candidate:
                continue
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                continue
        return None

    @staticmethod
    def _slice_json(text: str) -> str | None:
        """Return the first JSON object or array substring."""
        starts = [index for index in (text.find("{"), text.find("[")) if index >= 0]
        if not starts:
            return None
        start = min(starts)
        end_object = text.rfind("}")
        end_array = text.rfind("]")
        end = max(end_object, end_array)
        if end <= start:
            return None
        return text[start:end + 1]

    def _get_json(self, url: str) -> dict | None:
        """GET JSON from a local server, returning None when it is unavailable."""
        request = Request(url, method="GET")
        try:
            with urlopen(request, timeout=2) as response:
                return json.loads(response.read().decode("utf-8"))
        except (URLError, HTTPError, TimeoutError, json.JSONDecodeError, OSError):
            return None

    def _post_json(self, url: str, body: dict, headers: dict | None = None, timeout: int = _REQUEST_TIMEOUT) -> dict | None:
        """POST JSON, returning None on failure. Authorization headers are never logged."""
        request_headers = {"Content-Type": "application/json"}
        if headers:
            request_headers.update(headers)
        request = Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers=request_headers,
            method="POST",
        )
        try:
            with urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            logger.warning(f"AI request failed for {url} with status {error.code}.")
            return None
        except (URLError, TimeoutError, json.JSONDecodeError, OSError) as error:
            logger.warning(f"AI request failed for {url}: {error}")
            return None
