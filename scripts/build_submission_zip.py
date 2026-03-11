from __future__ import annotations

import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.project_settings import AppSettings


ZIP_PATH = Path(AppSettings.SUBMISSION_ZIP_PATH)
PROJECT_ROOT_NAME = AppSettings.PROJECT_SLUG

INCLUDED_PATHS = [
    "README.md",
    ".gitignore",
    "app.py",
    "celery_worker.py",
    "api.yaml",
    "pyproject.toml",
    "uv.lock",
    "backend",
    "frontend",
    "tests",
    "scripts",
    "report",
]

EXCLUDED_NAMES = {
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    ".uv-cache",
    ".venv",
    ".git",
    "instance",
    "debug_er.jpg",
}


def should_skip(path: Path) -> bool:
    if any(part in EXCLUDED_NAMES for part in path.parts):
        return True
    if path.parts and path.parts[0] == "report" and path.name.startswith("_"):
        return True
    return False


def collect_files() -> list[Path]:
    files: list[Path] = []
    for relative in INCLUDED_PATHS:
        source = ROOT_DIR / relative
        if not source.exists():
            continue
        if source.is_file():
            files.append(source)
            continue
        for file_path in source.rglob("*"):
            if file_path.is_file() and not should_skip(file_path.relative_to(ROOT_DIR)):
                files.append(file_path)
    return sorted(set(files))


def build_zip() -> list[Path]:
    files = collect_files()
    ZIP_PATH.unlink(missing_ok=True)
    with ZipFile(ZIP_PATH, "w", compression=ZIP_DEFLATED) as archive:
        for file_path in files:
            relative = file_path.relative_to(ROOT_DIR)
            archive_name = Path(PROJECT_ROOT_NAME) / relative
            archive.write(file_path, archive_name.as_posix())
    return files


def validate_zip() -> tuple[str, int]:
    with ZipFile(ZIP_PATH) as archive:
        names = [name for name in archive.namelist() if name and not name.endswith("/")]
        roots = {Path(name).parts[0] for name in names}
        if roots != {PROJECT_ROOT_NAME}:
            raise RuntimeError(f"Unexpected zip root folders: {sorted(roots)}")

        py_files = [name for name in names if name.endswith(".py")]
        if not py_files:
            raise RuntimeError("Submission zip does not contain any Python files.")

        if f"{PROJECT_ROOT_NAME}/report/placement_portal_report.pdf" not in names:
            raise RuntimeError("Submission zip is missing the PDF report.")

        if f"{PROJECT_ROOT_NAME}/api.yaml" not in names:
            raise RuntimeError("Submission zip is missing api.yaml.")

        return PROJECT_ROOT_NAME, len(names)


def main() -> None:
    files = build_zip()
    root_name, file_count = validate_zip()
    print(f"Built submission zip at {ZIP_PATH}")
    print(f"Zip root folder: {root_name}")
    print(f"Files included: {len(files)} source files, {file_count} archived entries")


if __name__ == "__main__":
    main()
