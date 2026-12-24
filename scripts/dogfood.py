"""Stage, validate and promote ORQEN without replacing Stable during development."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import time

if __package__:
    from . import install, measurement, verify
else:
    import install, measurement, verify

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = "orqen.dogfood.v1"
IGNORED = frozenset(("__pycache__",))
FOCUSED_TESTS = ("dogfood", "measurement", "benchmark_report", "source_cache",
                 "auto_context", "related_context", "collect", "verify", "semantic",
                 "session_cost", "task_cost")


def _resolve(path):
    return Path(path).expanduser().resolve()


def _inside(path, parent):
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def _regular_tree(root):
    if root.is_symlink() or getattr(root.lstat(), "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0):
        raise ValueError("Dogfood paths cannot use symbolic links or reparse points.")
    for folder, dirs, files in os.walk(root, followlinks=False):
        for name in dirs + files:
            path = Path(folder) / name
            if path.is_symlink() or getattr(path.lstat(), "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0):
                raise ValueError("Dogfood paths cannot use symbolic links or reparse points.")


def fingerprint(root):
    root = _resolve(root)
    digest = hashlib.sha256()
    for folder, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(name for name in dirs if name not in IGNORED)
        for name in sorted(files):
            if name.endswith(".pyc") or name == install.MARKER:
                continue
            path = Path(folder) / name
            if path.is_symlink() or getattr(path.lstat(), "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0):
                raise ValueError("Dogfood paths cannot use symbolic links or reparse points.")
            relative = path.relative_to(root).as_posix().encode("utf-8")
            data = path.read_bytes()
            digest.update(len(relative).to_bytes(4, "big"))
            digest.update(relative)
            digest.update(len(data).to_bytes(8, "big"))
            digest.update(data)
    return digest.hexdigest()


def _copy_payload(source, destination):
    source = _resolve(source)
    destination.mkdir(parents=True)
    for name in install.PAYLOAD:
        entry = source / name
        if not entry.exists():
            continue
        _regular_tree(entry)
        target = destination / name
        if entry.is_dir():
            shutil.copytree(entry, target, ignore=install.IGNORE)
        elif entry.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(entry, target)
    for name in ("docs/dependency-inventory.json", "docs/screenshots/v5-start-en.png",
                 "docs/screenshots/v5-running-en.png"):
        entry = source / name
        if entry.is_file():
            _regular_tree(entry)
            target = destination / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(entry, target)
    runtime = source / "node_modules/typescript"
    for name in ("package.json", "lib/typescript.js", "LICENSE.txt", "ThirdPartyNoticeText.txt"):
        entry = runtime / name
        if entry.is_file():
            _regular_tree(entry)
            target = destination / "node_modules/typescript" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(entry, target)


def _paths(home=None, codex=None, state=None):
    home = _resolve(home or Path.home())
    codex = _resolve(codex or os.environ.get("CODEX_HOME") or home / ".codex")
    state = _resolve(state or codex / "orqen/dogfood")
    return home, codex, state, home / ".agents/skills/orqen"


def _metadata(state, candidate_id):
    if not candidate_id or Path(candidate_id).name != candidate_id or candidate_id in (".", ".."):
        raise ValueError("A valid local candidate ID is required.")
    path = state / "candidates" / (candidate_id + ".json")
    value = json.loads(path.read_text(encoding="utf-8"))
    if value.get("schema") != SCHEMA or value.get("candidate_id") != candidate_id:
        raise ValueError("Candidate metadata is invalid.")
    return path, value


def _git_revision(source):
    try:
        return subprocess.run(["git", "rev-parse", "--short=12", "HEAD"], cwd=source,
                              capture_output=True, text=True, timeout=5, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return "nogit"


def prepare(source=ROOT, *, home=None, codex=None, state=None):
    source = _resolve(source)
    home, codex, state, stable = _paths(home, codex, state)
    if not (source / "SKILL.md").is_file() or not (source / "VERSION").is_file():
        raise ValueError("Dev must be a complete ORQEN checkout.")
    if any(_inside(other, base) or _inside(base, other) for other, base in
           ((source, stable), (source, state), (stable, state))):
        raise ValueError("Stable, Dev and local candidate state must be separate paths.")
    if stable.exists() and not (stable / install.MARKER).is_file():
        raise ValueError("The existing Stable skill is unmanaged; it was left untouched.")
    version = (source / "VERSION").read_text(encoding="utf-8-sig").strip()
    revision = _git_revision(source)
    temporary_parent = state / "candidates"
    temporary_parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="prepare-", dir=temporary_parent) as temp:
        payload = Path(temp) / "payload"
        _copy_payload(source, payload)
        candidate_digest = fingerprint(payload)
        candidate_id = f"{version}-{revision}-{candidate_digest[:12]}"
        candidate = temporary_parent / candidate_id
        if candidate.exists():
            if fingerprint(candidate) != candidate_digest:
                raise ValueError("An existing candidate was changed and cannot be reused.")
        else:
            payload.rename(candidate)
    metadata_path = temporary_parent / (candidate_id + ".json")
    existing = json.loads(metadata_path.read_text(encoding="utf-8")) if metadata_path.exists() else {}
    if existing:
        if existing.get("payload_sha256") != candidate_digest:
            raise ValueError("Candidate metadata does not match staged files.")
        return dict(status=existing.get("status", "candidate"), candidate_id=candidate_id,
                    version=version, payload_sha256=candidate_digest, stable_present=stable.exists(),
                    stable_unchanged=True, path_is_local=True)
    stable_digest = fingerprint(stable) if stable.exists() else None
    metadata = dict(schema=SCHEMA, candidate_id=candidate_id, version=version, revision=revision,
                    payload_sha256=candidate_digest, stable_before_sha256=stable_digest, status="candidate")
    install.write_json(metadata_path, metadata)
    return dict(status=metadata["status"], candidate_id=candidate_id, version=version,
                payload_sha256=candidate_digest, stable_present=stable.exists(),
                stable_unchanged=True, path_is_local=True)


def validate(candidate_id, source=ROOT, *, home=None, codex=None, state=None, timeout=900, focused=False):
    _, _, state, _ = _paths(home, codex, state)
    meta_path, metadata = _metadata(state, candidate_id)
    candidate = state / "candidates" / candidate_id
    if fingerprint(candidate) != metadata["payload_sha256"]:
        raise ValueError("Candidate changed after staging; prepare it again.")
    source = _resolve(source)
    if focused:
        code=("import importlib.util,sys,unittest\n"
              "_,_,candidate,tests,modules=sys.argv\n"
              "sys.path.insert(0,tests)\n"
              "sys.path.insert(0,candidate)\n"
              "loader=unittest.defaultTestLoader\n"
              "suite=unittest.TestSuite()\n"
              "for name in modules.split(','):\n"
              "    spec=importlib.util.spec_from_file_location('orqen_focus_'+name,tests+'/test_'+name+'.py')\n"
              "    module=importlib.util.module_from_spec(spec)\n"
              "    spec.loader.exec_module(module)\n"
              "    suite.addTests(loader.loadTestsFromModule(module))\n"
              "result=unittest.TextTestRunner(verbosity=1).run(suite)\n"
              "raise SystemExit(not result.wasSuccessful())\n")
        command=[sys.executable,"-c",code,"unittest",str(candidate),str(source/"tests"),
                 ",".join(FOCUSED_TESTS)]
    else:
        command = [sys.executable, "-c",
                   "import sys,unittest;_,_,candidate,tests=sys.argv;sys.path.insert(0,candidate);"
                   "suite=unittest.defaultTestLoader.discover(tests);"
                   "result=unittest.TextTestRunner(verbosity=1).run(suite);"
                   "raise SystemExit(not result.wasSuccessful())",
                   "unittest", str(candidate), str(source / "tests")]
    started = time.monotonic()
    receipt = verify.verify(source, command, timeout)
    safe = dict(schema=SCHEMA, candidate_id=candidate_id, payload_sha256=metadata["payload_sha256"],
                scope="focused" if focused else "full",
                test_modules=list(FOCUSED_TESTS) if focused else ["all"],
                status=receipt["status"], exit_code=receipt.get("exit_code"),
                elapsed_seconds=receipt.get("elapsed_seconds", round(time.monotonic()-started, 3)),
                counts=receipt.get("counts"))
    metadata["status"] = "verified" if safe["status"] == "passed" and safe["exit_code"] == 0 else "candidate"
    attempts=metadata.setdefault("validation_attempts",[])
    if not isinstance(attempts,list):
        attempts=[]
        metadata["validation_attempts"]=attempts
    attempts.append(safe)
    metadata["validation"] = safe
    install.write_json(meta_path, metadata)
    live=dict(safe)
    if safe['status']!='passed' and receipt.get('output'):
        live['diagnostics']=dict(output=receipt['output'],
                                 output_truncated=receipt.get('output_truncated',False),
                                 output_complete=receipt.get('output_complete',True))
    return live


def _installer(script, action, home, codex):
    if not script.is_file():
        raise ValueError("The saved Stable installer is unavailable.")
    env = os.environ.copy()
    env["CODEX_HOME"] = str(codex)
    env["HOME"] = str(home)
    env["USERPROFILE"] = str(home)
    env["HOMEDRIVE"], env["HOMEPATH"] = str(home.drive), str(home)[len(home.drive):]
    return subprocess.run([sys.executable, str(script), action, "--skill-only"], cwd=script.parent.parent,
                          env=env, capture_output=True, timeout=120, check=False)


def promote(candidate_id, *, home=None, codex=None, state=None):
    home, codex, state, stable = _paths(home, codex, state)
    meta_path, metadata = _metadata(state, candidate_id)
    candidate = state / "candidates" / candidate_id
    check = metadata.get("validation", {})
    if metadata.get("status") != "verified" or check.get("status") != "passed" or check.get("exit_code") != 0:
        raise ValueError("Promotion requires a passing validation receipt for this candidate.")
    if fingerprint(candidate) != metadata["payload_sha256"]:
        raise ValueError("Candidate changed after validation; promotion is blocked.")
    if not stable.is_dir() or not (stable / install.MARKER).is_file():
        raise ValueError("A managed Stable installation is required for rollback.")
    if fingerprint(stable) != metadata["stable_before_sha256"]:
        raise ValueError("Stable changed after candidate preparation; it was left untouched.")
    backup = state / "rollback" / candidate_id
    if backup.exists():
        if (fingerprint(stable) == metadata["payload_sha256"]
                and fingerprint(backup) == metadata["stable_before_sha256"]):
            metadata["status"] = "stable"
            install.write_json(meta_path, metadata)
            return dict(status="stable", candidate_id=candidate_id, version=metadata["version"],
                        payload_sha256=metadata["payload_sha256"], rollback_available=True, recovered=True)
        if fingerprint(backup) != metadata["stable_before_sha256"] or fingerprint(stable) != metadata["stable_before_sha256"]:
            raise ValueError("Stable or its rollback snapshot changed; it was left untouched.")
    else:
        backup.parent.mkdir(parents=True, exist_ok=True)
        _regular_tree(stable)
        shutil.copytree(stable, backup)
    result = _installer(candidate / "scripts/install.py", "update", home, codex)
    if result.returncode != 0:
        return dict(status="failed", candidate_id=candidate_id, stable_unchanged=fingerprint(stable) == metadata["stable_before_sha256"],
                    rollback_available=True, exit_code=result.returncode)
    if not stable.is_dir() or fingerprint(stable) != metadata["payload_sha256"]:
        _installer(backup / "scripts/install.py", "update", home, codex)
        raise ValueError("Promoted files did not match the validated candidate; rollback was attempted.")
    metadata["status"] = "stable"
    install.write_json(meta_path, metadata)
    return dict(status="stable", candidate_id=candidate_id, version=metadata["version"],
                payload_sha256=metadata["payload_sha256"], rollback_available=True)


def rollback(candidate_id, *, home=None, codex=None, state=None):
    home, codex, state, stable = _paths(home, codex, state)
    meta_path, metadata = _metadata(state, candidate_id)
    backup = state / "rollback" / candidate_id
    if metadata.get("status") != "stable" or not backup.is_dir():
        raise ValueError("No promoted candidate with a rollback snapshot was found.")
    if not stable.is_dir() or not (stable / install.MARKER).is_file() or fingerprint(stable) != metadata["payload_sha256"]:
        raise ValueError("Stable changed after promotion; rollback was blocked to preserve newer edits.")
    if fingerprint(backup) != metadata["stable_before_sha256"]:
        raise ValueError("Rollback snapshot integrity check failed.")
    result = _installer(backup / "scripts/install.py", "update", home, codex)
    if result.returncode != 0 or fingerprint(stable) != metadata["stable_before_sha256"]:
        return dict(status="failed", candidate_id=candidate_id, stable_unchanged=False, exit_code=result.returncode)
    metadata["status"] = "rolled_back"
    install.write_json(meta_path, metadata)
    return dict(status="rolled_back", candidate_id=candidate_id, stable_restored=True)


def record_usage(events_path, *, candidate_id=None, codex=None, home=None, state=None):
    home, codex, state, _ = _paths(home, codex, state)
    path = _resolve(events_path)
    def rows():
        with path.open(encoding="utf-8-sig") as file:
            for line in file:
                if len(line) > 1024 * 1024:
                    raise ValueError("Usage event exceeds 1 MB.")
                if line.strip():
                    yield json.loads(line)
    usage = measurement.summarize(rows())
    safe = {key: usage.get(key) for key in ("recorded_usage", "input_tokens",
             "recorded_worker_usage", "parent_input_tokens", "parent_cached_input_tokens",
             "parent_output_tokens", "parent_uncached_input_tokens",
             "cached_input_tokens", "output_tokens", "uncached_input_tokens",
             "recorded_total_tokens", "usage_complete", "completed_turns",
             "completed_tool_calls", "command_execution_calls", "subcommand_segments",
             "agent_message_bytes", "command_output_bytes", "mcp_result_payload_bytes",
             "returned_tool_output_bytes", "get_content_calls", "unique_files_read",
             "repeated_file_reads", "log_read_calls", "potential_log_polls",
             "read_telemetry_complete", "subcommand_segments_complete",
             "tool_output_bytes_complete", "agent_spawn_observed", "worker_usage_complete",
             "worker_turns", "usage_includes_worker_tokens")}
    record = dict(schema=SCHEMA, observed_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  candidate_id=candidate_id, usage=safe)
    output = state / "usage.jsonl"
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=True, separators=(",", ":")) + "\n")
    return dict(recorded=True, usage=safe, stored_locally=True, raw_events_saved=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "validate", "promote", "rollback", "record"))
    parser.add_argument("candidate_id", nargs="?")
    parser.add_argument("--workspace", type=Path, default=ROOT)
    parser.add_argument("--home", type=Path)
    parser.add_argument("--codex-home", type=Path)
    parser.add_argument("--state", type=Path)
    parser.add_argument("--events", type=Path)
    parser.add_argument("--timeout", type=int, default=900)
    parser.add_argument("--focused", action="store_true", help="Run the ORQEN M0/M1/M3 regression modules only.")
    args = parser.parse_args(argv)
    try:
        if args.action == "prepare":
            result = prepare(args.workspace, home=args.home, codex=args.codex_home, state=args.state)
        elif args.action == "validate":
            if not args.candidate_id:
                raise ValueError("Validation requires a candidate ID.")
            result = validate(args.candidate_id, args.workspace, home=args.home, codex=args.codex_home,
                              state=args.state, timeout=args.timeout, focused=args.focused)
        elif args.action == "promote":
            if not args.candidate_id:
                raise ValueError("Promotion requires a candidate ID.")
            result = promote(args.candidate_id, home=args.home, codex=args.codex_home, state=args.state)
        elif args.action == "rollback":
            if not args.candidate_id:
                raise ValueError("Rollback requires a candidate ID.")
            result = rollback(args.candidate_id, home=args.home, codex=args.codex_home, state=args.state)
        else:
            if not args.events:
                raise ValueError("Recording requires a CLI events file.")
            result = record_usage(args.events, candidate_id=args.candidate_id, home=args.home,
                                  codex=args.codex_home, state=args.state)
        print(json.dumps(result, ensure_ascii=True, indent=2))
        if args.action == 'validate':
            return 0 if result.get('status') == 'passed' else 1
        return 0 if result.get("status") not in ("failed",) else 1
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as error:
        parser.exit(1, str(error) + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
