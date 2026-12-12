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

COMMAND_TIMEOUT = 15
MAX_MESSAGE_BYTES = 8 * 1024 * 1024


class Browser:
    def __init__(self, profile):
        self.executable = os.environ.get("CHROME", "google-chrome")
        self.product = None
        self.buffer = bytearray()
        self.counter = 0
        self.session = None
        browser_read, self.write = os.pipe()
        self.read, browser_write = os.pipe()
        try:
            os.set_blocking(self.write, False)
            os.set_blocking(self.read, False)
            # Keep only Chrome's two CDP descriptors. Preserve stderr in the job log.
            self.proc = subprocess.Popen(
                ["bash", "-c", '''
                    input=$1 output=$2
                    exec 3<&"$input" 4>&"$output" || exit
                    if (( input > 4 )); then exec {input}<&-; fi
                    if (( output > 4 )); then exec {output}>&-; fi
                    shift 2
                    exec "$@"
                ''', "browser", str(browser_read), str(browser_write),
                 self.executable, "--headless", "--remote-debugging-pipe", "--no-first-run",
                 "--disable-background-networking", f"--user-data-dir={profile}", "about:blank"],
                pass_fds=(browser_read, browser_write), stdout=subprocess.DEVNULL,
            )
        except BaseException:
            os.close(self.write)
            os.close(self.read)
            raise
        finally:
            os.close(browser_read)
            os.close(browser_write)

    def attach(self):
        deadline = time.monotonic() + COMMAND_TIMEOUT
        self.product = self.call("Browser.getVersion", deadline=deadline)["product"]
        print(f"DevTools ready: {self.product}", flush=True)
        while time.monotonic() < deadline:
            targets = self.call("Target.getTargets", deadline=deadline)["targetInfos"]
            for target in targets:
                if target["type"] == "page" and target["url"] == "about:blank":
                    self.session = self.call("Target.attachToTarget", {
                        "targetId": target["targetId"], "flatten": True,
                    }, deadline=deadline)["sessionId"]
                    return
            time.sleep(min(.05, max(0, deadline - time.monotonic())))
        raise TimeoutError(self.diagnostic("waiting for the startup page"))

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

    def diagnostic(self, action):
        return (f"{action}: {self.product or self.executable}, "
                f"pid={self.proc.pid}, exit={self.proc.poll()}, "
                f"buffered={len(self.buffer)} bytes; see Chromium stderr above")

    def remaining(self, deadline, action):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError(self.diagnostic(f"Timed out {action}"))
        if self.proc.poll() is not None:
            raise RuntimeError(self.diagnostic(f"Chrome exited {action}"))
        return remaining

    def call(self, method, params=None, *, deadline=None):
        if deadline is None:
            deadline = time.monotonic() + COMMAND_TIMEOUT
        self.counter += 1
        message = {"id": self.counter, "method": method, "params": params or {}}
        if self.session:
            message["sessionId"] = self.session
        pending = memoryview(json.dumps(message).encode() + b"\0")
        while pending:
            delay = self.remaining(deadline, f"writing {method}")
            if select.select([], [self.write], [], min(delay, .25))[1]:
                try:
                    pending = pending[os.write(self.write, pending):]
                except BlockingIOError:
                    continue
                except BrokenPipeError as error:
                    raise RuntimeError(self.diagnostic(f"Pipe closed writing {method}")) from error
        while True:
            delay = self.remaining(deadline, f"waiting for {method}")
            end = self.buffer.find(b"\0")
            if end < 0:
                if not select.select([self.read], [], [], min(delay, .25))[0]:
                    continue
                try:
                    chunk = os.read(self.read, 65536)
                except BlockingIOError:
                    continue
                if not chunk:
                    raise RuntimeError(self.diagnostic(f"EOF waiting for {method}"))
                self.buffer.extend(chunk)
                if len(self.buffer) > MAX_MESSAGE_BYTES:
                    raise RuntimeError(self.diagnostic(f"Oversized CDP message waiting for {method}"))
                continue
            raw = self.buffer[:end]
            del self.buffer[:end + 1]
            response = json.loads(raw)
            if response.get("id") == self.counter:
                if "error" in response:
                    raise RuntimeError(f"{method}: {response['error']}")
                return response["result"]

    def eval(self, expression, *, deadline=None):
        result = self.call("Runtime.evaluate", {"expression": expression, "returnByValue": True},
                           deadline=deadline)
        if "exceptionDetails" in result:
            raise RuntimeError("browser expression failed")
        return result["result"].get("value")

    def wait_for(self, expression):
        deadline = time.monotonic() + 12
        while time.monotonic() < deadline:
            if self.eval(expression, deadline=deadline):
                return
            time.sleep(.15)
        raise AssertionError(self.diagnostic(f"Page condition timed out: {expression}"))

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
            browser.attach()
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
