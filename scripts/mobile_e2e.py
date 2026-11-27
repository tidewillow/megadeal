"""Real Chromium mobile dashboard proof using the shared stdlib CDP client.

Exit 0: pass; 1: failure; 2: Chromium missing or a required port is busy.
Only a temporary config/database/profile and loopback HTTP are used.
"""

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

from extension_e2e import (CDP, DEVTOOLS, E2EError, ORIGIN, ROOT, Report, Unavailable,
                           check_port, find_chromium, local_json, local_request,
                           require, stop_process, wait_for)


def seed_fixture(directory):
    sys.path.insert(0, str(ROOT))
    from megadeal.sanitize import clean_fetched_text
    from megadeal.store import Store
    from megadeal.trials import claim_deal
    from megadeal.utils import clean_text

    now = datetime.now(timezone.utc)
    database = directory / "mobile.sqlite3"
    config = directory / "config.yaml"
    config.write_text(json.dumps({"database": str(database), "sources": [], "rss_feeds": [],
                                  "snapshot_path": str(directory / "snapshots"),
                                  "opds_root": str(directory / "catalog"),
                                  "media_preview_root": str(directory / "previews"),
                                  "notify": {"enabled": False, "targets": []}}), encoding="utf-8")
    with Store(database) as store:
        titles = ("手机测试 AI toolkit local fixture", "手机测试 Photo assets mock sample", "手机测试 Notes reader regression")
        for index, title in enumerate(titles):
            store.upsert_deal({"title": clean_text(title), "url": "https://example.test/mobile/" + str(index),
                               "source": "Mobile fixture", "category": "ai", "method": "free", "score": 90,
                               "summary": clean_fetched_text("临时测试数据；没有在线优惠或领取操作。 " + "longword" * 18),
                               "raw": clean_fetched_text("Free synthetic fixture, not a live offer."),
                               "published_at": now.isoformat(), "verdict": "genuinely_free", "requirement": "email_only",
                               "score_breakdown": {"source": "rules", "components": [
                                   {"name": "base", "points": 40, "detail": "Base score for every valid deal"}]}})
        identifier = store.list_deals()[0]["id"]
        claim_deal(store, identifier, trial_end=(now + timedelta(days=7)).isoformat(),
                   renewal_date=(now + timedelta(days=8)).isoformat(), usage_manual="手动测试记录")
    return config, identifier


BUTTONS = """(() => {
 const buttons=[...document.querySelectorAll('button')];
 return buttons.map((button,index)=>({index,text:button.textContent.trim(),
  field:button.dataset.field||'',height:button.getBoundingClientRect().height}));
})()"""


def check_page(page, path, expected, language, report):
    page.call("Page.navigate", {"url": ORIGIN + path})
    wait_for(lambda: page.evaluate("location.href === " + json.dumps(ORIGIN + path)
                                  + " && document.readyState === 'complete' && !!document.querySelector('main')"), "page " + path)
    metrics = page.evaluate("({width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scroll:document.documentElement.scrollWidth,"
                            "lang:document.documentElement.lang,text:document.body.innerText})")
    require(metrics["width"] == 390 and metrics["height"] == 844 and metrics["dpr"] == 3,
            path + ": unexpected device metrics " + json.dumps({key: metrics[key] for key in ("width", "height", "dpr", "scroll")}))
    require(metrics["scroll"] <= metrics["width"] + 1, path + ": horizontal page overflow " + str(metrics["scroll"]))
    require(metrics["lang"] == ("zh-CN" if language == "zh" else "en") and expected in metrics["text"],
            path + ": incorrect UI language")
    buttons = page.evaluate(BUTTONS)
    require(page.evaluate("[...document.querySelectorAll('button,input,select,textarea')].filter(control=>"
                          "control.getClientRects().length && control.type!=='hidden').every(control=>"
                          "control.getBoundingClientRect().height>=44)"), path + ": a visible control is below 44px")
    targets = [row for row in buttons if row["field"] in {"claimed", "favorite"}
               or row["text"] == ("筛选" if language == "zh" else "Filter")]
    if path.split("?")[0] in {"/deals", "/catalog"}:
        require(any(row["text"] in {"筛选", "Filter"} for row in targets), path + ": missing Filter button")
    if path.split("?")[0] == "/" or path.split("?")[0].startswith("/deals"):
        require({"claimed", "favorite"} <= {row["field"] for row in targets}, path + ": missing deal actions")
    for target in targets:
        rectangle = page.evaluate("(() => {const button=document.querySelectorAll('button')[" + str(target["index"]) + "];"
                                  "button.scrollIntoView({block:'center',inline:'nearest'});const box=button.getBoundingClientRect();"
                                  "return {x:box.x,y:box.y,right:box.right,bottom:box.bottom,height:box.height};})()")
        require(rectangle["height"] >= 44, path + ": touch target is too short")
        require(rectangle["x"] >= -1 and rectangle["right"] <= 391 and rectangle["y"] >= -1 and rectangle["bottom"] <= 845,
                path + ": scrolled touch target is outside viewport")
    require(page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), path + ": scrolling exposed overflow")
    report.output(f"PAGE {language} {path}: {metrics['width']}×{metrics['height']}, DPR {metrics['dpr']}, "
                  f"scrollWidth {metrics['scroll']}, {len(targets)} touch targets ≥44px and in viewport")
    return len(targets)


def browser_run(report, directory):
    chromium = find_chromium()
    if chromium is None:
        raise Unavailable("Chromium not found")
    for port in (8765, 9222):
        try:
            check_port(port)
        except E2EError as error:
            if "busy" in str(error):
                raise Unavailable(str(error)) from None
            raise
    app = browser = None
    clients = []
    app_log, browser_log = tempfile.TemporaryFile(), tempfile.TemporaryFile()
    try:
        config, identifier = seed_fixture(directory)
        environment = {name: value for name, value in os.environ.items()
                       if not name.startswith("MEGADEAL_") and "proxy" not in name.lower()}
        environment["PYTHONPATH"] = str(ROOT)
        environment["PYTHONNOUSERSITE"] = "1"
        app = subprocess.Popen([sys.executable, "-m", "megadeal", "--config", str(config), "--ui-only",
                                "--host", "127.0.0.1", "--port", "8765"], cwd=directory,
                               env=environment, stdout=app_log, stderr=subprocess.STDOUT, start_new_session=True)
        wait_for(lambda: local_request(ORIGIN + "/")[0] == 200, "mobile app", process=app)
        browser = subprocess.Popen([
            str(chromium), "--headless=new", "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage",
            "--proxy-server=direct://", "--proxy-bypass-list=*", "--disable-background-networking",
            "--disable-component-update", "--disable-sync", "--disable-domain-reliability", "--disable-default-apps",
            "--no-first-run", "--no-default-browser-check", "--disable-quic",
            "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
            "--disable-features=MediaRouter,OptimizationHints,AutofillServerCommunication,CertificateTransparencyComponentUpdater",
            "--remote-debugging-address=127.0.0.1", "--remote-debugging-port=9222",
            "--user-data-dir=" + str(directory / "chromium"), "about:blank"],
            env=environment, stdout=browser_log, stderr=subprocess.STDOUT, start_new_session=True)
        version = wait_for(lambda: local_json(DEVTOOLS + "/json/version"), "mobile DevTools", process=browser)
        controller = CDP(version["webSocketDebuggerUrl"], "mobile browser")
        clients.append(controller)
        target_id = controller.call("Target.createTarget", {"url": "about:blank"})["targetId"]
        target = wait_for(lambda: next((row for row in local_json(DEVTOOLS + "/json/list") if row["id"] == target_id), None), "mobile target")
        page = CDP(target["webSocketDebuggerUrl"], "mobile page")
        clients.append(page)
        for domain in ("Runtime", "Log", "Network", "Page"):
            page.call(domain + ".enable")
        page.call("Emulation.setDeviceMetricsOverride", {"width": 390, "height": 844, "deviceScaleFactor": 3,
                                                         "mobile": True, "screenWidth": 390, "screenHeight": 844})
        page.call("Network.setUserAgentOverride", {"userAgent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148",
                                                   "acceptLanguage": "", "platform": "iPhone"})
        page.call("Network.setExtraHTTPHeaders", {"headers": {"Accept-Language": ""}})
        pages = [("/", "今日精选", "Today's best"), ("/deals", "仅免费", "Free only"),
                 (f"/deals/{identifier}", "评分明细", "Score breakdown"), ("/trials", "我的试用", "My trials"),
                 ("/catalog", "资源目录", "Catalog"), ("/verticals", "免费域名", "Free domains")]
        total_targets = 0
        for path, chinese, english in pages:
            with report.check("mobile zh + English toggle " + path):
                page.call("Network.clearBrowserCookies")
                total_targets += check_page(page, path, chinese, "zh", report)
                toggle = page.evaluate("document.querySelector('.language-toggle a[lang=en]').getAttribute('href')")
                require(toggle == path + "?lang=en", "Toggle does not preserve path")
                total_targets += check_page(page, toggle, english, "en", report)
        with report.check("filter preservation, translated action labels and mobile detail form"):
            filtered = "/deals?category=ai&min_score=60&lang=zh"
            check_page(page, filtered, "仅免费", "zh", report)
            toggle = page.evaluate("document.querySelector('.language-toggle a[lang=en]').getAttribute('href')")
            require("category=ai" in toggle and "min_score=60" in toggle, "Toggle dropped filters")
            check_page(page, toggle, "Free only", "en", report)
            check_page(page, f"/deals/{identifier}?lang=zh", "评分明细", "zh", report)
            for field, expected in (("claimed", "领取"), ("favorite", "已收藏")):
                selector = f"button[data-field='{field}']"
                page.evaluate("document.querySelector(" + json.dumps(selector) + ").click()")
                wait_for(lambda: page.evaluate("document.querySelector(" + json.dumps(selector) + ").textContent") == expected, "translated " + field)
            require(page.evaluate("[...document.querySelectorAll('form.filters input,form.filters select')].every(control=>"
                                  "control.getBoundingClientRect().height>=44 && control.getBoundingClientRect().right<=innerWidth+1)"),
                    "Detail form controls do not fit")
        with report.check("extra mobile deck/settings/status/price-protection and font/search surfaces"):
            for path, chinese in (("/deck", "分栏阅读"), ("/settings", "通知语言"), ("/status", "采集状态"),
                                  ("/price-protection", "价格保护"), ("/catalog/search", "搜索资源目录"),
                                  ("/verticals/free-fonts", "免费字体")):
                check_page(page, path + "?lang=zh", chinese, "zh", report)
        with report.check("desktop table, filter row and overview card grid"):
            page.call("Emulation.setDeviceMetricsOverride", {"width": 1280, "height": 900, "deviceScaleFactor": 1, "mobile": False})
            page.call("Page.navigate", {"url": ORIGIN + "/deals?lang=en"})
            wait_for(lambda: page.evaluate("location.pathname==='/deals' && document.readyState==='complete'"), "desktop deals")
            require(page.evaluate("getComputedStyle(document.querySelector('.deals-table')).display==='table' && "
                                  "getComputedStyle(document.querySelector('.deals-table td')).display==='table-cell' && "
                                  "getComputedStyle(document.querySelector('.filters')).flexDirection==='row'"),
                    "Mobile rules changed the desktop table or filters")
            page.call("Page.navigate", {"url": ORIGIN + "/?lang=en"})
            wait_for(lambda: page.evaluate("location.pathname==='/' && document.readyState==='complete'"), "desktop overview")
            require(page.evaluate("getComputedStyle(document.querySelector('.cards')).gridTemplateColumns.split(' ').length>1"),
                    "Desktop cards no longer use multiple columns")
        with report.check("zero console errors and zero external requests"):
            page.call("Runtime.evaluate", {"expression": "true"})
            errors, outside = [], []
            for event in page.snapshot_events():
                method, params = event.get("method"), event.get("params", {})
                if method == "Runtime.exceptionThrown":
                    errors.append("uncaught JavaScript exception")
                elif method == "Runtime.consoleAPICalled" and params.get("type") == "error":
                    errors.append("console.error")
                elif method == "Log.entryAdded" and params.get("entry", {}).get("level") == "error":
                    errors.append(params["entry"].get("text", "browser error"))
                elif method == "Network.requestWillBeSent":
                    url = params.get("request", {}).get("url", "")
                    parsed = urlsplit(url)
                    if parsed.scheme in {"http", "https", "ws", "wss"} and parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
                        outside.append(url)
            report.output(f"Mobile core: 12 page/language cases; {total_targets} touch checks; console errors: {len(errors)}; external requests: {len(outside)}")
            require(not errors, "Console errors: " + json.dumps(errors))
            require(not outside, "External requests: " + json.dumps(outside))
    except BaseException:
        for name, stream in (("app", app_log), ("Chromium", browser_log)):
            stream.seek(0)
            diagnostics = stream.read().decode("utf-8", "replace")[-4000:]
            if diagnostics:
                report.output(name + " diagnostics:\n" + diagnostics)
        raise
    finally:
        for client in reversed(clients):
            client.close()
        stop_process(browser)
        stop_process(app)
        app_log.close()
        browser_log.close()


def main():
    report = Report()

    def interrupted(signum, frame):
        raise E2EError("Mobile E2E interrupted or exceeded its 260-second deadline")

    previous_alarm = signal.signal(signal.SIGALRM, interrupted)
    previous_term = signal.signal(signal.SIGTERM, interrupted)
    signal.alarm(260)
    try:
        with tempfile.TemporaryDirectory(prefix="megadeal-mobile-e2e-") as temporary:
            browser_run(report, Path(temporary))
    except Unavailable as error:
        report.output("SKIP: " + str(error))
        return 2
    except (Exception, KeyboardInterrupt) as error:
        report.output("FAIL: " + str(error))
        return 1
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous_alarm)
        signal.signal(signal.SIGTERM, previous_term)
    report.output(f"PASS summary: {report.passed} mobile checks passed; 0 failed; temporary profile and servers removed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
