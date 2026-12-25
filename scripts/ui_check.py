"""Optional real Chromium smoke test. Run with python -m scripts.ui_check."""

import os
import socket
import threading
import time

import uvicorn
from playwright.sync_api import expect, sync_playwright

from scripts.local import ROOT, cluster


def main():
    os.environ["CRSV_MODE"] = "offline"
    out = ROOT / "results" / "screens"
    out.mkdir(parents=True, exist_ok=True)
    with cluster():
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        config = uvicorn.Config(
            "app.main:app",
            host="127.0.0.1",
            port=port,
            proxy_headers=False,
            access_log=False,
            log_level="error",
        )
        server = uvicorn.Server(config)
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        try:
            for _ in range(150):
                if server.started:
                    break
                time.sleep(0.1)
            assert server.started
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(
                    executable_path=os.getenv("CRSV_CHROMIUM"), headless=True
                )
                page = browser.new_page(
                    viewport={"width": 1440, "height": 960}, timezone_id="Asia/Kolkata"
                )
                page.set_default_timeout(6000)
                errors = []
                page.on("pageerror", lambda exc: errors.append(type(exc).__name__))
                get = page.locator
                page.goto(f"http://127.0.0.1:{port}")
                expect(get("#mode")).to_contain_text("Offline")
                get("#save").click()
                get("#code").fill(os.environ["CRSV_TEACHER_TOKEN"])
                get("#connect").click()
                expect(get("#policyState")).to_contain_text("P1")
                get("#pause").check()
                get("#learn").click()
                expect(get("#verification")).to_contain_text("pending")
                get('nav a[href="#memory"]').click()
                get("#ledger summary").click()
                get("button[data-verify]").click()
                expect(get("#ledger")).to_contain_text("approved")
                get('nav a[href="#lab"]').click()
                get("#pause").uncheck()
                expect(get("#verification")).to_contain_text("L1")
                get("#reject").click()
                expect(get("#verification")).to_contain_text("L2 rejected")
                get("#compare").click()
                expect(get("#grades .on")).to_contain_text("Retrieved L1, P1")
                expect(get("#grades .off")).to_contain_text("Retrieved none")
                get("#join").click()
                expect(get("#coldResult")).to_contain_text("Retrieved L1, P1")
                get("#recall").click()
                expect(get("#coldResult")).to_contain_text("previously seen L1, P1")
                get("#join").click()
                expect(get("#coldResult")).to_contain_text("0 previous lookups")
                print("Teacher policy, learning, rejection, both grades and first lookup passed")
                for name in ("lab", "memory", "evaluation"):
                    page.locator(f'nav a[href="#{name}"]').click()
                    if name == "memory":
                        get("summary").last.click()
                        expect(get("#ledger")).to_contain_text("Confidence 0.50")
                    if name == "evaluation":
                        expect(get("#caseList tr").first).to_contain_text("h01")
                        get("#trial").click()
                        expect(get("#trialNotice")).to_contain_text(
                            "36 complete pairs", timeout=20000
                        )
                        get("#runFilter").select_option("1")
                        expect(get("#caseList tr")).to_have_count(12)
                    for width, height in ((1440, 960), (390, 844), (320, 680), (820, 900)):
                        page.set_viewport_size({"width": width, "height": height})
                        page.evaluate("window.scrollTo(0,0)")
                        assert page.evaluate(
                            "document.documentElement.scrollWidth <= innerWidth"
                        ), (name, width)
                        if width in (1440, 390):
                            page.screenshot(
                                path=out / f"{name}-{width}.png", full_page=name != "evaluation"
                            )
                    page.set_viewport_size({"width": 1440, "height": 960})
                    print(name, "passed desktop, tablet, 390px and 320px width checks")
                get("#runFilter").select_option("fail")
                expect(get("#caseList")).to_contain_text("No failed")
                page.set_viewport_size({"width": 390, "height": 844})
                get('nav a[href="#lab"]').click()
                get("#question").fill("2*(x+3)")
                get("#answer").fill("2*x+6")
                get("#compare").click()
                expect(get("#grades .on")).to_contain_text("Retrieved P1")
                get("#wrong").fill("-2*x+6")
                get("#learn").click()
                expect(get("#learnNote")).to_contain_text("Abstained")
                get('nav a[href="#memory"]').click()
                page.on("dialog", lambda d: d.accept())
                if not get("button[data-retire]").is_visible():
                    get("#ledger summary").last.click()
                get("button[data-retire]").click()
                expect(get("#ledger")).to_contain_text("retired")
                get('nav a[href="#lab"]').click()
                get("#join").click()
                expect(get("#coldResult")).to_contain_text("Retrieved P1")
                expect(get("#notice")).to_be_hidden()
                assert not errors, errors
                print("Mobile comparison, abstention, retirement and stale-ID exclusion passed")
                browser.close()
        finally:
            server.should_exit = True
            thread.join(10)


if __name__ == "__main__":
    main()
