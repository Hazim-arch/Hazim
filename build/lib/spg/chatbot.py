from __future__ import annotations
import threading
import time
from typing import Optional
import requests
from spg.logger import log, dev


class LLMProvider:
    def __init__(self, name: str, model: str, api_key: str | None = None, base_url: str | None = None):
        self.name = name
        self.model = model
        self.api_key = api_key
        self.base_url = base_url

    def format_request(self, system_prompt: str, user_msg: str, image_b64: str | None = None) -> tuple[str, dict, dict]:
        raise NotImplementedError()

    def parse_response(self, data: dict) -> str:
        raise NotImplementedError()


class OpenRouterProvider(LLMProvider):
    def __init__(self, model: str, api_key: str):
        super().__init__("openrouter", model, api_key, "https://openrouter.ai/api/v1")

    def format_request(self, system_prompt: str, user_msg: str, image_b64: str | None = None):
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-OpenRouter-Title": "SPG ChatBot",
        }
        user_content: str | list[dict] = user_msg
        if image_b64:
            user_content = [
                {"type": "text", "text": user_msg},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image_b64}"}},
            ]

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
        }
        return url, headers, payload

    def parse_response(self, data: dict) -> str:
        choices = data.get("choices") or []
        if not choices:
            raise ValueError(f"OpenRouter returned no choices: {str(data)[:300]}")
        return choices[0].get("message", {}).get("content", "")


class GoogleProvider(LLMProvider):
    def __init__(self, model: str, api_key: str):
        super().__init__("google", model, api_key, "https://generativelanguage.googleapis.com/v1beta")

    def format_request(self, system_prompt: str, user_msg: str, image_b64: str | None = None):
        url = f"{self.base_url}/models/{self.model}:generateContent"
        # Passing key via header keeps API keys out of URL/exception logs
        headers = {"Content-Type": "application/json", "x-goog-api-key": self.api_key or ""}
        parts: list[dict] = [{"text": user_msg}]
        if image_b64:
            parts.append({"inlineData": {"mimeType": "image/png", "data": image_b64}})

        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"parts": parts}],
        }
        return url, headers, payload

    def parse_response(self, data: dict) -> str:
        candidates = data.get("candidates", [])
        if not candidates:
            raise ValueError(f"Google returned no candidates: {str(data)[:300]}")
        parts = candidates[0].get("content", {}).get("parts", [])
        if not parts:
            raise ValueError(f"Google returned empty content: {str(data)[:300]}")
        # Join non-thought text parts to support thinking models safely
        text_parts = [p.get("text", "") for p in parts if "text" in p and not p.get("thought")]
        return "".join(text_parts)


class OllamaProvider(LLMProvider):
    def __init__(
        self,
        model: str = "qwen2.5:1.5b",
        vision_model: str = "moondream:latest",
        base_url: str = "http://127.0.0.1:11434",
    ):
        clean_model = model.strip() if isinstance(model, str) and model.strip() else "qwen2.5:1.5b"
        super().__init__("ollama", clean_model, base_url=base_url)
        self.vision_model = (
            vision_model.strip() if isinstance(vision_model, str) and vision_model.strip() else "moondream:latest"
        )

    def format_request(self, system_prompt: str, user_msg: str, image_b64: str | None = None):
        url = f"{self.base_url}/api/chat"
        headers = {"Content-Type": "application/json"}

        msg: dict = {"role": "user", "content": user_msg}
        if image_b64:
            msg["images"] = [image_b64]  # Fixed: attach base64 image for Ollama vision models

        active_model = self.vision_model if image_b64 else self.model
        sys_prompt = system_prompt
        if not image_b64:
            sys_prompt += (
                "\nIMPORTANT: All coordinates MUST be plain integers (e.g., [100, 200]). "
                "NEVER output placeholder strings like '{A.x}'."
            )

        payload = {
            "model": active_model,
            "messages": [{"role": "system", "content": sys_prompt}, msg],
            "stream": False,
            "keep_alive": "30m",
            "options": {
                "num_ctx": 2048,
                "num_predict": 450,
                "temperature": 0.3,
            },
        }
        return url, headers, payload

    def parse_response(self, data: dict) -> str:
        return data.get("message", {}).get("content", "")


class ChatBot:
    TIMEOUT = 180

    def __init__(self, providers: list[LLMProvider], system_prompt: str):
        if not providers:
            raise ValueError("ChatBot: at least one provider is required")
        self.providers = providers
        self.system_prompt = system_prompt

        self._state = "idle"
        self._last_reply: Optional[str] = None
        self._last_error: Optional[str] = None
        self._lock = threading.Lock()
        dev.debug("ChatBot ready with providers: %s", [p.name for p in self.providers])

    def ask(self, msg: str, image_b64: str | None = None) -> bool:
        with self._lock:
            if self._state == "loading":
                log.warning("ChatBot.ask: already loading; ignoring")
                return False
            self._state = "loading"
            self._last_reply = None
            self._last_error = None

        threading.Thread(target=self._background_worker, args=(msg, image_b64), daemon=True).start()
        return True

    def _background_worker(self, msg: str, image_b64: str | None = None) -> None:
        try:
            reply = self._execute_providers(msg, image_b64)
            with self._lock:
                self._last_reply = reply
                self._state = "ready"
        except Exception as e:
            with self._lock:
                self._last_error = str(e)
                self._state = "error"

    def ask_sync(self, msg: str, image_b64: str | None = None) -> str:
        """Synchronous version for OCR/Whiteboard workers (does not clobber async UI state)."""
        return self._execute_providers(msg, image_b64)

    def last_msg(self) -> Optional[str]:
        with self._lock:
            msg = self._last_reply
            if msg is not None:
                self._last_reply = None
                if self._state == "ready":
                    self._state = "idle"
            return msg

    def current_state(self) -> str:
        with self._lock:
            return self._state

    def last_error(self) -> Optional[str]:
        with self._lock:
            return self._last_error

    def _execute_providers(self, msg: str, image_b64: str | None = None) -> str:
        errors = []
        for provider in self.providers:
            for attempt in range(2):
                try:
                    url, headers, payload = provider.format_request(self.system_prompt, msg, image_b64)
                    r = requests.post(url, headers=headers, json=payload, timeout=self.TIMEOUT)

                    if r.status_code == 429:
                        if attempt == 0:
                            log.info("ChatBot: %s rate limited, waiting 3s...", provider.name)
                            time.sleep(3)
                            continue
                        raise RuntimeError("Rate limited (429)")

                    if r.status_code >= 400:
                        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")

                    reply = provider.parse_response(r.json())
                    if not reply or not reply.strip():
                        raise ValueError("Empty response from model")

                    return reply
                except Exception as e:
                    dev.warning("ChatBot: %s failed: %s", provider.name, e)
                    errors.append(f"{provider.name}: {e}")
                    break

        raise RuntimeError("All providers failed:\n" + "\n".join(errors))
