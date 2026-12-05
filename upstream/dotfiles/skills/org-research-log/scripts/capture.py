#!/usr/bin/env python3
"""Record selected chat evidence and its paper/idea updates in an Org notebook."""

import argparse
import fcntl
import json
import os
import re
import sys
import tempfile
import uuid
from datetime import date
from pathlib import Path


DAILY = "Daily progress"
PAPERS = "Paper notes"
IDEAS = "Idea Book of Vimarsh Sathia"
NOTEBOOK = Path.home() / "org/research-log/note-log.org"
EMPTY = (
    "#+title: Research notebook of Vimarsh Sathia\n#+startup: overview\n\n"
    f"* {DAILY}\n\n* {PAPERS}\n\n* {IDEAS}\n"
)
KINDS = {"result", "decision", "progress", "hypothesis", "idea", "question", "correction"}
FIELDS = {"key", "date", "kind", "title", "note", "source", "quote", "papers", "ideas"}


def string(value, label, multiline=False):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} needs text")
    if not multiline and len(value.splitlines()) != 1:
        raise ValueError(f"{label} must fit on one line")
    return value if multiline else value.strip()


def topic_drawer(section, title):
    identity = f"org-research-log/{section}/{title.casefold()}"
    return [":PROPERTIES:", f":ID: {uuid.uuid5(uuid.NAMESPACE_URL, identity)}", ":END:"]


def id_links(line):
    return re.sub(r"\[\[#(rl-[a-z0-9-]+)\]", r"[[id:\1]", line)


def migrate(lines):
    """Upgrade the recorder's original format in place, preserving custom anchors and quotes."""
    section = None
    upgraded = []
    for i, line in enumerate(lines):
        upgraded.append(line if line.startswith(":") else id_links(line))
        if line.startswith("* "):
            section = line[2:]
        elif section == DAILY and line.startswith(":CUSTOM_ID: rl-"):
            node_id = line.replace(":CUSTOM_ID:", ":ID:", 1)
            if lines[i-1] == ":PROPERTIES:" and lines[i+1:i+2] != [node_id]:
                upgraded.append(node_id)
        elif section in (IDEAS, PAPERS) and line.startswith("** "):
            if lines[i+1:i+2] != [":PROPERTIES:"]:
                upgraded.extend(topic_drawer(section, line[3:]))
    lines[:] = upgraded


def group_bounds(lines, section, group):
    """Find or insert a second-level headline. Days descend and topics sort by name."""
    first = lines.index(f"* {section}") + 1
    end = next((i for i in range(first, len(lines)) if lines[i].startswith("* ")), len(lines))
    headers = [i for i in range(first, end) if lines[i].startswith("** ")]
    target = group.casefold()
    for index, start in enumerate(headers):
        name = lines[start][3:].casefold()
        if name == target:
            stop = headers[index + 1] if index + 1 < len(headers) else end
            body = start + 1
            if lines[body:body+1] == [":PROPERTIES:"]:
                body = lines.index(":END:", body, stop) + 1
            return body, stop
        if (section == DAILY and name < target) or (section != DAILY and name > target):
            end = start
            break
    drawer = [] if section == DAILY else topic_drawer(section, group)
    lines[end:end] = [f"** {group}", *drawer, ""]
    return end + len(drawer) + 1, end + len(drawer) + 2


def update_view(lines, section, group, takeaway, day, link):
    start, end = group_bounds(lines, section, group)
    bullet = f"- [{day:%Y-%m-%d %a}] {takeaway} {link}"
    for i in range(start, end):
        if lines[i].endswith(" " + link):
            lines[i] = bullet
            return
    # Backfilled observations belong below newer evidence.
    position = start
    while (
        position < end
        and lines[position].startswith("- [")
        and lines[position][3:13] > day.isoformat()
    ):
        position += 1
    lines.insert(position, bullet)


def capture(lines, item):
    if not isinstance(item, dict) or item.keys() - FIELDS:
        raise ValueError("each record must be an object with the fields described in SKILL.md")
    key = string(item.get("key"), "key")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", key):
        raise ValueError("use lowercase letters, digits, and single hyphens in key")
    day = date.fromisoformat(string(item.get("date"), "date"))
    kind = string(item.get("kind"), "kind")
    if kind not in KINDS:
        raise ValueError(f"unknown kind {kind!r}")
    title = string(item.get("title"), "title")
    source = string(item.get("source"), "source")
    note = string(item.get("note"), "note", multiline=True)
    anchor = f"rl-{key}"
    marker = f":CUSTOM_ID: {anchor}"
    entry = [f"*** {title}  :{kind}:", ":PROPERTIES:", marker, f":ID: {anchor}", f":SOURCE: {source}", ":END:"]
    entry.extend("  " + id_links(line) for line in note.splitlines())
    if "quote" in item:
        quote = string(item["quote"], "quote", multiline=True)
        entry.append("")
        entry.extend(": " + line for line in quote.splitlines())

    start, end = group_bounds(lines, DAILY, day.isoformat())
    if marker in lines:
        pos = lines.index(marker) - 2
        limit = next((i for i in range(pos + 1, end) if lines[i].startswith("*** ")), end)
        existing = "\n".join(lines[pos:limit]).rstrip("\n")
        if pos < start or pos >= end or existing != "\n".join(entry):
            raise ValueError(f"{anchor} already identifies different evidence. Give a correction its own key.")
    else:
        separator = [""] if start < end and lines[start] else []
        lines[start:start] = entry + separator

    link = f"[[id:{anchor}][evidence]]"
    for field, section in (("papers", PAPERS), ("ideas", IDEAS)):
        updates = item.get(field, {})
        if not isinstance(updates, dict):
            raise ValueError(f"{field} must map titles to one-sentence updates")
        for title, takeaway in updates.items():
            title = string(title, "topic")
            if field == "ideas" and isinstance(takeaway, dict):
                if takeaway.keys() != {"summary", "from", "reason"}:
                    raise ValueError("a branch needs summary, from, and reason")
                parent = string(takeaway["from"], "parent entry ID")
                reason = string(takeaway["reason"], "reason for branching")
                if parent == anchor or f":ID: {parent}" not in lines:
                    raise ValueError("a branch needs a distinct, existing parent entry")
                origin = f"Branched from [[id:{parent}][original entry]]. {reason}"
                first, last = group_bounds(lines, IDEAS, title)
                for i in range(first - 1, 0, -1):
                    if lines[i].startswith("** "):
                        break
                    if lines[i] == f":ID: {parent}":
                        raise ValueError("an idea cannot branch from itself")
                prior = [line for line in lines[first:last] if line.startswith("Branched from ")]
                if prior and prior != [origin]:
                    raise ValueError("this idea already has a different origin")
                if not prior:
                    lines[last:last] = [origin, ""]
                takeaway = takeaway["summary"]
            update_view(lines, section, title, id_links(string(takeaway, "update")), day, link)
    return anchor


def save(path, items):
    path = path.resolve()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    # Lock the directory inode. The notebook inode changes on every atomic replacement.
    directory_fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(directory_fd, fcntl.LOCK_EX)
        old = path.read_text(encoding="utf-8") if path.exists() else EMPTY
        lines = old.splitlines()
        for section in (DAILY, PAPERS, IDEAS):
            if lines.count(f"* {section}") != 1:
                raise ValueError(f"expected exactly one '* {section}' heading in {path}")
        migrate(lines)
        anchors = [capture(lines, item) for item in items]
        new = "\n".join(lines) + "\n"
        if new != old:
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8") as tmp:
                try:
                    tmp.write(new)
                    tmp.flush()
                    os.fsync(tmp.fileno())
                    os.replace(tmp.name, path)
                finally:
                    Path(tmp.name).unlink(missing_ok=True)
        return anchors
    finally:
        os.close(directory_fd)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, default=NOTEBOOK, help="Org notebook path")
    args = parser.parse_args()
    try:
        data = json.load(sys.stdin)
        anchors = save(args.file.expanduser(), data if isinstance(data, list) else [data])
    except (OSError, ValueError) as error:
        sys.exit(str(error))
    for anchor in anchors:
        print(f"{args.file}::#{anchor}")


if __name__ == "__main__":
    main()
