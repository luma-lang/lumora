"""Install this checkout, build a consumer and test HTTP/1.1 on loopback."""
import argparse
from contextlib import closing
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
HOST = "127.0.0.1"


def exercise(client):
    def check(method, path, status, expected, data=None):
        headers = {"Content-Type": "application/json"} if data else {}
        client.request(method, path, data, headers)
        response = client.getresponse()
        body = response.read()
        if response.status != status:
            raise AssertionError(f"{method} {path}: got {response.status}, expected {status}: {body!r}")
        mime = response.headers.get_content_type()
        value = json.loads(body) if mime == "application/json" else body
        if value != expected:
            raise AssertionError(f"{method} {path}: got {mime} {value!r}, expected {expected!r}")

    connection = client.sock
    check("GET", "/health", 200, b"ready")
    check("GET", "/users/42?page=3", 200, {"id": 42, "page": 3})
    check("GET", "/users/5", 200, {"id": 5, "page": 1})
    check("POST", "/users", 201, {"name": "Ada"}, b'{"name":"Ada"}')
    check("POST", "/users", 400, {"message": "Invalid JSON payload"}, b'{')
    check("GET", "/missing", 404, {"message": "Cannot GET /missing"})
    if client.sock is not connection:
        raise AssertionError("The server closed the HTTP/1.1 connection between requests")


def smoke(project, arm64):
    def luma(*args):
        subprocess.run(["luma", *args], cwd=project, check=True, timeout=30)

    luma("install", "--path", ROOT)
    shutil.copy(ROOT / "tests/server.lm", project / "src/main.lm")
    target = ["--target", "linux-arm64"] if arm64 else []
    runner = ["qemu-aarch64"] if arm64 else []
    luma("build", "--release", *target, "-o", "server")
    with socket.socket() as probe:
        probe.bind((HOST, 0))
        port = probe.getsockname()[1]
    env = dict(os.environ, PORT=str(port))
    with subprocess.Popen([*runner, "./server"], cwd=project, env=env) as server:
        try:
            with closing(HTTPConnection(HOST, port, timeout=5)) as client:
                deadline = time.monotonic() + 5
                while True:
                    if server.poll() is not None:
                        raise RuntimeError(f"Server exited before startup with code {server.returncode}")
                    try:
                        client.connect()
                        break
                    except ConnectionRefusedError:
                        if time.monotonic() >= deadline:
                            raise
                        time.sleep(0.02)
                try:
                    exercise(client)
                except ConnectionError as error:
                    # A crashed child can close the socket just before its exit is recorded.
                    try:
                        server.wait(timeout=1)
                    except subprocess.TimeoutExpired:
                        pass
                    if server.returncode:
                        raise subprocess.CalledProcessError(server.returncode, server.args) from error
                    raise
        finally:
            if server.poll() is None:
                server.kill()
    print("Six requests passed on a single HTTP/1.1 connection")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm64", action="store_true", help="Run a Linux ARM64 build with qemu-aarch64")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["luma", "new", "demo"], cwd=tmp, check=True, timeout=30)
        smoke(Path(tmp) / "demo", args.arm64)
