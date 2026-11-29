#!/usr/bin/env python3
"""Rebuild pifleet/demo/index.html from the page a running PiFleet serves.

The demo is not a mock. It is the app's own dashboard - same markup, same
stylesheet, same script - with `fetch` answered from fixtures captured here.
So when pifleet.py changes, the demo has to be rebuilt or it quietly stops
looking like the thing it is meant to show.

    python3 tools/build-demo.py                  # find pifleet.py and rebuild
    python3 tools/build-demo.py --check          # exit 1 if the page is stale
    python3 tools/build-demo.py --app ../pifleet/pifleet.py
    python3 tools/build-demo.py --url http://127.0.0.1:8080   # one already up

It starts `pifleet.py --demo` on a free loopback port (demo mode writes nothing
to disk), signs in with the demo password, fetches the dashboard and the two
fixtures, and writes the single output file. Standard library only.

If the app's dashboard no longer has the shape this expects - the stats
section, the grid, the sign-out wiring - the run fails loudly instead of
writing a half-matching page.
"""

import argparse
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from http.cookiejar import CookieJar
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "pifleet" / "demo" / "index.html"
DEMO_PASSWORD = "pifleet"

# What the dashboard must still contain for this script to mean anything.
MARKERS = [
    ('id="stats"', "the stats strip"),
    ('id="filter"', "the filter field"),
    ('id="grid"', "the host grid"),
    ('id="addBtn"', "the add-host button"),
    ('id="modal"', "the add-host dialog"),
    ('id="term"', "the command sheet"),
    ('id="logoutBtn"', "the sign-out button"),
    ("Fleet console", "the header kicker"),
]

FAVICON = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E"
    "%3Crect width='16' height='16' fill='%23f3f2ec'/%3E"
    "%3Crect x='2' y='3' width='12' height='2.8' fill='%2316150f'/%3E"
    "%3Crect x='2' y='7' width='12' height='2.8' fill='%2316150f'/%3E"
    "%3Crect x='2' y='11' width='12' height='2.8' fill='%23b03a15'/%3E%3C/svg%3E"
)

HEAD = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PiFleet — the console, on sample hosts</title>
<meta name="description" content="The PiFleet console running on sample hosts. Nothing is connected and no commands run.">
<meta name="theme-color" content="#f3f2ec">
<link rel="icon" href="__FAVICON__">
"""

DEMO_CSS = """<style>
  /* demo only: one quiet line under the grid, nothing the app has */
  .demo-line { margin: 22px 0 0; font: 11px/1.6 var(--mono); letter-spacing: .06em; color: var(--muted); }
  .demo-line a { color: var(--ink); text-decoration: underline; text-underline-offset: 3px; }
</style>
"""

# The header's right slot: this is the demo, so it says so and points at the docs.
DEMO_RIGHT = (
    '<div class="right">\n'
    '      <span class="chip demo" id="demoChip" style="display:block">sample data</span>\n'
    '      <button class="lk" id="logoutBtn">Docs</button>\n'
    '    </div>'
)

DEMO_LINE = (
    '<div class="wrap"><p class="demo-line">Sample data &mdash; nothing is connected, and '
    'commands return example output instead of running. The real thing is '
    '<a href="/pifleet/">one Python file</a>.</p></div>'
)

SHIM = """<script>
/* The demo: the dashboard's own script talks to these handlers instead of to a
   PiFleet server. Figures drift a little on every poll so the page keeps
   moving, and commands come back with the output the app would print — nothing
   is executed. */
(function () {
  var SEED = __SEED__;
  var CONFIG = __CONFIG__;
  var OUTPUTS = __OUTPUTS__;
  var hosts = JSON.parse(JSON.stringify(SEED.hosts));

  function now() { return Date.now() / 1000; }
  function rnd(n) { return (Math.random() - 0.5) * n; }

  function drift() {
    hosts.forEach(function (h) {
      var s = h.status;
      if (!s || !s.online || !s.metrics) return;
      var m = s.metrics;
      m.cpu = Math.round(Math.min(97, Math.max(0.4, m.cpu + rnd(3.2))) * 10) / 10;
      m.temp = Math.round(Math.min(81, Math.max(37, m.temp + rnd(1.1))) * 10) / 10;
      m.latency_ms = Math.max(1, Math.round(m.latency_ms + rnd(4)));
      m.uptime += 5;
      m.load = m.load.map(function (v) { return Math.round(Math.max(0, v + rnd(0.06)) * 100) / 100; });
      s.checked = now();
    });
  }

  function output(command, host) {
    var text = OUTPUTS[command.trim()];
    if (text != null) return { code: 0, stdout: text, stderr: "" };
    return { code: 127, stdout: "",
             stderr: "sh: 1: " + command.trim().split(/\\s+/)[0] + ": not found" };
  }

  function reply(object) {
    return Promise.resolve({
      ok: true, status: 200,
      json: function () { return Promise.resolve(object); },
      text: function () { return Promise.resolve(JSON.stringify(object)); }
    });
  }

  window.fetch = function (url, options) {
    options = options || {};
    var path = String(url).replace(location.origin, "").split("?")[0];
    var method = (options.method || "GET").toUpperCase();
    var body = options.body ? JSON.parse(options.body) : {};
    var match = path.match(/^\\/api\\/hosts\\/([^/]+)/);
    var host = match ? hosts.filter(function (h) { return h.id === match[1]; })[0] : null;

    if (path.indexOf("/api/status") === 0) {
      drift();
      return reply({ updated: now(), version: SEED.version, demo: true, hosts: hosts });
    }
    if (path.indexOf("/api/config") === 0) return reply(CONFIG);

    if (path === "/api/hosts" && method === "GET") {
      return reply({ hosts: hosts.map(function (h) {
        var copy = JSON.parse(JSON.stringify(h));
        delete copy.status;
        return copy;
      }) });
    }
    if (path === "/api/hosts" && method === "POST") {
      var name = String(body.name || "new host").trim();
      hosts.push({
        id: "demo-" + name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, ""),
        name: name, address: body.address || "192.168.1.99", user: body.user || "pi",
        port: Number(body.port) || 22, tags: Array.isArray(body.tags) ? body.tags : [],
        local: !!body.local, mode: body.mode || "ssh", has_key: !!body.key,
        status: { online: false, checked: now(), metrics: null,
                  error: "This is the demo - no SSH connection is attempted" }
      });
      return reply({ ok: true });
    }
    if (match && method === "DELETE") {
      hosts = hosts.filter(function (h) { return h.id !== match[1]; });
      return reply({ ok: true });
    }
    if (path.slice(-5) === "/exec") {
      var r = output(String(body.command || ""), host);
      return reply({ ok: true, code: r.code, stdout: r.stdout, stderr: r.stderr,
                     duration_ms: 8 + Math.round(Math.random() * 14),
                     via: host && host.mode === "agent" ? "agent" : "ssh" });
    }
    return reply({ ok: true });
  };
})();
</script>"""

# Canned command output. Keys are the commands the console's presets send, so
# the sheet answers the buttons it shows; anything else gets a shell's 127.
OUTPUTS = {
    "uptime": " 21:04:12 up 12 days,  4:56,  1 user,  load average: 0.05, 0.05, 0.21",
    "df -h /": "Filesystem      Size  Used Avail Use% Mounted on\n/dev/mmcblk0p2   64G   30G   32G  49% /",
    "free -h": (
        "               total        used        free      shared  buff/cache   available\n"
        "Mem:           8.0Gi       2.8Gi       1.1Gi        32Mi       4.2Gi       4.9Gi\n"
        "Swap:           99Mi          0B        99Mi"
    ),
    "top -b -n1 | head -12": (
        "top - 21:04:12 up 12 days,  4:56,  1 user,  load average: 0.05, 0.05, 0.21\n"
        "Tasks: 148 total,   1 running, 147 sleeping,   0 stopped,   0 zombie\n"
        "%Cpu(s):  3.8 us,  0.6 sy,  0.0 ni, 95.4 id,  0.2 wa,  0.0 hi,  0.0 si,  0.0 st\n"
        "MiB Mem :   8192.0 total,   1124.6 free,   2871.9 used,   4195.5 buff/cache\n"
        "MiB Swap:     99.0 total,     99.0 free,      0.0 used.   5008.4 avail Mem\n"
        "\n"
        "  PID USER      PR  NI    VIRT    RES  %CPU  %MEM     TIME+ COMMAND\n"
        "  912 root      20   0  812.4m  52.1m   3.0   0.6  12:41.82 dockerd\n"
        " 1244 pi        20   0  102.7m  28.4m   1.7   0.3   4:02.19 node"
    ),
    "systemctl --failed --no-pager": "0 loaded units listed.",
    "[ -f /var/run/reboot-required ] && cat /var/run/reboot-required || echo 'no reboot needed'": "no reboot needed",
}


class Stale(Exception):
    """The page on disk does not match the app."""


def die(message):
    print("error: " + message, file=sys.stderr)
    raise SystemExit(2)


# ---------------------------------------------------------------- the app side

def find_app(explicit):
    if explicit:
        path = Path(explicit).expanduser().resolve()
        if not path.is_file():
            die("no pifleet.py at %s" % path)
        return path
    env = os.environ.get("PIFLEET_APP")
    candidates = [Path(env)] if env else []
    candidates += [ROOT.parent / "pifleet" / "pifleet.py",
                   ROOT.parent.parent / "pifleet" / "pifleet.py",
                   ROOT / "pifleet.py"]
    for path in candidates:
        if path.is_file():
            return path.resolve()
    die("can't find pifleet.py - pass --app, or point PIFLEET_APP at it")


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def start_app(app, port):
    proc = subprocess.Popen(
        [sys.executable, str(app), "--demo", "--port", str(port), "--bind", "127.0.0.1"],
        cwd=str(app.parent), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    return proc


def stop_app(proc):
    if not proc or proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)


def wait_ready(base, proc, timeout=25.0):
    deadline = time.time() + timeout
    opener = urllib.request.build_opener()
    while time.time() < deadline:
        if proc.poll() is not None:
            output = (proc.stdout.read() or "").strip()
            die("pifleet.py exited before it was ready\n" + output)
        try:
            with opener.open(base + "/healthz", timeout=1) as resp:
                if resp.status == 200:
                    return
        except (urllib.error.URLError, ConnectionError, OSError):
            time.sleep(0.25)
    die("pifleet.py did not answer on %s within %ds" % (base, timeout))


class Session:
    def __init__(self, base):
        self.base = base.rstrip("/")
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(CookieJar()))

    def request(self, path, data=None, headers=None):
        body = None
        if data is not None:
            body = json.dumps(data).encode("utf-8")
        request = urllib.request.Request(self.base + path, data=body, headers=headers or {})
        if body is not None:
            request.add_header("Content-Type", "application/json")
        try:
            with self.opener.open(request, timeout=20) as resp:
                return resp.status, resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode("utf-8", "replace")

    def login(self, password):
        # The app refuses cross-origin posts, so send the origin it will see.
        status, body = self.request("/api/login", {"password": password}, {
            "Origin": self.base,
        })
        if status != 200:
            die("demo sign-in failed (%s): %s" % (status, body.strip()))
        return body

    def text(self, path):
        status, body = self.request(path)
        if status != 200:
            die("GET %s returned %s: %s" % (path, status, body[:200]))
        return body

    def json(self, path):
        status, body = self.request(path)
        if status != 200:
            die("GET %s returned %s: %s" % (path, status, body[:200]))
        try:
            return json.loads(body)
        except ValueError:
            die("GET %s did not return JSON" % path)


# ------------------------------------------------------------- the page side

def slice_between(text, start_marker, end_marker):
    try:
        start = text.index(start_marker)
    except ValueError:
        die("the dashboard has no %r - pifleet.py changed shape" % start_marker)
    end = text.find(end_marker, start)
    if end < 0:
        die("the dashboard's %r is never closed" % start_marker)
    return text[start:end + len(end_marker)]


def element_span(html, open_tag):
    """The full markup of the first element starting with open_tag, div-nested."""
    start = html.find(open_tag)
    if start < 0:
        die("the dashboard has no %r - pifleet.py changed shape" % open_tag)
    name = re.match(r"<(\w+)", open_tag).group(1)
    depth = 0
    for found in re.finditer(r"<(/?)%s\b[^>]*>" % name, html[start:]):
        depth += -1 if found.group(1) else 1
        if depth == 0:
            return html[start:start + found.end()], start
    die("the dashboard's %r is never closed" % open_tag)


def strip_logout(script):
    """Point the header's sign-out button at the docs instead of at /login."""
    needle = '$("logoutBtn").addEventListener('
    start = script.find(needle)
    if start < 0:
        die("the dashboard no longer wires #logoutBtn - pifleet.py changed shape")
    depth = 0
    index = start + len(needle) - 1
    while index < len(script):
        char = script[index]
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                break
        index += 1
    else:
        die("#logoutBtn's handler is never closed")
    end = script.find(";", index)
    handler = script[start:end + 1]
    if "location.replace" not in handler:
        die("#logoutBtn's handler changed shape:\n" + handler)
    replacement = '$("logoutBtn").addEventListener("click", () => { location.href = "/pifleet/"; });'
    return script[:start] + replacement + script[end + 1:]


def build(page_html, status, config):
    for marker, what in MARKERS:
        if marker not in page_html:
            die("the dashboard is missing %s (%s) - pifleet.py changed shape" % (marker, marker))
    if page_html.count("<script>") != 1:
        die("expected the dashboard to have exactly one <script> block, found %d"
            % page_html.count("<script>"))
    if "{{DEMO}}" in page_html:
        die("the page still has an unfilled {{DEMO}} placeholder")

    style = slice_between(page_html, "<style>", "</style>")
    body = page_html[page_html.index("<body>") + len("<body>"): page_html.index("<script>")].rstrip()
    script = slice_between(page_html, "<script>", "</script>")

    right, offset = element_span(body, '<div class="right">')
    if 'id="logoutBtn"' not in right:
        die("the header's right slot no longer holds #logoutBtn:\n" + right)
    body = body[:offset] + DEMO_RIGHT + body[offset + len(right):]
    script = strip_logout(script)
    if 'location.href = "/pifleet/"' not in script:
        die("the sign-out patch did not land - inspect strip_logout()")

    hosts = status.get("hosts") or []
    if not hosts:
        die("the demo server reported no hosts - is --demo really on?")
    if not config.get("presets"):
        die("the demo server reported no command presets")

    seed = json.dumps({"version": status.get("version"), "hosts": hosts})
    shim = (SHIM
            .replace("__SEED__", seed)
            .replace("__CONFIG__", json.dumps(config))
            .replace("__OUTPUTS__", json.dumps(OUTPUTS)))

    page = "\n".join([
        HEAD.replace("__FAVICON__", FAVICON).rstrip("\n"),
        style,
        DEMO_CSS.rstrip("\n"),
        "</head>",
        "<body>",
        body,
        "",
        DEMO_LINE,
        "",
        shim,
        "",
        script,
        "</body>",
        "</html>",
        "",
    ])

    for expected in ('id="demoChip"', "sample data", "window.fetch = function", "</html>"):
        if expected not in page:
            die("the built page is missing %r" % expected)
    if page.count("<script>") != 2:
        die("the built page should hold two script blocks, found %d" % page.count("<script>"))
    return page


def canonical(page):
    """Ignore what changes every run: the sample numbers and line endings."""
    def blank(value):
        if isinstance(value, dict):
            return {key: blank(item) for key, item in value.items()}
        if isinstance(value, list):
            return [blank(item) for item in value]
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return 0
        return value

    text = page.replace("\r\n", "\n")
    line = re.compile(r"^  var SEED = (.*);$", re.M)
    match = line.search(text)
    if not match:
        raise Stale("no SEED line")
    seed = blank(json.loads(match.group(1)))
    return line.sub(lambda _: "  var SEED = " + json.dumps(seed) + ";", text, count=1)


def report(expected, actual):
    """Point at the first place the page and the app disagree."""
    expected_lines, actual_lines = expected.split("\n"), actual.split("\n")
    for number, (want, got) in enumerate(zip(expected_lines, actual_lines), 1):
        if want != got:
            column = next((i for i, (a, b) in enumerate(zip(want, got)) if a != b),
                          min(len(want), len(got)))
            print("first difference at line %d, column %d" % (number, column + 1), file=sys.stderr)
            print("  in the app:  ..." + want[max(0, column - 40):column + 60], file=sys.stderr)
            print("  on the disk: ..." + got[max(0, column - 40):column + 60], file=sys.stderr)
            break
    else:
        print("%d lines on disk, %d from the app"
              % (len(actual_lines), len(expected_lines)), file=sys.stderr)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Rebuild pifleet/demo/ from a running pifleet.py.")
    parser.add_argument("--app", help="path to pifleet.py (default: a sibling checkout)")
    parser.add_argument("--url", help="use a PiFleet that is already running instead of starting one")
    parser.add_argument("--password", default=DEMO_PASSWORD, help="demo password (default: pifleet)")
    parser.add_argument("--check", action="store_true",
                        help="don't write; exit 1 if the page is out of date")
    args = parser.parse_args(argv)

    proc = None
    try:
        if args.url:
            base = args.url.rstrip("/")
            opener = urllib.request.build_opener()
            try:
                opener.open(base + "/healthz", timeout=5).read()
            except (urllib.error.URLError, OSError) as exc:
                die("no PiFleet answering at %s (%s)" % (base, exc))
            app_note = base
        else:
            app = find_app(args.app)
            port = free_port()
            base = "http://127.0.0.1:%d" % port
            proc = start_app(app, port)
            wait_ready(base, proc)
            app_note = "%s (demo mode)" % app

        session = Session(base)
        session.login(args.password)
        page_html = session.text("/")
        status = session.json("/api/status")
        config = session.json("/api/config")
    finally:
        stop_app(proc)

    page = build(page_html, status, config)
    rel = str(OUT.relative_to(ROOT)).replace("\\", "/")
    hosts = len(status.get("hosts") or [])
    summary = "PiFleet %s on %s: %d hosts, %d presets, %d bytes" % (
        status.get("version") or "?", app_note, hosts,
        len(config.get("presets") or []), len(page.encode("utf-8")))

    if args.check:
        if not OUT.is_file():
            print("missing: %s" % OUT.relative_to(ROOT), file=sys.stderr)
            return 1
        on_disk = OUT.read_text(encoding="utf-8")
        try:
            if canonical(on_disk) == canonical(page):
                print("up to date - " + summary)
                return 0
        except Stale as exc:
            print("checking: %s; rebuilding" % exc, file=sys.stderr)
        print("out of date: pifleet/demo/index.html does not match the app", file=sys.stderr)
        report(canonical(page), canonical(on_disk))
        print("run tools/build-demo.py to rebuild it", file=sys.stderr)
        return 1

    previous = OUT.read_text(encoding="utf-8") if OUT.is_file() else None
    if previous is not None:
        try:
            if canonical(previous) == canonical(page):
                # The app still produces this page. Rewriting it would only
                # swap the committed sample numbers for a fresh set, which is
                # churn in a file people read diffs of - so leave it alone.
                print("unchanged " + rel + " - same structure, kept the committed sample numbers")
                return 0
        except Stale:
            pass
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(page)
    print("wrote " + rel + " - " + summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
