"""Check an extracted ORQEN archive against its file manifest."""
import hashlib
import json
from pathlib import Path

def inspect(root):
    root=Path(root).resolve()
    manifest=root/"manifest.json"
    if not manifest.is_file():
        return dict(status="unavailable",reason="No distribution manifest is present.")
    if manifest.stat().st_size>2_000_000:
        raise ValueError("Distribution manifest is too large.")
    values=json.loads(manifest.read_text())
    if not isinstance(values,dict) or len(values)>10000:
        raise ValueError("Invalid distribution manifest.")
    failures=[]
    for name,expected in values.items():
        if not isinstance(name,str) or not isinstance(expected,str):
            raise ValueError("Invalid manifest entry.")
        file=(root/name).resolve()
        if not file.is_relative_to(root) or Path(name).is_absolute():
            raise ValueError("Manifest path escapes the distribution.")
        if not file.is_file() or hashlib.sha256(file.read_bytes()).hexdigest()!=expected:
            failures.append(name)
    return dict(status="passed" if not failures else "failed",files=len(values),failures=failures,
                scope="Checks internal consistency. Compare the archive SHA-256 with a trusted release source for authenticity.")
