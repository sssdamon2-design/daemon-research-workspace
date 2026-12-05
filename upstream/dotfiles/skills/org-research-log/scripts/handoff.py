#!/usr/bin/env python3
"""Hand off the current turn by reference. Only read human messages and the completed answer."""
import fcntl
import json
import os
import subprocess
import sys
import time
import uuid
from datetime import datetime
from history import checkpoint
from pathlib import Path

QUEUE = Path.home()/".local/state/org-research-log"
PYTHON = Path.home()/".local/share/org-research-log/venv/bin/python"


def events(path):
    with path.open() as stream:
        for line in stream:
            if line.endswith("\n"):
                yield json.loads(line)


def locate():
    thread = str(uuid.UUID(os.environ["CODEX_THREAD_ID"]))
    sessions = Path(os.environ.get("CODEX_HOME",Path.home()/".codex"))/"sessions"
    path = next(sessions.rglob("*-"+thread+".jsonl"), None)
    if not path:
        raise ValueError("No local transcript for this thread")
    turn = None
    for event in events(path):
        if event["type"]=="event_msg" and event["payload"].get("type")=="task_started":
            turn = str(uuid.UUID(event["payload"]["turn_id"]))
    if not turn:
        raise ValueError("No turn ID in transcript")
    return dict(thread=thread,turn=turn,path=str(path),day=datetime.now().astimezone().date().isoformat())


def exchange(job):
    active = False
    messages = []
    for event in events(Path(job["path"])):
        p = event["payload"]
        if event["type"]=="event_msg" and p.get("type")=="task_started":
            active = p["turn_id"]==job["turn"]
        if not active:
            continue
        if event["type"]=="response_item" and p.get("role")=="user":
            for part in p.get("content",[]):
                value = part.get("text","")
                if value and not value.startswith(("<environment_context>","# AGENTS.md instructions")):
                    messages.append(value)
        if event["type"]=="event_msg" and p.get("turn_id")==job["turn"]:
            if p.get("type")=="turn_aborted":
                return ""
            if p.get("type")=="task_complete":
                answer = p.get("last_agent_message") or ""
                return "\n".join("User: "+m for m in messages)+"\nAssistant: "+answer if messages else ""
    return None


def persist(path, data):
    tmp = path.with_suffix(".tmp-"+uuid.uuid4().hex)
    tmp.write_text(json.dumps(data))
    os.replace(tmp,path)


def run(jobfile):
    from recorder import plan, save, NOTEBOOK
    with jobfile.with_suffix(".lock").open("a") as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            return
        job=json.loads(jobfile.read_text())
        if job.get("done"):
            return
        if "records" not in job:
            for attempt in range(120):
                passage=job.get("exchange") if "exchange" in job else exchange(job)
                if passage is not None:
                    break
                time.sleep(min(10,1+attempt))
            else:
                raise RuntimeError("Turn not complete. Retry after completion.")
            source=job.get("source") or f"Codex thread {job['thread']}, turn {job['turn']}"
            job["records"]=plan(passage,source,job["turn"],job["day"]) if passage else []
            job.pop("exchange",None)
            persist(jobfile,job)
        if job["records"]:
            save(NOTEBOOK,job["records"])
            checkpoint(NOTEBOOK)
        job.pop("records")
        job["done"]=True
        persist(jobfile,job)


def launch(path):
    with path.with_suffix(".log").open("w") as log:
        subprocess.Popen([str(PYTHON),__file__,"worker",str(path)],stdin=subprocess.DEVNULL,
                         stdout=log,stderr=log,start_new_session=True)


if __name__=="__main__":
    os.umask(0o077)
    if sys.argv[1:2]==["worker"]:
        run(Path(sys.argv[2]))
    elif sys.argv[1:]==["retry"]:
        for path in QUEUE.glob("*.json"):
            if not json.loads(path.read_text()).get("done"):
                launch(path)
    elif sys.argv[1:] in ([], ["submit"]):
        if sys.argv[1:]:
            data = json.load(sys.stdin)
            if not isinstance(data, dict) or any(not isinstance(data.get(k), str) or not data[k].strip()
                                                 for k in ("source", "turn_id", "user", "assistant")):
                sys.exit("Expected nonempty source, turn_id, user and assistant strings")
            turn = str(uuid.uuid5(uuid.NAMESPACE_URL, json.dumps([data["source"], data["turn_id"]])))
            job = dict(turn=turn, day=datetime.now().astimezone().date().isoformat(),
                       source=data["source"]+" / "+data["turn_id"],
                       exchange="User: "+data["user"]+"\nAssistant: "+data["assistant"])
        else:
            job=locate()
        QUEUE.mkdir(mode=0o700,parents=True,exist_ok=True)
        path=QUEUE/(job["turn"]+".json")
        with path.with_suffix(".init").open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            if not path.exists():
                persist(path,job)
        launch(path)
        print("Queued turn",job["turn"])
    else:
        sys.exit("Usage: handoff.py [submit|retry]")
