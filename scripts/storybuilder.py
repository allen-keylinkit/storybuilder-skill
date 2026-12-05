#!/usr/bin/env python3
"""Story Builder 0.1: local-first, byte-preserving project journal and Git CLI."""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import uuid

VERSION = 1
MANAGED = ("project.json", "events", "objects", "manuscript", "production", "canon", "bible")
FORMATS = ("audiobook", "cinematic", "screenplay")
ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}\Z")


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def git(root, *args, check=True):
    p = subprocess.run(["git", "-C", str(root), "-c", "core.hooksPath=/dev/null", "-c", "core.autocrlf=false", *args],
                       capture_output=True)
    if check and p.returncode:
        # Do not leak remote credentials or private source in Git error output.
        raise ValueError("Git command failed: " + args[0] + " (exit " + str(p.returncode) + ")")
    return p


def write(path, data, immutable=False):
    require(not path.is_symlink(), "Symlink not allowed: " + str(path))
    if immutable and path.exists():
        require(path.read_bytes() == data, "Immutable content conflict: " + str(path))
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".sb-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
        if os.name == "posix":
            d = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(d)
            finally:
                os.close(d)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def safe_id(s):
    require(ID.fullmatch(s), "Invalid identifier: " + s)
    return s


def path_check(root):
    for name in MANAGED:
        p = root / name
        require(not p.is_symlink(), "Managed path is a symlink: " + name)
        if p.is_dir():
            for x in p.rglob("*"):
                require(not x.is_symlink(), "Managed symlink: " + str(x))


def project(root):
    require((root / ".git").is_dir(), "Use a dedicated, non-worktree Story Builder Git repository")
    path_check(root)
    p = json.loads((root / "project.json").read_bytes())
    require(p.get("schema_version") == VERSION, "Unsupported project schema")
    return p


@contextlib.contextmanager
def lock(root):
    d = root / ".git" / "storybuilder.lock"
    try:
        d.mkdir()
    except FileExistsError:
        raise ValueError("Project locked; check for active operation before removing stale .git/storybuilder.lock")
    try:
        yield
    finally:
        d.rmdir()


def object_bytes(root, h):
    require(re.fullmatch("[0-9a-f]{64}", h), "Invalid SHA-256")
    b = (root / "objects" / h).read_bytes()
    require(digest(b) == h, "Object digest mismatch: " + h)
    return b


def parse_jsonl(data):
    rows = []
    for n, line in enumerate(data.decode("utf-8").split("\n"), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        require(isinstance(row, dict) and row.get("role") in ("user", "assistant") and
                isinstance(row.get("content"), str), "Invalid transcript row " + str(n))
        require(row.get("status", "unknown") in ("complete", "partial", "unknown"), "Invalid row status")
        require(row.get("id") is None or isinstance(row.get("id"), str), "Invalid source ID")
        rows.append((n, row))
    require(rows, "Transcript is empty")
    return rows


def read_events(root):
    events = []
    imports = {}
    prev = None
    for n, p in enumerate(sorted((root / "events").glob("*")), 1):
        require(p.is_file() and p.suffix == ".json", "Unexpected event entry: " + p.name)
        raw = p.read_bytes()
        e = json.loads(raw)
        require(p.name == f"{n:08d}.json" and e["seq"] == n and e["prev"] == prev,
                "Event sequence or hash-chain mismatch: " + p.name)
        require(e["schema_version"] == VERSION, "Unsupported event schema")
        b = object_bytes(root, e["sha256"])
        require(len(b) == e["bytes"], "Event byte count mismatch")
        if e.get("source_event"):
            s = e["source_event"]
            require(isinstance(s, int) and 1 <= s < n, "Invalid source event")
            src = object_bytes(root, events[s-1]["sha256"])
            start = e["source_start"]
            require(isinstance(start, int) and start >= 0 and src[start:start+len(b)] == b,
                    "Source slice mismatch")
        if e.get("source_import"):
            src = e["source_import"]
            require(isinstance(src, int) and 1 <= src < n and events[src-1]["kind"] == "capture",
                    "Invalid transcript source")
            if src not in imports:
                imports[src] = dict(parse_jsonl(object_bytes(root, events[src-1]["sha256"])))
            row = imports[src][e["source_line"]]
            require(row["content"].encode("utf-8") == b and row["role"] == e["role"] and
                    row.get("status", "unknown") == e["status"] and row.get("id") == e.get("source_id"),
                    "Decoded transcript row mismatch")
        prev = digest(raw)
        events.append(e)
    return events


def add_event(root, kind, data, history=None, **fields):
    ev = read_events(root) if history is None else history
    n = len(ev) + 1
    h = digest(data)
    e = dict(schema_version=VERSION, seq=n, prev=None if n == 1 else
             digest((root / "events" / f"{n-1:08d}.json").read_bytes()),
             kind=kind, sha256=h, bytes=len(data), **fields)
    write(root / "objects" / h, data, immutable=True)
    write(root / "events" / f"{n:08d}.json", encode(e), immutable=True)
    if history is not None:
        history.append(e)
    return e


def import_jsonl(root, path):
    raw = path.read_bytes()
    rows = parse_jsonl(raw)
    ev = read_events(root)
    archives = [e for e in ev if e["kind"] == "capture" and e.get("format") == "jsonl-v1" and e["sha256"] == digest(raw)]
    src = archives[0] if archives else add_event(root, "capture", raw, history=ev, role="import",
                                               status="unknown", filename=path.name, format="jsonl-v1")
    existing = {e["source_line"] for e in ev if e.get("source_import") == src["seq"]}
    for line, row in rows:
        if line not in existing:
            add_event(root, "capture", row["content"].encode("utf-8"), history=ev, role=row["role"],
                      status=row.get("status", "unknown"), source_import=src["seq"], source_line=line,
                      source_id=row.get("id"))
    return {"source_event": src["seq"], "messages": len(rows), "new_messages": len(rows)-len(existing)}


def materialize(root, events):
    scenes, locks, docs, productions = {}, {}, {}, {}
    for e in events:
        k = e["kind"]
        if k == "scene":
            scenes[e["id"]] = e
        elif k == "lock":
            locks[e["id"]] = e
        elif k == "unlock":
            locks.pop(e["id"], None)
        elif k in ("canon", "bible"):
            docs[(k, e["id"])] = e
        elif k == "production":
            productions[e["id"]] = e
    require(len({e["order"] for e in scenes.values()}) == len(scenes), "Duplicate scene order")
    views = {}
    ordered = sorted(scenes.values(), key=lambda e: e["order"])
    for e in ordered:
        views["manuscript/scenes/" + safe_id(e["id"]) + ".md"] = object_bytes(root, e["sha256"])
    master = b"\n\n".join(object_bytes(root, e["sha256"]) for e in ordered)
    views["manuscript/master.md"] = master
    for (k, i), e in docs.items():
        views[k + "/" + safe_id(i) + ".md"] = object_bytes(root, e["sha256"])
    for i, e in locks.items():
        require(e["scene"] in scenes, "Locked scene missing")
        b = object_bytes(root, scenes[e["scene"]]["sha256"])
        require(object_bytes(root, e["sha256"]) in b, "Locked passage violated: " + i)
    stale = []
    for i, e in productions.items():
        require(i in FORMATS, "Invalid production format")
        views["production/" + i + ".md"] = object_bytes(root, e["sha256"])
        if e["manuscript_sha256"] != digest(master):
            stale.append(i)
    return views, scenes, locks, stale


def validate_previous(root):
    if git(root, "rev-parse", "--verify", "HEAD", check=False).returncode == 0:
        for name in ("project.json", "events", "objects"):
            p = git(root, "diff", "--name-only", "HEAD", "--", name)
            require(not p.stdout, "Previously committed source changed: " + name)
    require(not git(root, "diff", "--cached", "--name-only").stdout,
            "Existing staged changes; resolve before checkpoint")


def audit(root, expected=None, check_views=True):
    project(root)
    ev = read_events(root)
    views, scenes, locks, stale = materialize(root, ev)
    for p in (root / "objects").glob("*"):
        require(p.is_file(), "Unexpected object directory")
        object_bytes(root, p.name)
    if check_views:
        for name, data in views.items():
            require((root / name).read_bytes() == data, "Derived file mismatch: " + name)
    missing = []
    if expected is not None:
        require(isinstance(expected, list) and all(isinstance(i, str) and ID.fullmatch(i) for i in expected),
                "Expected scenes must be a JSON array of valid IDs")
        missing = sorted(set(expected) - set(scenes))
    gaps = [e["seq"] for e in ev if e["kind"] == "gap"]
    partial = [e["seq"] for e in ev if e["kind"] == "capture" and e.get("status") != "complete"]
    referenced = {e["sha256"] for e in ev}
    orphan = sorted(p.name for p in (root / "objects").glob("*") if p.name not in referenced)
    return {"events": len(ev), "scenes": sorted(scenes), "locks": sorted(locks),
            "missing_expected_scenes": missing, "reported_gap_events": gaps,
            "stale_productions": stale, "partial_or_unknown_captures": partial, "orphan_objects": orphan,
            "historical_completeness": "unknown; inspect source coverage"}


def checkpoint(root):
    validate_previous(root)
    ev = read_events(root)
    views, _, _, _ = materialize(root, ev)
    # Refuse unexpected files rather than accidentally publishing them.
    for folder in ("manuscript", "production", "canon", "bible"):
        for p in (root / folder).rglob("*"):
            if p.is_file():
                require(p.relative_to(root).as_posix() in views, "Unexpected derived file: " + str(p))
    for name, data in views.items():
        path = root / name
        if path.exists() and path.read_bytes() != data:
            old = git(root, "show", "HEAD:" + name, check=False)
            require(old.returncode == 0 and old.stdout == path.read_bytes(),
                    "Unsaved manual edit: " + name + "; preserve it as a new event first")
        write(path, data)
    audit(root)
    paths = [n for n in MANAGED if (root / n).exists() and
             ((root / n).is_file() or any((root / n).rglob("*")))]
    git(root, "add", "--", *paths)
    tree = git(root, "write-tree").stdout.decode().strip()
    tracked = git(root, "ls-tree", "-r", "--name-only", "-z", tree).stdout.split(b"\0")
    require(all(not x or x.decode("utf-8").split("/")[0] in MANAGED for x in tracked),
            "Unexpected tracked files; do not publish an unrelated repository")
    require(snapshot(root, tree) == working_manifest(root), "Staged bytes differ from working source")
    if git(root, "diff", "--cached", "--quiet", check=False).returncode != 0:
        git(root, "commit", "-m", f"Story Builder checkpoint: {len(ev)} events")
    sha = git(root, "rev-parse", "HEAD").stdout.decode().strip()
    require(snapshot(root, sha) == working_manifest(root), "Committed bytes differ from working source")
    return {"state": "committed_locally", "commit": sha, "audit": audit(root)}


def working_manifest(root):
    result = {}
    for name in MANAGED:
        p = root / name
        entries = [p] if p.is_file() else list(p.rglob("*"))
        for x in entries:
            if x.is_file():
                b = x.read_bytes()
                result[x.relative_to(root).as_posix()] = {"sha256": digest(b), "bytes": len(b)}
    return result


def snapshot(root, ref):
    entries = git(root, "ls-tree", "-r", "-z", ref).stdout.split(b"\0")
    paths = {}
    for raw in entries:
        if not raw:
            continue
        info, name = raw.split(b"\t", 1)
        mode, kind, oid = info.decode("ascii").split()
        path = name.decode("utf-8")
        if path.split("/")[0] in MANAGED:
            require(kind == "blob" and mode in ("100644", "100755"), "Unexpected Git entry: " + path)
            paths[path] = oid
    oids = sorted(set(paths.values()))
    # Read actual object bytes in a single Git invocation rather than spawning Git per file.
    proc = subprocess.run(["git", "-C", str(root), "cat-file", "--batch"],
                          input=("".join(oid + "\n" for oid in oids)).encode("ascii"),
                          capture_output=True)
    require(proc.returncode == 0, "Unable to read Git blobs")
    from io import BytesIO
    stream = BytesIO(proc.stdout)
    hashes = {}
    for oid in oids:
        header = stream.readline().decode("ascii").split()
        require(len(header) == 3 and header[0] == oid and header[1] == "blob",
                "Missing or invalid Git object")
        size = int(header[2])
        b = stream.read(size)
        require(len(b) == size and stream.read(1) == b"\n", "Truncated Git blob")
        hashes[oid] = {"sha256": digest(b), "bytes": size}
    require(stream.read() == b"", "Unexpected Git batch output")
    return {path: hashes[oid] for path, oid in paths.items()}


def sync(root, remote, branch):
    require(safe_id(remote), "Invalid remote name")
    git(root, "check-ref-format", "refs/heads/" + branch)
    # No implicit force push; user chooses a configured remote and branch.
    receipt = checkpoint(root)
    sha = receipt["commit"]
    expected = working_manifest(root)
    require(snapshot(root, sha) == expected, "Local commit does not match source manifest")
    url = git(root, "remote", "get-url", remote).stdout.decode().strip()
    pushurl = git(root, "remote", "get-url", "--push", remote).stdout.decode().strip()
    require(url == pushurl, "Different fetch/push URLs are unsupported; configure one remote URL")
    require(not url.startswith("-") and not url.startswith("ext::"), "Unsupported remote URL")
    git(root, "push", remote, sha + ":refs/heads/" + branch)
    # Fresh clone fetches actual remote objects, not just the local tracking ref.
    with tempfile.TemporaryDirectory() as d:
        dest = Path(d) / "verify"
        git(root, "clone", "--no-local", "--no-checkout", "--single-branch", "--branch", branch,
            "--", url, str(dest))
        actual = git(dest, "rev-parse", "HEAD").stdout.decode().strip()
        require(actual == sha, "Remote head changed or does not match")
        require(snapshot(dest, actual) == expected, "Remote file manifest mismatch")
    return {"state": "remote_verified", "commit": sha, "remote": remote,
            "branch": branch, "files": expected, "audit": receipt["audit"]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest="cmd", required=True)
    q = s.add_parser("init")
    q.add_argument("project")
    q.add_argument("--title", required=True)
    for name in ("capture", "scene", "canon", "bible", "lock", "unlock", "gap", "production",
                 "audit", "checkpoint", "sync", "export", "import-jsonl"):
        q = s.add_parser(name)
        q.add_argument("project")
        if name in ("capture", "scene", "canon", "bible", "lock", "unlock", "gap", "production", "import-jsonl"):
            q.add_argument("file", help="Exact source file; never reconstructed from a summary")
        if name in ("scene", "canon", "bible", "lock", "unlock"):
            q.add_argument("--id", required=True)
        if name == "capture":
            q.add_argument("--role", choices=["user", "assistant", "import", "asset", "research"], required=True)
            q.add_argument("--status", choices=["complete", "partial", "unknown"], default="unknown")
        if name == "scene":
            q.add_argument("--order", type=int, required=True)
            q.add_argument("--source-event", type=int)
            q.add_argument("--source-start", type=int, default=0)
            q.add_argument("--origin", choices=["original", "revision", "reconstruction"], required=True)
        if name == "lock":
            q.add_argument("--scene", required=True)
        if name == "production":
            q.add_argument("--format", choices=FORMATS, required=True)
            q.add_argument("--manuscript-sha256", required=True)
        if name == "audit":
            q.add_argument("--expected-scenes", help="JSON file containing explicit expected scene IDs")
        if name == "sync":
            q.add_argument("--remote", default="origin")
            q.add_argument("--branch", default="main")
        if name == "export":
            q.add_argument("destination", help="New .bundle file outside project")
    a = p.parse_args()
    root = Path(a.project).resolve()
    if a.cmd == "init":
        require(not root.exists() or (root.is_dir() and not any(root.iterdir())), "Target must be empty")
        root.mkdir(parents=True, exist_ok=True)
        git(root, "init", "-b", "main")
        write(root / "project.json", encode({"schema_version": VERSION, "project_id": str(uuid.uuid4()),
                                             "title": a.title}))
        for n in ("events", "objects"):
            (root / n).mkdir()
        with lock(root):
            return checkpoint(root)
    project(root)
    with lock(root):
        if a.cmd == "audit":
            expected = json.loads(Path(a.expected_scenes).read_bytes()) if a.expected_scenes else None
            result = audit(root, expected)
            print(json.dumps(result, indent=2))
            return None if not result["missing_expected_scenes"] else 2
        if a.cmd == "checkpoint":
            return checkpoint(root)
        if a.cmd == "sync":
            return sync(root, a.remote, a.branch)
        if a.cmd == "export":
            dest = Path(a.destination).resolve()
            require(not dest.exists() and root not in dest.parents, "Use a new destination outside the project")
            receipt = checkpoint(root)
            git(root, "bundle", "create", str(dest), "HEAD", "--branches")
            git(root, "bundle", "verify", str(dest))
            return dict(receipt, bundle=str(dest), bundle_sha256=digest(dest.read_bytes()))
        validate_previous(root)
        if a.cmd == "import-jsonl":
            info = import_jsonl(root, Path(a.file))
            return dict(checkpoint(root), imported=info)
        ev = read_events(root)
        views, scenes, locks, stale = materialize(root, ev)
        b = Path(a.file).read_bytes()
        fields = {}
        if hasattr(a, "id"):
            fields["id"] = safe_id(a.id)
        if a.cmd == "capture":
            fields.update(role=a.role, status=a.status, filename=Path(a.file).name)
        elif a.cmd == "scene":
            b.decode("utf-8")
            require(b.strip() and a.order >= 0, "Empty scene or invalid order")
            require(all(x["order"] != a.order or k == a.id for k,x in scenes.items()), "Duplicate scene order")
            for e in locks.values():
                if e["scene"] == a.id:
                    require(object_bytes(root, e["sha256"]) in b, "Revision violates locked passage")
            fields.update(order=a.order, origin=a.origin)
            if a.source_event is not None:
                require(1 <= a.source_event <= len(ev) and a.source_start >= 0, "Invalid source event/range")
                src = object_bytes(root, ev[a.source_event-1]["sha256"])
                require(src[a.source_start:a.source_start+len(b)] == b, "Scene differs from source bytes")
                fields.update(source_event=a.source_event, source_start=a.source_start)
            else:
                require(a.origin != "original", "Original scene requires exact source event")
        elif a.cmd == "lock":
            require(a.id not in locks and a.scene in scenes and b and
                    b in object_bytes(root, scenes[a.scene]["sha256"]), "Invalid lock")
            fields["scene"] = safe_id(a.scene)
        elif a.cmd == "unlock":
            require(a.id in locks and b.strip(), "Unlock requires existing lock and author decision")
        elif a.cmd == "production":
            b.decode("utf-8")
            require(b.strip() and scenes, "Production requires nonempty manuscript and script")
            require(a.manuscript_sha256 == digest(views["manuscript/master.md"]), "Stale manuscript digest")
            fields.update(id=a.format, manuscript_sha256=a.manuscript_sha256)
        elif a.cmd in ("canon", "bible", "gap"):
            b.decode("utf-8")
            require(b.strip(), "Empty record")
        e = add_event(root, a.cmd, b, **fields)
        return dict(checkpoint(root), event=e)


if __name__ == "__main__":
    try:
        result = main()
        if isinstance(result, int):
            sys.exit(result)
        if result is not None:
            print(json.dumps(result, indent=2))
    except (ValueError, OSError, KeyError, UnicodeError, TypeError) as exc:
        print(json.dumps({"state": "error_or_pending", "error": str(exc)}), file=sys.stderr)
        sys.exit(1)
