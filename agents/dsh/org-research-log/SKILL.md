---
name: org-research-log
description: Record valuable AI compiler research, completed learning discussions, source code findings, experiments and engineering decisions into the personal Org research notebook.
---

# AI Compiler Research Recorder

## Purpose

Record valuable research knowledge using the existing
org-research-log recorder.

The recorder is responsible for extracting, classifying
and organizing research information.

Do not directly rewrite the research notebook.

## Research scope

Prioritize:

- MLIR dialects, operations, passes and patterns
- Triton compiler, TTIR, TTGIR and lowering
- LLVM IR and GPU code generation
- Enzyme automatic differentiation
- CUDA kernels and GPU architecture
- Compiler source code investigation
- Reproducible build and debugging experience
- Experimental results and research hypotheses
- Technical papers and engineering decisions

## Trigger

Run when the user explicitly asks to:

- Record this research discussion
- 保存科研笔记
- 记录本次学习内容
- 记录实验结果
- 更新科研知识库

Use a completed conversation exchange or a
user-approved research summary.

Do not submit incomplete answers.

## Execution environment

The recorder runs on the remote Linux research server
(智川云, DSH SSH alias `hb01`), NOT on this Windows machine.

Never run a Linux path such as `/root/...` locally, and never
pretend a local command reached the server. Every recorder
command goes through the DSH `ssh_exec` tool:

    ssh_exec(alias="hb01", command="<shell command>")

`hb01` is the SSH alias of the current research server. If the server
or its port changes, update that alias here and in the DSH ssh host
configuration together.

Recorder entry point on the server:

    /root/.local/bin/org-research-log submit

The recorder reads its API credentials from its private
server-local configuration.

Never read, print or transmit the API key or any SSH private key.

## Input protocol

Send a UTF-8 JSON object through standard input. Build it as a
quoted heredoc so the shell performs no expansion and no quote,
newline or `$`/backtick can break the JSON or inject a command:

    cat <<'JSON' | /root/.local/bin/org-research-log submit
    {"source": "...", "turn_id": "...", "user": "...", "assistant": "..."}
    JSON

All four fields are required non-empty strings: `source`,
`turn_id`, `user`, `assistant`. Escape embedded newlines as `\n`
and embedded double quotes as `\"` inside the JSON strings. Do
not assemble the JSON with unquoted shell interpolation or by
`printf`-ing fragments together.

Preserve the original question and completed answer
when available.

When using a summary, identify it as a summary.

Do not fabricate missing experimental results,
measurements, source references or conversation history.

### turn_id rules

- Must identify one conversation turn, never the whole session.
- Preferred: `<session-id>:<message-id>` or `<session-id>/<turn-index>`
  (for example `session-c4221fef-1ab1-435d-ac65-e14a0d333623/m00097`).
- If no turn identifier is available, use a stable hash of the
  conversation content.
- Retrying the same exchange MUST reuse the same `source` and
  `turn_id`: the recorder keys jobs by `uuid5(source, turn_id)`, so
  the same pair reuses the same job file instead of duplicating.

## External Conversation Import

Use this only when the user supplies, or explicitly points to, an
external conversation JSON and asks to import it. Never import a
conversation on your own initiative.

Accepted payload — one JSON object with exactly these four keys:

    {"source": "<origin>", "turn_id": "<turn id>",
     "user": "<question>", "assistant": "<answer>"}

Rules:

1. Every value must be a non-empty string. If a field is missing,
   empty, not a string, or the payload is not a JSON object, stop and
   report exactly which field failed. Never fill a blank field with
   invented text.
2. Preserve `source` and `turn_id` byte-for-byte. If `source` is
   `ChatGPT` (or any other non-DSH origin), keep it exactly that —
   never relabel it as `DeepSeek Harness` or anything else.
3. Do not rewrite, shorten or "clean up" `user`/`assistant`. A
   summary is allowed only when the user asks for one, and it must be
   marked as a summary. Never fabricate content the JSON lacks.
4. Transmit the payload unchanged through a quoted heredoc executed
   on `hb01`:

       cat <<'JSON_IMPORT' | /root/.local/bin/org-research-log submit
       <payload, one JSON line with \n-escaped newlines>
       JSON_IMPORT

   The payload must already be valid JSON: embedded newlines as `\n`,
   embedded double quotes as `\"`. Choose a heredoc delimiter that
   does not appear alone on any payload line; never interpolate the
   payload through shell expansion.
5. Deduplication: the recorder keys jobs by
   `uuid5(source, turn_id)`. Resubmitting the same JSON keeps the same
   `source`/`turn_id` and therefore reuses the same job; never edit
   either field to force a new record.
6. Once submit prints `Queued turn <uuid>`, reuse the normal status
   workflow: poll only that job file every 2 s (max 120 s), report
   `done == true` only from the file, then verify the `note-log.org`
   checksum and the new Git commit. `Queued` is not success.
7. Optional pre-flight without creating a job and without calling the
   model (read-only validation of parsing and transport):

       cat <<'JSON_IMPORT' | python3 -c 'import json,sys; d=json.load(sys.stdin); assert isinstance(d,dict) and set(d)=={"source","turn_id","user","assistant"} and all(isinstance(v,str) and v.strip() for v in d.values()), "invalid payload"; print("payload ok", d["source"], d["turn_id"])'
       <payload>
       JSON_IMPORT

   This only proves the JSON parses and the fields are valid; it does
   not submit anything.

## Workflow

1. Identify the completed research exchange the user asked to record.
2. Exclude credentials, private keys and sensitive data.
3. Confirm remote execution is available (one cheap `ssh_exec`
   on alias `hb01`).
4. Submit the JSON through the heredoc above and capture stdout.
5. Extract the job UUID from the line `Queued turn <uuid>`.
   Queued is not done.
6. Poll only that job file
   `/root/.local/state/org-research-log/<uuid>.json`, reading just
   its `done` flag. Never dump `exchange` or `records` to the user.
   Poll every 2 s for at most 120 s.
7. Report completion only when `done == true`. On timeout report
   "状态未知 / 尚未完成" — not failure. Report failure only when
   there is concrete error evidence (a traceback in the job log).
8. After `done == true`, verify the notebook really changed:
   `md5sum`/size of `note-log.org` and `git log -1` in the
   research-log repo. `done == true` with an unchanged notebook or
   no new commit is a partial success and must be reported as such.

## Status directory

    /root/.local/state/org-research-log/

Per-job files: `<uuid>.json` (with a boolean `done`),
`<uuid>.log` (worker stdout/stderr), `<uuid>.lock`, and
`<uuid>.init`. The submit command returning successfully means
the job was queued, not completed.

Known failure modes (report them, do not edit the recorder or its
job files yourself):

- A job file that already contains `records` but no `done` means
  planning succeeded and the save step died. Read `<uuid>.log` and
  report the traceback; never hand-edit the job, never set `done`.
- `ValueError: a branch needs a distinct, existing parent entry`
  from `capture.py` `capture()` was an upstream bug: the parent
  lookup used `:CUSTOM_ID:` while Idea Book topics only carry `:ID:`.
  It hit turns `110b391f-0908-58e6-9b57-9cd956ec06e1` and
  `14a18853-d840-50ba-b7c7-1f826cdd4723`. It is fixed in this
  workspace by `patches/org-research-log/0001-fix-branch-parent-id.patch`.
  If it reappears after an upstream upgrade, re-apply that patch and
  re-run `python3 -m unittest research-recorder/tests/test_branch_parent.py`.

## Restrictions

- Do not expose API keys or SSH private keys.
- Do not modify recorder source code without approval.
- Do not invent research findings.
- Do not directly edit note-log.org.
- Do not automatically push Git commits.
- Do not claim that queued jobs have completed.
- Do not automatically submit unrelated conversations.
- Do not run a global `retry` over the whole queue; submit or
  retry one exchange at a time.
- Do not delete or rewrite historical job files.
