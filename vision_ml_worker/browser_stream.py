import time
from typing import Dict, Any, List
from playwright.sync_api import sync_playwright


def capture_live_page(url: str, viewport_width: int = 1280, viewport_height: int = 800) -> Dict[str, Any]:
    console_errors: List[str] = []
    start_time = time.perf_counter()

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
            ],
        )
        context = browser.new_context(viewport={"width": viewport_width, "height": viewport_height})
        page = context.new_page()

        page.on(
            "console",
            lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
        )
        page.on("pageerror", lambda err: console_errors.append(str(err)))

        page.goto(url, wait_until="domcontentloaded", timeout=25000)
        page.wait_for_timeout(1200)
        load_ms = round((time.perf_counter() - start_time) * 1000, 2)

        dom_stats = page.evaluate(
            """() => {
                const allNodes = document.querySelectorAll('*').length;
                const brokenImages = Array.from(document.querySelectorAll('img'))
                    .filter(img => !img.complete || img.naturalWidth === 0)
                    .map(img => ({
                        src: img.src || 'missing-src',
                        rect: img.getBoundingClientRect().toJSON()
                    }));
                const htmlSnippet = document.body ? document.body.innerHTML.slice(0, 3000) : '';
                return { allNodes, brokenImages, htmlSnippet };
            }"""
        )

        screenshot_bytes = page.screenshot(full_page=False, type="png")
        browser.close()

    return {
        "screenshot_bytes": screenshot_bytes,
        "page_load_ms": load_ms,
        "console_errors": console_errors,
        "console_error_count": len(console_errors),
        "dom_node_count": dom_stats["allNodes"],
        "broken_images": dom_stats["brokenImages"],
        "html_snippet": dom_stats["htmlSnippet"],
    }
