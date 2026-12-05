#!/usr/bin/env python3
"""Choose the recorder model independently of the calling agent."""
import argparse
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("provider", choices=["codex", "claude", "modal", "openrouter", "endpoint"])
parser.add_argument("--model", help="Provider's exact model ID")
parser.add_argument("--base-url", help="OpenAI-compatible API root, including /v1")
parser.add_argument("--token-env", help="Environment variable holding this provider's API credential")
args = parser.parse_args()
config = {"backend": args.provider}
if args.provider not in ("codex", "claude"):
    defaults = {
        "modal": ("https://inference.us-west.modal.direct/v1", "RESEARCH_LOG_MODAL_TOKEN"),
        "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
        "endpoint": (None, None),
    }
    url, token = defaults[args.provider]
    if not args.model or not (args.base_url or url):
        parser.error("supply --model and a provider API root")
    config = dict(backend="endpoint", model=args.model, base_url=args.base_url or url)
    if args.token_env or token:
        config["bearer_env"] = args.token_env or token
elif args.provider == "claude" and args.model and not (args.base_url or args.token_env):
    config["model"] = args.model
elif args.model or args.base_url or args.token_env:
    parser.error("CLI backends use their local CLI configuration")
path = Path.home()/".config/org-research-log/backend.json"
path.parent.mkdir(parents=True, exist_ok=True)
with NamedTemporaryFile("w", dir=path.parent, delete=False) as stream:
    json.dump(config, stream, indent=2)
    stream.write("\n")
os.replace(stream.name, path)
print("Recorder backend configured:", args.provider, config.get("model", ""))
