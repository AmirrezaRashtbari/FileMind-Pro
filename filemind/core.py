from __future__ import annotations

import csv
import hashlib
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

CATEGORIES = {
    "Images": {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".tiff", ".svg", ".ico", ".heic"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".xls", ".xlsx", ".ppt", ".pptx", ".csv"},
    "Videos": {".mp4", ".mkv", ".mov", ".avi", ".wmv", ".webm", ".m4v"},
    "Audio": {".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".wma"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2"},
    "Code": {".py", ".js", ".ts", ".html", ".css", ".java", ".cpp", ".c", ".h", ".cs", ".php", ".go", ".rs", ".json", ".xml", ".yml", ".yaml", ".toml", ".md", ".sql"},
    "Installers": {".exe", ".msi", ".dmg", ".deb", ".rpm", ".apk"},
}

@dataclass(frozen=True)
class FileRecord:
    path: Path
    size: int
    extension: str
    category: str
    modified: float

@dataclass(frozen=True)
class MoveOperation:
    source: Path
    destination: Path
    size: int

def categorize(path: Path) -> str:
    ext = path.suffix.lower()
    for category, extensions in CATEGORIES.items():
        if ext in extensions:
            return category
    return "Other"

def scan_directory(root: str | Path, recursive: bool = True) -> list[FileRecord]:
    root = Path(root).expanduser().resolve()
    if not root.exists() or not root.is_dir():
        raise ValueError("Please choose an existing folder.")
    iterator: Iterable[Path] = root.rglob("*") if recursive else root.iterdir()
    records = []
    for path in iterator:
        try:
            if path.is_file() and not path.is_symlink():
                stat = path.stat()
                records.append(FileRecord(path, stat.st_size, path.suffix.lower(), categorize(path), stat.st_mtime))
        except OSError:
            continue
    return sorted(records, key=lambda r: str(r.path).lower())

def sha256_file(path: str | Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as file:
        for chunk in iter(lambda: file.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()

def find_duplicates(records: list[FileRecord]) -> list[list[FileRecord]]:
    by_size: dict[int, list[FileRecord]] = defaultdict(list)
    for record in records:
        if record.size > 0:
            by_size[record.size].append(record)
    groups = []
    for same_size in by_size.values():
        if len(same_size) < 2:
            continue
        by_hash: dict[str, list[FileRecord]] = defaultdict(list)
        for record in same_size:
            try:
                by_hash[sha256_file(record.path)].append(record)
            except OSError:
                continue
        groups.extend(group for group in by_hash.values() if len(group) > 1)
    return sorted(groups, key=lambda group: (-group[0].size, str(group[0].path)))

def category_summary(records: list[FileRecord]) -> dict[str, dict[str, int]]:
    result = defaultdict(lambda: {"count": 0, "bytes": 0})
    for item in records:
        result[item.category]["count"] += 1
        result[item.category]["bytes"] += item.size
    return dict(result)

def build_plan(records: list[FileRecord], destination_root: str | Path) -> list[MoveOperation]:
    destination_root = Path(destination_root).expanduser().resolve()
    plan, reserved = [], set()
    source_paths = {r.path.resolve() for r in records}
    for record in records:
        target_dir = destination_root / record.category
        candidate = target_dir / record.path.name
        counter = 1
        while candidate in reserved or (candidate.exists() and candidate.resolve() not in source_paths):
            candidate = target_dir / f"{record.path.stem} ({counter}){record.path.suffix}"
            counter += 1
        reserved.add(candidate)
        if record.path.resolve() != candidate.resolve():
            plan.append(MoveOperation(record.path, candidate, record.size))
    return plan

def execute_plan(plan: list[MoveOperation]) -> list[tuple[Path, Path]]:
    completed = []
    try:
        for operation in plan:
            operation.destination.parent.mkdir(parents=True, exist_ok=True)
            if operation.destination.exists():
                raise FileExistsError(f"Destination already exists: {operation.destination}")
            if not operation.source.exists():
                raise FileNotFoundError(f"Source no longer exists: {operation.source}")
            operation.source.replace(operation.destination)
            completed.append((operation.destination, operation.source))
    except OSError:
        undo_moves(completed)
        raise
    return completed

def undo_moves(completed: list[tuple[Path, Path]]) -> list[str]:
    errors = []
    for current, original in reversed(completed):
        try:
            if current.exists():
                original.parent.mkdir(parents=True, exist_ok=True)
                if original.exists():
                    raise FileExistsError(f"Original path is occupied: {original}")
                current.replace(original)
        except OSError as exc:
            errors.append(f"{current}: {exc}")
    return errors

def export_csv(records: list[FileRecord], destination: str | Path) -> None:
    with Path(destination).open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle)
        writer.writerow(["name", "category", "extension", "size_bytes", "modified_timestamp", "full_path"])
        for item in records:
            writer.writerow([item.path.name, item.category, item.extension, item.size, item.modified, str(item.path)])

def format_size(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return f"{int(value)} B" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} TB"
