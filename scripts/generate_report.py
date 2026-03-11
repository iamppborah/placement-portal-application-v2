from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.project_settings import AppSettings
from scripts.submission_content import (
    build_api_spec_yaml,
    build_er_diagram_svg,
    build_report_html,
)


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def main() -> None:
    ensure_parent(AppSettings.REPORT_TEMPLATE_PATH)
    ensure_parent(AppSettings.REPORT_HTML_PATH)
    ensure_parent(AppSettings.ER_DIAGRAM_PATH)
    ensure_parent(AppSettings.API_SPEC_PATH)

    AppSettings.REPORT_HTML_PATH.write_text(build_report_html(), encoding="utf-8")
    AppSettings.ER_DIAGRAM_PATH.write_text(build_er_diagram_svg(), encoding="utf-8")
    AppSettings.API_SPEC_PATH.write_text(build_api_spec_yaml(), encoding="utf-8")

    print(f"Generated report HTML at {AppSettings.REPORT_HTML_PATH}")
    print(f"Generated ER diagram SVG at {AppSettings.ER_DIAGRAM_PATH}")
    print(f"Generated API spec at {AppSettings.API_SPEC_PATH}")


if __name__ == "__main__":
    main()
