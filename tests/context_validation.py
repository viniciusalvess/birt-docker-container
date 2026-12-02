"""Reject unsafe Tomcat application context paths in every built image profile."""
import subprocess
import sys

version = sys.argv[1] if len(sys.argv) > 1 else "4.25.0"
images = [
    f"viniciusalvess/birt-docker:{version}",
    f"viniciusalvess/birt-docker:{version}-dev",
    f"viniciusalvess/birt-docker:{version}-standard",
    f"viniciusalvess/birt-docker:{version}-standard-dev",
]
invalid = ["../escape", "reports/child", "bad?context", "a\\b"]
for image in images:
    for context in invalid:
        result = subprocess.run(
            ["docker", "run", "--rm", "-e", f"BIRT_CONTEXT_PATH={context}", image],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=45,
        )
        if result.returncode == 0 or "Invalid BIRT_CONTEXT_PATH" not in result.stdout:
            raise AssertionError((image, context, result.returncode, result.stdout[-500:]))
    print(f"PASS {image} rejects traversal, nested and unsafe context paths")
