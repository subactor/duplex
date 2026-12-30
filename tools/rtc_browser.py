"""Optional browser test for a local, already-running Studio lab. No system devices."""
import argparse
import json
from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save-fixture", action="store_true",
                        help="Also persist and replay the pinned synthetic case")
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            page = browser.new_page(permissions=[])
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route("**/*", lambda route: route.continue_()
                       if route.request.url.startswith("http://127.0.0.1:8045/")
                       else route.abort())
            page.goto("http://127.0.0.1:8045/studio/rtc")
            page.click("#go")
            page.wait_for_function("""() => !document.querySelector('#save').disabled &&
              document.querySelector('#video').videoWidth > 0 &&
              +document.querySelector('#frames').textContent >= 2 &&
              document.querySelector('#sound').textContent.split(' / ').length === 2 &&
              document.querySelector('#sound').textContent.split(' / ').every(v=>Number(v)>0) &&
              document.querySelector('#preview').textContent.startsWith('CHECK')""", timeout=25000)
            evidence = {k:page.inner_text("#"+k) for k in ("frames","sound","preview")}
            evidence["storage"] = "NOT_RUN"
            if args.save_fixture:
                page.check("#lost")
                page.click("#save")
                page.wait_for_function("() => document.querySelector('#log').textContent.includes('Pominięto ACK')")
                page.uncheck("#lost")
                page.click("#save")
                page.wait_for_function("() => document.querySelector('#log').textContent.includes('RECORDED_DUP')")
                page.click("#end")
                page.reload()
                page.click("#poll")
                page.wait_for_function("() => document.querySelector('#state').textContent==='ADVICE'")
                if "kursor 2" not in page.inner_text("#log"):
                    raise RuntimeError("Unexpected cursor")
                evidence["storage"] = "ADVICE_UNVERIFIED"
            else:
                page.click("#end")
            if errors or not page.is_enabled("#go") or not page.is_disabled("#save"):
                raise RuntimeError(str(errors) or "Cleanup failed")
            print(json.dumps(evidence,ensure_ascii=False))
        finally:
            browser.close()


if __name__ == "__main__":
    main()
