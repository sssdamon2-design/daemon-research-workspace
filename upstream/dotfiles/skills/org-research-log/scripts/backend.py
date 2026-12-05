"""Select the recorder's inference backend using user-local configuration."""
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

import requests
from dspy.lm15 import Message, Response, TextPart, Usage


def chat_messages(request):
    def text(parts):
        return "".join(part.text for part in parts if isinstance(part, TextPart))

    system = request.system or ""
    return [
        {"role": "system", "content": system if isinstance(system, str) else text(system)},
        *({"role": msg.role, "content": text(msg.parts)} for msg in request.messages),
    ]


def completion(model, answer, inputs, outputs, response_id=None):
    return Response(id=response_id, model=model, message=Message.assistant([TextPart(answer)]),
                    finish_reason="stop", usage=Usage(input_tokens=inputs, output_tokens=outputs,
                                                      total_tokens=inputs + outputs))


class EndpointEngine:
    def __init__(self, config):
        self.base = config["base_url"].rstrip("/")
        parsed = urlsplit(self.base)
        if parsed.scheme != "https" and not (parsed.scheme == "http" and parsed.hostname in ("localhost", "127.0.0.1", "::1")):
            raise ValueError("Use HTTPS for remote recorder endpoints")
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("Keep credentials and query parameters out of base_url")
        self.name = config["model"]
        self.headers = {key: os.environ[var] for key, var in config.get("header_env", {}).items()}
        token_var = config.get("bearer_env")
        if token_var and os.environ.get(token_var):
            self.headers["Authorization"] = "Bearer " + os.environ[token_var]
        elif filename := config.get("bearer_file"):
            self.headers["Authorization"] = "Bearer " + Path(filename).expanduser().read_text().strip()
        elif token_var:
            raise ValueError(f"Export {token_var} before starting the recorder")

    def complete(self, request):
        response = requests.post(self.base + "/chat/completions", headers=self.headers,
                                 json={"model": self.name, "messages": chat_messages(request), "stream": False},
                                 timeout=(10, 180), allow_redirects=False)
        if response.status_code != 200:
            raise RuntimeError(f"Recorder endpoint returned HTTP {response.status_code}")
        data = response.json()
        choice = data["choices"][0]
        if choice.get("finish_reason") == "length":
            raise ValueError("Recorder endpoint truncated its response")
        answer = choice["message"]["content"]
        counts = data.get("usage") or {}
        inputs, outputs = counts.get("prompt_tokens", 0), counts.get("completion_tokens", 0)
        return completion(self.name, answer, inputs, outputs, data.get("id"))


def engine_config():
    path = Path.home()/".config/org-research-log/backend.json"
    return json.loads(path.read_text()) if path.exists() else {"backend": "codex"}
