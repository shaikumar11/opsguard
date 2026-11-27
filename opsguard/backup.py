"""Backups with checksum manifests, retention and restore verification."""
import hashlib
import json
import os
import tarfile
import tempfile
import time
from pathlib import Path
from typing import Dict, List


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_manifest(src: Path) -> Dict[str, str]:
    src = Path(src)
    return {str(p.relative_to(src)).replace(os.sep, "/"): sha256(p)
            for p in sorted(src.rglob("*")) if p.is_file()}


def create_backup(src: Path, dest_dir: Path, name: str = None) -> Path:
    src, dest_dir = Path(src), Path(dest_dir)
    if not src.is_dir():
        raise FileNotFoundError(f"source not found: {src}")
    dest_dir.mkdir(parents=True, exist_ok=True)
    stamp = name or time.strftime("%Y%m%d-%H%M%S")
    archive = dest_dir / f"backup-{stamp}.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(src, arcname="data")
    manifest = {"created": stamp, "files": build_manifest(src)}
    (dest_dir / f"backup-{stamp}.manifest.json").write_text(json.dumps(manifest, indent=2))
    return archive


def _safe_extract(tar: tarfile.TarFile, target: Path):
    base = target.resolve()
    for m in tar.getmembers():
        if not str((base / m.name).resolve()).startswith(str(base)):
            raise ValueError(f"unsafe path in archive: {m.name}")
    tar.extractall(target)


def verify_restore(archive: Path) -> dict:
    """DR drill: restore to a temp dir, compare with the manifest, time it (RTO)."""
    archive = Path(archive)
    manifest_path = archive.with_name(archive.name.replace(".tar.gz", ".manifest.json"))
    if not manifest_path.exists():
        raise FileNotFoundError(f"manifest missing for {archive.name}")
    expected = json.loads(manifest_path.read_text())["files"]
    start = time.perf_counter()
    with tempfile.TemporaryDirectory() as tmp:
        with tarfile.open(archive, "r:gz") as tar:
            _safe_extract(tar, Path(tmp))
        actual = build_manifest(Path(tmp) / "data")
    elapsed = time.perf_counter() - start
    missing = sorted(set(expected) - set(actual))
    extra = sorted(set(actual) - set(expected))
    corrupt = sorted(f for f in expected if f in actual and expected[f] != actual[f])
    return {"archive": archive.name, "files": len(expected), "missing": missing,
            "extra": extra, "corrupt": corrupt, "restore_seconds": round(elapsed, 3),
            "ok": not (missing or extra or corrupt)}


def apply_retention(dest_dir: Path, keep: int) -> List[str]:
    """Keep the newest N backups, delete older archives and manifests."""
    dest_dir = Path(dest_dir)
    archives = sorted(dest_dir.glob("backup-*.tar.gz"))
    removed = []
    for a in archives[:max(len(archives) - keep, 0)]:
        a.with_name(a.name.replace(".tar.gz", ".manifest.json")).unlink(missing_ok=True)
        a.unlink()
        removed.append(a.name)
    return removed
