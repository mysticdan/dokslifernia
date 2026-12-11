#!/usr/bin/env python3
"""Exercise login, reflow, accessible controls and HTMX with sandboxed Chrome."""
import json
import os
import select
import subprocess
import sys
import tempfile
import time
from pathlib import Path


class Browser:
    def __init__(self, profile):
        browser_read, self.write = os.pipe()
        self.read, browser_write = os.pipe()
        # Chrome uses descriptors 3 and 4 for null-delimited DevTools messages.
        self.proc = subprocess.Popen(
            ["bash", "-c",
             'exec 3<&"$1" 4>&"$2"; shift 2; exec "$@"',
             "browser", str(browser_read), str(browser_write),
             os.environ.get("CHROME", "google-chrome"), "--headless",
             "--remote-debugging-pipe", "--no-first-run", "--disable-background-networking",
             f"--user-data-dir={profile}", "about:blank"],
            pass_fds=(browser_read, browser_write), stdout=subprocess.DEVNULL,
        )
        os.close(browser_read)
        os.close(browser_write)
        self.buffer = b""
        self.counter = 0
        self.session = None

    def close(self):
        os.close(self.write)
        os.close(self.read)
        if self.proc.poll() is None:
            self.proc.terminate()
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()

    def call(self, method, params=None):
        self.counter += 1
        message = {"id": self.counter, "method": method, "params": params or {}}
        if self.session:
            message["sessionId"] = self.session
        os.write(self.write, json.dumps(message).encode() + b"\0")
        deadline = time.monotonic() + 15
        while True:
            if b"\0" not in self.buffer:
                if not select.select([self.read], [], [], max(0, deadline - time.monotonic()))[0]:
                    raise TimeoutError(method)
                chunk = os.read(self.read, 65536)
                if not chunk:
                    raise RuntimeError(f"Chrome exited before responding to {method}")
                self.buffer += chunk
                continue
            raw, self.buffer = self.buffer.split(b"\0", 1)
            response = json.loads(raw)
            if response.get("id") == self.counter:
                if "error" in response:
                    raise RuntimeError(f"{method}: {response['error']}")
                return response["result"]

    def eval(self, expression):
        result = self.call("Runtime.evaluate", {"expression": expression, "returnByValue": True})
        if "exceptionDetails" in result:
            raise RuntimeError("browser expression failed")
        return result["result"].get("value")

    def wait_for(self, expression):
        deadline = time.monotonic() + 12
        while time.monotonic() < deadline:
            if self.eval(expression):
                return
            time.sleep(.15)
        state = self.eval("({title: document.title, status: document.querySelector('[role=alert]')?.textContent})")
        raise AssertionError((expression, state))

    def viewport(self, width, height):
        self.call("Emulation.setDeviceMetricsOverride", {
            "width": width, "height": height, "deviceScaleFactor": 1, "mobile": False,
        })
        assert self.eval("document.documentElement.scrollWidth <= innerWidth"), width

    def accessible(self, role, name):
        result = self.call("Accessibility.getFullAXTree")
        assert any(not node["ignored"] and node.get("role", {}).get("value") == role
                   and node.get("name", {}).get("value") == name for node in result["nodes"]), (role, name)


def main():
    origin = os.environ.get("DOKSLIFERNIA_ORIGIN", "http://127.0.0.1:3000")
    image = str(Path(sys.argv[1]).resolve(strict=True))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        browser = Browser(profile)
        try:
            target = browser.call("Target.createTarget", {"url": "about:blank"})
            browser.session = browser.call("Target.attachToTarget", {
                "targetId": target["targetId"], "flatten": True,
            })["sessionId"]
            browser.call("Page.navigate", {"url": origin})
            browser.wait_for("!!document.querySelector('#username')")
            browser.viewport(320, 640)
            browser.accessible("textbox", "Username")
            browser.accessible("button", "Sign in")
            user = json.dumps(os.environ.get("DOKSLIFERNIA_BENCH_USER", "benchmark"))
            password = json.dumps(os.environ["DOKSLIFERNIA_BENCH_PASSWORD"])
            browser.eval(f"document.querySelector('#username').value={user};"
                         f"document.querySelector('#password').value={password};"
                         "document.querySelector('form').requestSubmit()")
            browser.wait_for("!!document.querySelector('#image') && typeof htmx === 'object'")
            browser.accessible("button", "Investigate")
            root = browser.call("DOM.getDocument")["root"]["nodeId"]
            node = browser.call("DOM.querySelector", {"nodeId": root, "selector": "#image"})
            browser.call("DOM.setFileInputFiles", {"nodeId": node["nodeId"], "files": [image]})
            navigation_start = browser.eval("performance.timeOrigin")
            browser.eval("document.querySelector('form[hx-post]').requestSubmit()")
            browser.wait_for("!!document.querySelector('#results #report')")
            assert browser.eval("performance.timeOrigin") == navigation_start, "HTMX navigated"
            for width, height in [(320, 640), (768, 900), (1440, 900)]:
                browser.viewport(width, height)
            browser.accessible("heading", "Image report")
            browser.accessible("button", "Export JSON")
            browser.accessible("link", "Provenance")
            browser.eval("document.querySelector('a[href=\"#provenance\"]').focus()")
            browser.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter",
                                                    "code": "Enter", "windowsVirtualKeyCode": 13})
            browser.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter",
                                                    "code": "Enter", "windowsVirtualKeyCode": 13})
            browser.wait_for("location.hash === '#provenance'")
            print("Browser smoke passed at 320, 768 and 1440 CSS pixels with accessible controls")
        finally:
            browser.close()


if __name__ == "__main__":
    main()
