#!/usr/bin/env python3
"""Story Builder 0.2.2: local-first, byte-preserving project journal and Git CLI."""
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


def strict_json(data):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "Duplicate JSON key: " + key)
            result[key] = value
        return result
    def bad_constant(value):
        raise ValueError("Nonstandard JSON constant: " + value)
    return json.loads(data.decode("utf-8"), object_pairs_hook=pairs, parse_constant=bad_constant)


def valid_id(value):
    require(isinstance(value, str) and ID.fullmatch(value), "Invalid production identifier")
    return value


def validate_cast(data):
    doc = strict_json(data)
    require(isinstance(doc, dict) and doc.get("schema_version") == 1 and
            isinstance(doc.get("characters"), list), "Invalid character register")
    ids, voices, visuals, names = set(), set(), set(), {}
    for char in doc["characters"]:
        require(isinstance(char, dict), "Invalid character record")
        cid = valid_id(char.get("id"))
        require(cid not in ids, "Duplicate character ID: " + cid)
        ids.add(cid)
        require(char.get("entity_type") in ("person", "fictional_source", "narrator"),
                "A character must represent one individual, not a group")
        name = char.get("name")
        require(isinstance(name, str) and name.strip() and not re.search(r"[/&+;|]|\b(?:and|with)\b", name, re.I),
                "Combined or empty character name")
        if "," in name:
            require(char.get("unusual_name_author_confirmed") is True and
                    isinstance(char.get("name_confirmation_reason"), str) and
                    char["name_confirmation_reason"].strip(),
                    "Comma in character name requires explicit author confirmation of one individual")
        names.setdefault(" ".join(name.casefold().split()), []).append(char)
        for key, seen in (("voice_profile_id", voices), ("visual_profile_id", visuals)):
            require(key in char, "Missing profile field: " + key)
            value = char[key]
            if value is not None:
                valid_id(value)
                require(value not in seen, "Shared character profile: " + value)
                seen.add(value)
    for group in names.values():
        if len(group) > 1:
            labels = set()
            for char in group:
                require(char.get("same_name_author_confirmed") is True,
                        "Same-name individuals require explicit author confirmation")
                label = char.get("identity_disambiguation")
                require(isinstance(label, str) and label.strip() and
                        label.casefold().strip() not in labels,
                        "Same-name individuals require distinct identity descriptions")
                labels.add(label.casefold().strip())
    for char in doc["characters"]:
        relationships = char.get("related_character_ids", [])
        require(isinstance(relationships, list) and all(isinstance(i, str) and i in ids and
                i != char["id"] for i in relationships), "Invalid character relationship")
    return doc


def validate_annotation(data, scene_bytes, scene_id, cast):
    doc = strict_json(data)
    require(isinstance(doc, dict) and doc.get("schema_version") == 1, "Invalid annotation schema")
    require(doc.get("scene_id") == scene_id and doc.get("source_sha256") == digest(scene_bytes),
            "Annotation scene or source hash mismatch")
    require(isinstance(doc.get("defaults", {}), dict), "Scene defaults must be an object")
    require(isinstance(doc.get("segments"), list), "Segments must be an array")
    require(doc.get("status") in ("draft", "reviewed"), "Invalid annotation status")
    ids = set()
    speakers = {c["id"]: c for c in cast["characters"]} if cast else {}
    end = 0
    gaps = []
    unresolved = []
    missing_voices = []
    nonspoken = []
    for seg in doc["segments"]:
        require(isinstance(seg, dict), "Invalid segment")
        sid = valid_id(seg.get("id"))
        require(sid not in ids, "Duplicate segment ID: " + sid)
        ids.add(sid)
        a, b = seg.get("start_byte"), seg.get("end_byte")
        require(type(a) is int and type(b) is int and end <= a < b <= len(scene_bytes),
                "Invalid, overlapping or unordered source anchor: " + sid)
        if scene_bytes[end:a].strip():
            gaps.append([end, a])
        text = scene_bytes[a:b].decode("utf-8")
        require(seg.get("source_text") == text, "Exact source text mismatch: " + sid)
        kind = seg.get("kind")
        require(kind in ("dialogue", "narration", "thought", "readback", "nonspoken"),
                "Invalid segment type")
        speaker = seg.get("speaker_id")
        require("speaker_id" in seg and "spoken_text" in seg, "Missing speaker or spoken text")
        if kind == "nonspoken":
            require(speaker is None and seg["spoken_text"] is None, "Nonspoken segment cannot contain TTS text")
            # Classification alone is not permission to omit source words.
            # A review record is bound to this exact scene revision and range.
            if text.strip():
                review = seg.get("nonspoken_review")
                confirmed = (isinstance(review, dict) and review.get("author_confirmed") is True
                             and isinstance(review.get("reason"), str) and bool(review["reason"].strip())
                             and review.get("source_sha256") == doc["source_sha256"]
                             and review.get("start_byte") == a and review.get("end_byte") == b)
                nonspoken.append({"segment_id": sid, "start_byte": a, "end_byte": b,
                                  "source_text": text, "author_review_recorded": confirmed})
        else:
            require(seg["spoken_text"] == text, "Spoken text differs from exact source: " + sid)
            if speaker is None:
                unresolved.append(sid)
            else:
                require(valid_id(speaker) in speakers, "Unknown speaker ID: " + speaker)
                if speakers[speaker]["voice_profile_id"] is None:
                    missing_voices.append({"segment_id": sid, "speaker_id": speaker})
        require(isinstance(seg.get("delivery", {}), dict), "Delivery must be separate metadata")
        cues = seg.get("cues", [])
        require(isinstance(cues, list), "Cues must be an array")
        for cue in cues:
            require(isinstance(cue, dict) and cue.get("kind") in ("sfx", "music", "ambience", "reverb", "visual", "silence")
                    and cue.get("anchor") in ("before", "during", "after"), "Invalid cue or anchor")
            cid = valid_id(cue.get("id"))
            require(cid not in ids, "Duplicate segment/cue ID")
            ids.add(cid)
        end = b
    if scene_bytes[end:].strip():
        gaps.append([end, len(scene_bytes)])
    return doc, gaps, unresolved, missing_voices, nonspoken


def production_records(root, events, scenes, views):
    cast_event = None
    annotations = {}
    for e in events:
        if e["kind"] == "cast":
            cast_event = e
        elif e["kind"] == "annotate":
            annotations[e["id"]] = e
    cast = None
    invalid_cast = None
    if cast_event:
        # Storage integrity errors remain fatal. Validation-policy errors do not.
        data = object_bytes(root, cast_event["sha256"])
        views["production/characters.json"] = data
        try:
            cast = validate_cast(data)
        except (ValueError, KeyError, TypeError) as exc:
            invalid_cast = {"event": cast_event["seq"], "sha256": cast_event["sha256"],
                            "error": str(exc), "repair": "Save a corrected register using cast; original remains in history."}
    pending, stale, gaps, unresolved, invalid = [], [], {}, {}, {}
    missing_voices, nonspoken, unreviewed_nonspoken = {}, {}, {}
    for sid, scene in scenes.items():
        if sid not in annotations:
            pending.append(sid)
            continue
        e = annotations[sid]
        data = object_bytes(root, e["sha256"])
        views["production/annotations/" + valid_id(sid) + ".json"] = data
        if e["scene_sha256"] != scene["sha256"] or e.get("cast_sha256") != (cast_event["sha256"] if cast_event else None):
            stale.append(sid)
            continue
        if invalid_cast is not None:
            invalid[sid] = "Current cast requires repair before annotation validation"
            continue
        scene_data = object_bytes(root, scene["sha256"])
        try:
            _, missing, unknown, voices, silent = validate_annotation(data, scene_data, sid, cast)
            if missing:
                gaps[sid] = missing
            if unknown:
                unresolved[sid] = unknown
            if voices:
                missing_voices[sid] = voices
            if silent:
                nonspoken[sid] = silent
                unreviewed = [x for x in silent if not x["author_review_recorded"]]
                if unreviewed:
                    unreviewed_nonspoken[sid] = unreviewed
        except (ValueError, KeyError, TypeError) as exc:
            invalid[sid] = str(exc)
    return {"pending_annotations": sorted(pending), "stale_annotations": sorted(stale),
            "uncovered_source_ranges": gaps, "unresolved_speakers": unresolved,
            "invalid_cast": invalid_cast,
            "invalid_annotations": invalid, "missing_voice_profiles": missing_voices,
            "nonspoken_ranges": nonspoken, "unreviewed_nonspoken_ranges": unreviewed_nonspoken,
            "structural_annotation_check": "pass" if scenes and cast and not any((invalid_cast, pending, stale, gaps, unresolved, invalid, missing_voices, unreviewed_nonspoken)) else "blocked",
            "final_render_readiness": "not assessed; editorial, asset, rights and production checks required"}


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
    production_records(root, events, scenes, views)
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
            "historical_completeness": "unknown; inspect source coverage",
            "production_annotations": production_records(root, ev, scenes, views)}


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
                 "audit", "checkpoint", "sync", "export", "import-jsonl", "cast", "annotate", "validate-production"):
        q = s.add_parser(name)
        q.add_argument("project")
        if name in ("capture", "scene", "canon", "bible", "lock", "unlock", "gap", "production", "import-jsonl", "cast", "annotate"):
            q.add_argument("file", help="Exact source file; never reconstructed from a summary")
        if name in ("scene", "canon", "bible", "lock", "unlock"):
            q.add_argument("--id", required=True)
        if name == "capture":
            q.add_argument("--role", choices=["user", "assistant", "import", "asset", "research"], required=True)
            q.add_argument("--status", choices=["complete", "partial", "unknown"], default="unknown")
        if name == "annotate":
            q.add_argument("--scene", required=True)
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
        if a.cmd == "validate-production":
            result = audit(root)["production_annotations"]
            print(json.dumps(result, indent=2))
            return 0 if result["structural_annotation_check"] == "pass" else 2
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
        elif a.cmd == "cast":
            validate_cast(b)
        elif a.cmd == "annotate":
            sid = valid_id(a.scene)
            require(sid in scenes, "Unknown scene")
            cast_event = next((e for e in reversed(ev) if e["kind"] == "cast"), None)
            cast = validate_cast(object_bytes(root, cast_event["sha256"])) if cast_event else None
            validate_annotation(b, object_bytes(root, scenes[sid]["sha256"]), sid, cast)
            fields.update(id=sid, scene_sha256=scenes[sid]["sha256"],
                          cast_sha256=cast_event["sha256"] if cast_event else None)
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
