#!/usr/bin/env python3
"""TikTok script review helper for Claude Code (see scenarios/tiktok/README.md).

  hook                      PostToolUse hook: reads the event JSON on stdin; when a
                            TikTok script was written or edited and is not reviewed,
                            tells Claude to hand it to the tiktok-script-editor agent
  stamp FILE...             mark FILE as reviewed (the agent runs this after saving)
  check FILE...             is FILE a TikTok script, and is it reviewed?
  pending [DIR] [--all]     list TikTok scripts not reviewed yet (--all: every one)

A file counts as a TikTok script when it is .md/.markdown/.txt/.fountain, its name
does not start with README, SKILL, CLAUDE, AGENTS, CHANGELOG, LICENSE, "_" or ".",
and either its frontmatter says `platform: tiktok`, or (with no `platform:` at all) a folder or the file name
contains "tiktok". A `platform:` naming anything else always wins: not TikTok.

"Reviewed" means the last line is a stamp whose hash matches the current text, so
any later change to the script makes it unreviewed again.
"""
import datetime
import hashlib
import json
import os
import re
import sys

AGENT = "tiktok-script-editor"
EXTS = {".md", ".markdown", ".txt", ".fountain"}
SKIP_DIRS = {".git", ".claude", "node_modules", ".venv", "venv", "__pycache__"}
NOT_SCRIPTS = ("readme", "skill.", "claude.", "agents.", "changelog", "license", "_", ".")
STAMP_LINE = re.compile(r"^\s*<!--\s*tiktok-review:.*-->\s*$")
STAMP_HASH = re.compile(r"<!--\s*tiktok-review:.*?\b([0-9a-f]{12})\s*-->")


def project_root(cwd=None):
    return os.path.abspath(os.environ.get("CLAUDE_PROJECT_DIR") or cwd or os.getcwd())


def read(path):
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        return f.read()


def lines_of(text):
    return text.lstrip("﻿").replace("\r\n", "\n").replace("\r", "\n").split("\n")


def frontmatter_platform(text):
    lines = lines_of(text)
    if not lines or lines[0].strip() != "---":
        return None
    for line in lines[1:60]:
        if line.strip() in ("---", "..."):
            break
        m = re.match(r"\s*platform\s*:\s*(.*?)\s*(#.*)?$", line, re.I)
        if m:
            return m.group(1).strip("'\" ").lower()
    return None


def path_parts(path, root):
    ap = os.path.abspath(path)
    try:
        rel = os.path.relpath(ap, root)
    except ValueError:
        rel = ".."
    if rel == ".." or rel.startswith(".." + os.sep):
        # outside the project: only the nearest folders say what the file is
        return ap.split(os.sep)[-3:]
    return rel.split(os.sep)


def is_tiktok_script(path, root, text=None):
    name = os.path.basename(path)
    if os.path.splitext(name)[1].lower() not in EXTS:
        return False
    if name.lower().startswith(NOT_SCRIPTS):
        return False
    parts = path_parts(path, root)
    if any(p in SKIP_DIRS for p in parts[:-1]):
        return False
    if text is None:
        try:
            text = read(path)
        except OSError:
            return False
    platform = frontmatter_platform(text)
    if platform:
        return "tiktok" in platform
    return any("tiktok" in p.lower() for p in parts)


def digest(text):
    body = [l.rstrip() for l in lines_of(text) if not STAMP_LINE.match(l)]
    return hashlib.sha256("\n".join(body).strip("\n").encode("utf-8")).hexdigest()[:12]


def is_reviewed(text):
    found = STAMP_HASH.findall(text)
    return bool(found) and found[-1] == digest(text)


def stamp(path):
    text = read(path)
    kept = [l for l in lines_of(text) if not STAMP_LINE.match(l)]
    body = "\n".join(kept).rstrip()
    line = "<!-- tiktok-review: %s · %s -->" % (datetime.date.today().isoformat(), digest(text))
    new = body + "\n\n" + line + "\n"
    assert is_reviewed(new)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(new)
    return line


def shown(path, root):
    ap = os.path.abspath(path)
    rel = os.path.relpath(ap, root) if ap.startswith(root + os.sep) else ap
    return rel


def run_hook():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    if data.get("agent_type") == AGENT:
        return 0  # the editor's own saves; it stamps the file when it is done
    if data.get("tool_name") not in ("Write", "Edit", "MultiEdit"):
        return 0
    tool_input = data.get("tool_input") or {}
    path = tool_input.get("file_path") or tool_input.get("path")
    if not path:
        return 0
    cwd = data.get("cwd") or os.getcwd()
    if not os.path.isabs(path):
        path = os.path.join(cwd, path)
    if not os.path.isfile(path):
        return 0
    root = project_root(cwd)
    text = read(path)
    if not is_tiktok_script(path, root, text) or is_reviewed(text):
        return 0
    where = shown(path, root)
    message = (
        "TikTok script changed and not reviewed yet: %s\n"
        "Project rule: every new or changed TikTok script goes through the `%s` subagent. "
        "When you have finished your own edits to this file in this turn, delegate to `%s` "
        "with the file path (one call per script; independent scripts may run in parallel). "
        "If this edit applied wording the user explicitly asked for, tell the agent to keep it. "
        "Do not review the script yourself instead, and do not skip this unless the user said not "
        "to review it. Afterwards give the user the agent's short report (in Georgian)."
    ) % (where, AGENT, AGENT)
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                             "additionalContext": message}}, ensure_ascii=False))
    return 0


def run_pending(args):
    show_all = "--all" in args
    dirs = [a for a in args if a != "--all"] or ["."]
    root = project_root()
    for top in dirs:
        top = os.path.abspath(top)
        if os.path.isfile(top):
            candidates = [top]
        else:
            candidates = []
            for dirpath, dirnames, filenames in os.walk(top):
                dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
                candidates += [os.path.join(dirpath, f) for f in sorted(filenames)]
        for path in candidates:
            try:
                text = read(path)
            except OSError:
                continue
            if is_tiktok_script(path, root, text) and (show_all or not is_reviewed(text)):
                print(shown(path, root))
    return 0


def main(argv):
    cmd, args = (argv[0], argv[1:]) if argv else ("", [])
    if cmd == "hook":
        try:
            return run_hook()
        except Exception:
            return 0  # never get in the way of an edit
    if cmd == "stamp" and args:
        root = project_root()
        for path in args:
            if not is_tiktok_script(path, root):
                print("skip (not a TikTok script): %s" % path, file=sys.stderr)
                continue
            print("%s  %s" % (shown(path, root), stamp(path)))
        return 0
    if cmd == "check" and args:
        root = project_root()
        for path in args:
            tiktok = is_tiktok_script(path, root)
            done = tiktok and is_reviewed(read(path))
            print("%s: %s" % (path, "reviewed" if done else "NOT reviewed" if tiktok else "not a TikTok script"))
        return 0
    if cmd == "pending":
        return run_pending(args)
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
