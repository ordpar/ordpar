"""A local HTTPS server that answers as the site's own hosts, for a browser test that needs the
browser to believe it is on `https://ordpar.no` (site decisions 156: the scripts and the service
worker take the files Worker only on that origin).

Headless Edge is started (`harness.Site(serve=False, edge_args=Hosts.edge_args())`) with
`--host-resolver-rules`, which sends `ordpar.no`, the files Worker's and the audio Worker's host
names to this server's port on 127.0.0.1 and every other name nowhere, and
`--ignore-certificate-errors-spki-list`, which makes Edge accept this server's throwaway
self-signed certificate as valid (so the origin is secure and a service worker registers). Nothing
leaves the machine; the real site is never asked.

Each host's answers come from a function (`Hosts.route(host, fn)`); `static` serves a folder the
way GitHub Pages or the files Worker serves it. Every request is recorded (`Hosts.log`), with the
headers that tell who made it: this is what the server SAW, which includes the requests a service
worker makes itself and a page's CDP `Fetch` interception never sees (found when a test run failed,
2026-12-06).

`make_cert` needs `openssl` (Git for Windows ships one); `skip_reason()` says why it cannot run.
"""
from __future__ import annotations

import base64
import hashlib
import http.server
import mimetypes
import os
import shutil
import socket
import socketserver
import ssl
import subprocess
import threading
import time

SITE_HOST = "ordpar.no"
FILES_HOST = "ordpar-files.ordpar.workers.dev"
AUDIO_HOST = "ordpar-audio.ordpar.workers.dev"
HOSTS = (SITE_HOST, FILES_HOST, AUDIO_HOST)

_OPENSSL_PATHS = (r"C:\Program Files\Git\usr\bin\openssl.exe", r"C:\Program Files\Git\mingw64\bin\openssl.exe")

TYPES = {".html": "text/html; charset=utf-8", ".js": "application/javascript; charset=utf-8",
         ".css": "text/css; charset=utf-8", ".json": "application/json; charset=utf-8",
         ".bin": "application/octet-stream", ".webmanifest": "application/manifest+json",
         ".svg": "image/svg+xml", ".png": "image/png", ".mp3": "audio/mpeg", ".txt": "text/plain"}


def openssl():
    return shutil.which("openssl") or next((p for p in _OPENSSL_PATHS if os.path.exists(p)), None)


def skip_reason():
    return None if openssl() else "no openssl (needed for the throwaway certificate)"


def make_cert(folder):
    """A self-signed certificate for the three host names in `folder`: (cert, key, spki), spki the
    base64 SHA-256 of its public key, as `--ignore-certificate-errors-spki-list` takes it."""
    exe = openssl()
    cert, key = os.path.join(folder, "cert.pem"), os.path.join(folder, "key.pem")
    env = dict(os.environ, MSYS_NO_PATHCONV="1", MSYS2_ARG_CONV_EXCL="*")
    subprocess.run([exe, "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", key, "-out", cert,
                    "-days", "2", "-subj", "/CN=" + SITE_HOST,
                    "-addext", "subjectAltName=" + ",".join("DNS:" + h for h in HOSTS)],
                   check=True, capture_output=True, env=env, timeout=60)
    pub = subprocess.run([exe, "x509", "-in", cert, "-pubkey", "-noout"], check=True,
                         capture_output=True, env=env, timeout=60).stdout
    der = subprocess.run([exe, "pkey", "-pubin", "-outform", "der"], input=pub, check=True,
                         capture_output=True, env=env, timeout=60).stdout
    return cert, key, base64.b64encode(hashlib.sha256(der).digest()).decode("ascii")


def static(root, hide=None, headers=None, not_found=None):
    """A route serving the folder `root()` (a function, so a test can switch builds): a folder's
    `index.html`, `hide(rel)` true -> 404 as if absent, `headers(rel)` -> extra headers, a missing
    path -> 404 with `not_found` (a file name in the folder, as GitHub Pages' `404.html`) or no body."""
    def fn(req):
        rel = req.path.split("?", 1)[0].split("#", 1)[0].lstrip("/")
        base = root()
        path = os.path.join(base, *[p for p in rel.split("/") if p])
        if os.path.isdir(path):
            if rel and not rel.endswith("/"):
                return 301, {"Location": "/" + rel + "/"}, b""
            path = os.path.join(path, "index.html")
            rel = (rel + "index.html") if rel else "index.html"
        if (hide and hide(rel)) or not os.path.isfile(path):
            if not_found and os.path.isfile(os.path.join(base, not_found)):
                with open(os.path.join(base, not_found), "rb") as f:
                    return 404, {"Content-Type": TYPES[".html"]}, f.read()
            return 404, {}, b""
        with open(path, "rb") as f:
            body = f.read()
        h = {"Content-Type": TYPES.get(os.path.splitext(path)[1].lower())
             or mimetypes.guess_type(path)[0] or "application/octet-stream"}
        h.update(headers(rel) if headers else {})
        return 200, h, body
    return fn


class _Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _answer(self, head_only):
        hosts = self.server.hosts
        host = (self.headers.get("Host") or "").split(":")[0].lower()
        fn = hosts.routes.get(host)
        try:
            status, headers, body = fn(self) if fn else (404, {}, b"")
        except Exception as e:                            # a route's own bug: a 500, recorded
            status, headers, body = 500, {}, repr(e).encode("utf-8")
        hosts.record(self, host, status)
        self.send_response(status)
        for k, v in headers.items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if not head_only:
            self.wfile.write(body)

    def do_GET(self):
        self._answer(False)

    def do_HEAD(self):
        self._answer(True)


class _Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    request_queue_size = 128

    def finish_request(self, request, client_address):
        try:
            tls = self.ctx.wrap_socket(request, server_side=True)
        except (ssl.SSLError, OSError):
            return
        try:
            super().finish_request(tls, client_address)
        finally:
            try:
                tls.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            tls.close()


class Hosts:
    """The server. `route(host, fn)` sets what a host answers (fn(request) -> (status, headers,
    bytes)); `log` holds every request as {t, host, path, status, mode, dest, site, origin, sw}."""

    def __init__(self, folder):
        self.cert, self.key, self.spki = make_cert(folder)
        self.routes = {}
        self.log = []
        self._lock = threading.Lock()
        self.server = _Server(("127.0.0.1", 0), _Handler)
        self.server.hosts = self
        self.server.ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.server.ctx.load_cert_chain(self.cert, self.key)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def route(self, host, fn):
        self.routes[host] = fn

    def record(self, req, host, status):
        h = req.headers
        with self._lock:
            self.log.append({"t": time.time(), "host": host, "path": req.path, "method": req.command,
                             "status": status, "mode": h.get("Sec-Fetch-Mode"),
                             "dest": h.get("Sec-Fetch-Dest"), "site": h.get("Sec-Fetch-Site"),
                             "origin": h.get("Origin"), "sw": h.get("Service-Worker")})

    def seen(self, host=None, since=0.0, pred=None):
        with self._lock:
            return [e for e in self.log if e["t"] >= since and (host is None or e["host"] == host)
                    and (pred is None or pred(e))]

    def edge_args(self):
        rules = ", ".join("MAP %s 127.0.0.1:%d" % (h, self.port) for h in HOSTS)
        return ["--host-resolver-rules=%s, MAP * ~NOTFOUND, EXCLUDE localhost" % rules,
                "--ignore-certificate-errors-spki-list=" + self.spki]

    def close(self):
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()
            self.server = None


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p
