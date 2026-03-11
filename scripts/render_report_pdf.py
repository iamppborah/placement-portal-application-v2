from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.project_settings import AppSettings
from scripts.generate_report import main as generate_report_main


def browser_candidates() -> list[Path]:
    candidates: list[Path] = []

    configured_path = str(AppSettings.PDF_BROWSER_PATH).strip()
    if configured_path:
        candidates.append(Path(configured_path).expanduser())

    playwright_cache = Path.home() / "Library" / "Caches" / "ms-playwright"
    if playwright_cache.exists():
        candidates.extend(
            sorted(
                playwright_cache.glob(
                    "chromium-*/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
                ),
                reverse=True,
            )
        )

    candidates.extend(
        [
            Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
            Path("/Applications/Chromium.app/Contents/MacOS/Chromium"),
            Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
        ]
    )

    resolved: list[Path] = []
    seen: set[Path] = set()
    for candidate in candidates:
        if candidate.exists() and candidate not in seen:
            resolved.append(candidate)
            seen.add(candidate)
    return resolved


def main() -> None:
    generate_report_main()

    html_path = Path(AppSettings.REPORT_HTML_PATH).resolve()
    pdf_path = Path(AppSettings.REPORT_PDF_PATH).resolve()
    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    launch_kwargs = {
        "headless": True,
        "args": [
            "--no-sandbox",
            "--allow-file-access-from-files",
        ],
    }

    candidates = browser_candidates()
    if candidates:
        launch_kwargs["executable_path"] = str(candidates[0])

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(**launch_kwargs)
        page = browser.new_page()
        page.goto(html_path.as_uri(), wait_until="load")
        page.pdf(
            path=str(pdf_path),
            format="A4",
            print_background=True,
            display_header_footer=False,
            prefer_css_page_size=True,
            margin={
                "top": "12mm",
                "right": "12mm",
                "bottom": "12mm",
                "left": "12mm",
            },
        )
        browser.close()

    if not pdf_path.exists():
        raise RuntimeError(f"Expected PDF was not created at {pdf_path}")

    print(f"Generated PDF report at {pdf_path}")


if __name__ == "__main__":
    main()
