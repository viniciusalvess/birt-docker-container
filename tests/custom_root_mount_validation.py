"""Run content-validated reports from a custom ROOT image using the legacy bind mount."""
import hashlib
import os
import pathlib
import subprocess
import sys
import time
import urllib.request
import uuid

root = pathlib.Path(__file__).resolve().parents[1]
fixture = root / "testdata" / "reports"
image = os.environ.get("BIRT_CUSTOM_IMAGE", "viniciusalvess/birt-docker:4.25.0-dev")
name = "birt-custom-root-legacy-" + uuid.uuid4().hex[:10]
mount = "/usr/local/tomcat/webapps/ROOT/report"
env = os.environ.copy()


def docker(*args, capture=False):
    return subprocess.run(
        ["docker", *map(str, args)], check=True,
        stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
        text=True,
    )


def wait_healthy(url):
    deadline = time.time() + 120
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url + "/healthz.jsp", timeout=3) as response:
                if response.status == 200 and response.read().strip() == b"ok":
                    return
        except Exception:
            time.sleep(2)
    raise RuntimeError("custom ROOT container did not become healthy")


def host_url():
    binding = docker("port", name, "8080/tcp", capture=True).stdout.strip().splitlines()[0]
    return "http://127.0.0.1:" + binding.rsplit(":", 1)[1]


def mounted_hash():
    return docker("exec", name, "sha256sum", f"{mount}/example_simple.rptdesign", capture=True).stdout.split()[0]


def validate_reports():
    env["BIRT_TEST_URL"] = url
    env["BIRT_CONTEXT_PATH"] = "ROOT"
    result = subprocess.run([sys.executable, str(root / "tests" / "report_validation.py")], cwd=root, env=env)
    if result.returncode:
        raise RuntimeError("custom ROOT legacy-mount content/export validation failed")


try:
    run = docker(
        "run", "-d", "--name", name, "-p", "127.0.0.1::8080",
        "-e", "BIRT_CONTEXT_PATH=ROOT", "-v", f"{fixture}:{mount}", image,
        capture=True,
    )
    url = host_url()
    wait_healthy(url)
    original_hash = mounted_hash()
    validate_reports()
    docker("restart", name, capture=True)
    url = host_url()
    wait_healthy(url)
    if mounted_hash() != original_hash:
        raise RuntimeError("legacy report mount contents changed during restart")
    validate_reports()
    print("PASS custom image legacy ROOT report mount, simple/chart HTML/PDF/XLS/XLSX, restart and mount hash")
finally:
    subprocess.run(["docker", "rm", "-f", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
