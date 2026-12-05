# Org research recorder

Run `./install.sh` from this folder in your dotfiles checkout to install for Codex and Claude Code on macOS or Linux. Requires Python 3.11+ or uv. Select hosts explicitly with `./install.sh codex claude antigravity`. The installed links follow updates to this checkout. Invoke the skill by name in your agent. For automatic use, add “Use org-research-log for substantive research turns and honor off-the-record requests” to the agent's personal instructions.

Local Codex supports handoff by transcript reference. Any agent that can run a command and provide JSON on stdin can submit a turn:

```sh
~/.local/bin/org-research-log submit <<'JSON'
{"source":"claude/session-123","turn_id":"turn-7","user":"Let's compare cold and warm runs separately.","assistant":"We will report separate medians."}
JSON
```

Queued jobs and their error logs live in `~/.local/state/org-research-log/`. Run `~/.local/bin/org-research-log retry` to resume unfinished jobs.

## Choose the model

Run configure.py in this folder. The submitting agent and the DSPy recorder backend are independent.

- Modal: provide your environment's combined Modal proxy token in `RESEARCH_LOG_MODAL_TOKEN` in the worker's launch environment. Run `python3 configure.py modal --model YOUR_ENDPOINT_HOSTNAME` for the shared gateway, or specify your direct endpoint's `--base-url https://HOST/v1 --model moonshotai/Kimi-K3.1-Pro`.
- OpenRouter: provide an OpenRouter-issued key in `OPENROUTER_API_KEY`. Run `python3 configure.py openrouter --model PROVIDER/MODEL` with an ID from its catalog.
- Local or other compatible server: `python3 configure.py endpoint --base-url http://localhost:8000/v1 --model MODEL`. Add `--token-env VARIABLE` if needed.
- Claude Code: `python3 configure.py claude` runs the installed Claude Code CLI in print mode with its local authentication. Add `--model claude-opus-5-5` to pin Opus 5.5 across calling agents. Without a pin, Claude Code selects its default.
- Codex subscription: `python3 configure.py codex` uses the signed-in CLI. This is the fresh-install default.

Inference providers receive submitted text and notebook context. Keep credentials in your local environment or secret store. Jobs and authentication stay outside the notebook repository.

## Notebook history

Use `./install.sh --git-notebook` to use the existing Git repository containing the notebook, or initialize one under `~/org/research-log`, commit the existing note-log.org, and commit future recorder changes to that file. Git needs a configured author name and email. Disable future automatic commits with `git -C ~/org/research-log config --local researchlog.autocommit false`.

History stays local. To share one notebook across machines, use a private remote of your choice and clone it to the notebook path on each machine before enabling history. Pull before recording and reconcile concurrent edits with Git. Publishing and syncing are manual.
