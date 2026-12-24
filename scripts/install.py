"""Transactional user-level Swarm installation. No project or model settings are changed."""
import argparse
import base64
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import stat
import sys
import tempfile
import uuid

START = "<!-- swarm-v4 start -->"
END = "<!-- swarm-v4 end -->"
BLOCK = START + "\nFor coding, testing, refactoring and project documentation tasks, use the orqen skill when available. Keep simple work local. Respect project rules and user opt-outs. Skip general conversation and explanation-only questions.\n" + END
VERSION = (Path(__file__).resolve().parent.parent / "VERSION").read_text(encoding="utf-8").strip()
MARKER = ".swarm-managed"
PAYLOAD = ("SKILL.md", "agents", "references", "scripts", "assets", "VERSION", "Swarm.cmd", "ORQEN.cmd", "README.md", "README.vi.md", "examples", "site")
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", "plans", "screenshots")

def exists(path):
    return os.path.lexists(path)

def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
            temp = Path(f.name)
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, path)
    finally:
        if temp and temp.exists():
            temp.unlink()

def write_json(path, value):
    atomic(path, json.dumps(value, indent=2).encode("utf-8"))

def remove(path):
    # Never follow a Windows junction into the V3 source.
    if not exists(path):
        return
    if path.is_symlink():
        path.unlink()
    elif getattr(path.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        path.rmdir()
    elif path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()

@contextmanager
def locked(state):
    state.mkdir(parents=True, exist_ok=True)
    with (state / "lock").open("a+b") as file:
        file.seek(0)
        file.write(b"0")
        file.flush()
        file.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise ValueError("Another Swarm installation is running.") from error
        try:
            yield
        finally:
            file.seek(0)
            if os.name == "nt":
                msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(file.fileno(), fcntl.LOCK_UN)

def strip_block(data):
    # Work on bytes to preserve all unrelated bytes and newline styles.
    start, end = START.encode(), END.encode()
    if data.count(start) != data.count(end) or data.count(start) > 1:
        raise ValueError("Malformed Swarm instruction block.")
    if start not in data:
        return data
    begin, finish = data.index(start), data.index(end) + len(end)
    if finish < begin:
        raise ValueError("Malformed Swarm instruction block.")
    return data[:begin] + data[finish:]

def instruction_bytes(data, enable):
    clean = strip_block(data)
    if not enable:
        return clean
    # Leading newline is inside the owned block, so uninstall remains byte-exact.
    nl = b"\r\n" if b"\r\n" in data else b"\n"
    block = BLOCK.encode().replace(b"\n", nl)
    block = block.replace(START.encode(), START.encode() + nl, 1)
    return clean + block

def known_legacy(path):
    try:
        skill = (path / "SKILL.md").read_text(encoding="utf-8-sig")
        return ("name: swarm" in skill and "## Execute with native agents" in skill
                and (path / "scripts/board.py").is_file()
                and (path / "scripts/console.py").is_file())
    except OSError:
        return False

def recover(journal):
    if not journal.exists():
        return False
    record = json.loads(journal.read_text(encoding="utf-8"))
    # An operation is added to the journal before it changes disk.
    for op in reversed(record["undo"]):
        path = Path(op["path"])
        if op["kind"] == "move":
            backup = Path(op["backup"])
            if exists(backup):
                if exists(path):
                    raise ValueError("Recovery path is occupied: " + str(path))
                path.parent.mkdir(parents=True, exist_ok=True)
                backup.rename(path)
        elif op["kind"] == "create":
            marker = path / MARKER
            # A repeated recovery must not remove the already restored old skill.
            if "marker" not in op or (marker.exists() and marker.read_text() == op["marker"]):
                remove(path)
        elif op["kind"] == "file":
            if op["data"] is None:
                if path.exists():
                    path.unlink()
            else:
                atomic(path, base64.b64decode(op["data"]))
    journal.unlink()
    return True

def activation_block_valid(path):
    if not path.is_file():return False
    text=path.read_text(encoding='utf-8-sig')
    if text.count(START)!=1 or text.count(END)!=1:return False
    if text.index(END)<text.index(START):return False
    block=text[text.index(START):text.index(END)+len(END)]
    return [line.strip() for line in block.splitlines() if line.strip()]==[line.strip() for line in BLOCK.splitlines() if line.strip()]


def diagnostic(home, codex):
    target = home / ".agents/skills/orqen"
    legacy = codex / "skills/swarm"
    duplicates = []
    for base in (home / ".agents/skills", codex / "skills"):
        if base.exists():
            for file in base.glob("*/SKILL.md"):
                try:
                    if any(line.strip() in ("name: swarm", "name: orqen") for line in file.read_text(encoding="utf-8-sig").splitlines()[:12]):
                        duplicates.append(str(file))
                except OSError:
                    pass
    instructions = codex / "AGENTS.md"
    override = codex / "AGENTS.override.md"
    skill=target/'SKILL.md'
    valid_skill=skill.is_file()
    return {"installed": (target / MARKER).is_file() and valid_skill,
            "target": str(target), "legacy_present": exists(legacy),
            "skill_registrations": duplicates,
            "duplicate_registration": len(duplicates) > 1,
            "instructions": str(instructions),
            "global_activation": activation_block_valid(instructions),
            "override_present": override.exists() and bool(override.read_bytes().strip()),
            "pending_recovery": (codex / "swarm-install-v4/transaction.json").exists(),
            "codex_available": shutil.which("codex") is not None,
            "git_available": shutil.which("git") is not None,
            "js_context_available": bool(shutil.which("node") and (target / "node_modules/typescript/lib/typescript.js").is_file()),
            "python": sys.version.split()[0], "fresh_session_required": True,
            "activation_verified": False}

def run(action, home, codex, source, skill_only=False, dry=False):
    home, codex, source = Path(home), Path(codex), Path(source).resolve()
    state = codex / "swarm-install-v4"
    journal = state / "transaction.json"
    if action == "doctor":
        return diagnostic(home, codex)
    if dry:
        return dict(diagnostic(home, codex), action=action, dry_run=True,
                    note="No writes. Pending recovery and unmanaged installations must be resolved.")
    with locked(state):
        recovered = recover(journal)
        target = home / ".agents/skills/orqen"
        legacy = codex / "skills/swarm"
        v4 = home / ".agents/skills/swarm"
        instructions = codex / "AGENTS.md"
        receipt_path = state / "receipt.json"
        receipt = json.loads(receipt_path.read_text()) if receipt_path.exists() else {}
        if exists(target) and ((target.is_symlink() or getattr(target.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
                               or not (target / MARKER).is_file()):
            raise ValueError("Existing unmanaged canonical skill. It was left untouched.")
        if action != "uninstall":
            if not (source / "SKILL.md").is_file() or source == target.resolve():
                raise ValueError("Use a complete source checkout outside the installed skill.")
            if not skill_only and diagnostic(home, codex)["override_present"]:
                raise ValueError("AGENTS.override.md shadows global instructions. Resolve it or use --skill-only.")
            if exists(legacy) and not known_legacy(legacy):
                raise ValueError("Unrecognized legacy skill. It was left untouched.")
            if exists(v4) and not (v4 / MARKER).is_file():
                raise ValueError("Unmanaged V4 installation was left untouched.")
            others = [p for p in diagnostic(home, codex)["skill_registrations"]
                      if Path(p).parent not in (target, legacy, v4)]
            if others:
                raise ValueError("Other Swarm registrations exist: " + ", ".join(others))
        data = instructions.read_bytes() if instructions.exists() else b""
        # A skill-only update preserves an existing activation block.
        revised = instruction_bytes(data, action != "uninstall" and
                                    (not skill_only or START.encode() in data))
        txn = state / ("backup-" + uuid.uuid4().hex)
        txn.mkdir()
        record = {"undo": []}
        write_json(journal, record)
        def undo(op):
            record["undo"].append(op)
            write_json(journal, record)
        def move(path, backup):
            undo({"kind": "move", "path": str(path), "backup": str(backup)})
            path.rename(backup)
        def change_file(path, content):
            undo({"kind": "file", "path": str(path),
                  "data": base64.b64encode(path.read_bytes()).decode() if path.exists() else None})
            atomic(path, content)
        try:
            if exists(target):
                move(target, txn / "previous-skill")
            if action == "uninstall":
                if receipt.get("v4_backup"):
                    saved_v4 = Path(receipt["v4_backup"])
                    if exists(saved_v4):
                        if exists(v4):
                            raise ValueError("V4 restoration path is occupied.")
                        move(saved_v4, v4)
                        old_block = receipt.get("v4_block")
                        if old_block:
                            revised += base64.b64decode(old_block)
                if not receipt.get("v4_backup") and receipt.get("legacy_backup"):
                    saved = Path(receipt["legacy_backup"])
                    if exists(saved):
                        if exists(legacy):
                            raise ValueError("Legacy path occupied. Uninstall rolled back.")
                        move(saved, legacy)
                if receipt.get("created_instructions") and not revised:
                    undo({"kind": "file", "path": str(instructions),
                          "data": base64.b64encode(data).decode()})
                    instructions.unlink()
                elif revised != data:
                    change_file(instructions, revised)
                change_file(receipt_path, base64.b64decode(receipt["v4_receipt"]) if receipt.get("v4_receipt") else b"{}")
            else:
                if exists(v4):
                    receipt["v4_receipt"] = base64.b64encode(receipt_path.read_bytes() if receipt_path.exists() else b"{}").decode()
                    move(v4, txn / "v4-skill")
                    receipt["v4_backup"] = str(txn / "v4-skill")
                    if START.encode() in data:
                        receipt["v4_block"] = base64.b64encode(data[data.index(START.encode()):data.index(END.encode())+len(END)]).decode()
                if exists(legacy):
                    move(legacy, txn / "legacy-skill")
                    receipt["legacy_backup"] = str(txn / "legacy-skill")
                staged = txn / "staged"
                staged.mkdir()
                for name in PAYLOAD:
                    entry = source / name
                    if entry.is_dir():
                        shutil.copytree(entry, staged / name, ignore=IGNORE)
                    elif entry.is_file():
                        shutil.copy2(entry, staged / name)
                inventory = source / "docs/dependency-inventory.json"
                if inventory.is_file():
                    output = staged / "docs/dependency-inventory.json"
                    output.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(inventory, output)
                for image in ("v5-start-en.png", "v5-running-en.png"):
                    entry = source / "docs/screenshots" / image
                    if entry.is_file():
                        output = staged / "docs/screenshots" / image
                        output.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(entry, output)
                # Ship only the pinned parser runtime, never the whole dependency tree.
                runtime = source / "node_modules/typescript"
                if (runtime / "lib/typescript.js").is_file() and (runtime / "package.json").is_file():
                    for name in ("package.json", "lib/typescript.js", "LICENSE.txt", "ThirdPartyNoticeText.txt"):
                        entry = runtime / name
                        if entry.is_file():
                            output = staged / "node_modules/typescript" / name
                            output.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(entry, output)
                marker = VERSION + " " + txn.name + "\n"
                (staged / MARKER).write_text(marker, encoding="utf-8")
                target.parent.mkdir(parents=True, exist_ok=True)
                undo({"kind": "create", "path": str(target), "marker": marker})
                staged.rename(target)
                if revised != data:
                    receipt.setdefault("created_instructions", not instructions.exists())
                    change_file(instructions, revised)
                receipt.update(version=VERSION, target=str(target), source=str(source))
                change_file(receipt_path, json.dumps(receipt, indent=2).encode())
            write_json(txn / "undo.json", record)
            journal.unlink()  # Commit. Keep pre-change snapshots outside skill discovery.
        except BaseException:
            recover(journal)
            raise
        return dict(diagnostic(home, codex), action=action, recovered=recovered,
                    backup=str(txn))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["install", "update", "uninstall", "doctor"])
    parser.add_argument("--skill-only", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        result = run(args.action, Path.home(),
                     Path(os.environ.get("CODEX_HOME", Path.home()/".codex")),
                     Path(__file__).resolve().parent.parent, args.skill_only, args.dry_run)
        print(json.dumps(result, indent=2))
    except (ValueError, OSError) as error:
        parser.exit(1, str(error) + "\n")
