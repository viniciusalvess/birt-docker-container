"""Exercise both publishing front ends with mocked Docker commands only."""
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
PS_SCRIPT = ROOT / "scripts" / "publish-image.ps1"
SH_SCRIPT = ROOT / "scripts" / "publish-image.sh"
VERSION = "4.25.0"

MOCK_DOCKER = r'''import json, os, pathlib, sys
args = sys.argv[1:]
log = pathlib.Path(os.environ["MOCK_DOCKER_LOG"])
with log.open("a", encoding="utf-8") as f:
    f.write(json.dumps(args) + "\n")
mode = os.environ.get("MOCK_MANIFEST", "missing")
missing_tag = os.environ.get("MOCK_MISSING_LOCAL_TAG", "")
push_fail_tag = os.environ.get("MOCK_PUSH_FAIL_TAG", "")
def tag_of(image): return image.rsplit(":", 1)[-1]
if args[:2] == ["image", "inspect"]:
    image = args[-1]
    tag = tag_of(image)
    if tag == missing_tag:
        print("No such image: " + image, file=sys.stderr); sys.exit(1)
    if tag.endswith("-standard-dev"):
        variant, profile = "standard", "development"
    elif tag.endswith("-standard"):
        variant, profile = "standard", "production"
    elif tag.endswith("-dev"):
        variant, profile = "custom", "development"
    else:
        variant, profile = "custom", "production"
    if "{{json" in args[3]:
        print(json.dumps({
            "org.opencontainers.image.version": "4.25.0",
            "io.viniciusalvess.birt.variant": variant,
            "io.viniciusalvess.birt.profile": profile,
        })); sys.exit(0)
    print("|".join(["4.25.0", variant, profile])); sys.exit(0)
if args[:2] == ["manifest", "inspect"]:
    image = args[-1]
    if mode == "exists":
        print('{"schemaVersion":2}'); sys.exit(0)
    if mode == "auth":
        print("unauthorized: authentication required", file=sys.stderr); sys.exit(1)
    if mode == "network":
        print("error during connect: connection refused", file=sys.stderr); sys.exit(1)
    if mode == "rate-limit":
        print("toomanyrequests: 429 Too Many Requests", file=sys.stderr); sys.exit(1)
    print("no such manifest: docker.io/" + image, file=sys.stderr); sys.exit(1)
if args and args[0] == "push":
    image = args[-1]
    if tag_of(image) == push_fail_tag:
        print("mock push denied", file=sys.stderr); sys.exit(17)
    print("mock pushed " + image); sys.exit(0)
print("unexpected docker mock arguments: " + json.dumps(args), file=sys.stderr)
sys.exit(99)
'''


def usable_command(command, args):
    if not command:
        return None
    try:
        result = subprocess.run([command, *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10)
        return command if result.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def powershell_runners():
    candidates = [shutil.which("pwsh"), shutil.which("powershell.exe"), shutil.which("powershell")]
    return [p for p in dict.fromkeys(candidates) if usable_command(p, ["-NoProfile", "-Command", "exit 0"])]


def bash_runners():
    candidates = [os.environ.get("BASH_EXE"), shutil.which("bash")]
    if os.name == "nt":
        candidates.extend([
            r"C:\Program Files\Git\bin\bash.exe",
            r"C:\Program Files\Git\usr\bin\bash.exe",
        ])
    return [p for p in dict.fromkeys(candidates) if usable_command(p, ["-c", "exit 0"])]


class PublishScriptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runners = []
        cls.runners.extend(("PowerShell", p) for p in powershell_runners())
        cls.runners.extend(("Bash", p) for p in bash_runners())
        if not cls.runners:
            raise unittest.SkipTest("No PowerShell or Bash runtime is available")

    def run_scenario(self, shell, executable, scenario):
        with tempfile.TemporaryDirectory(prefix="birt-publish-mock-") as temp:
            temp_path = pathlib.Path(temp)
            mock_dir = temp_path / "bin"
            mock_dir.mkdir()
            mock_script = temp_path / "mock_docker.py"
            mock_script.write_text(MOCK_DOCKER, encoding="utf-8")
            log = temp_path / "docker-commands.jsonl"

            if os.name == "nt":
                cmd = mock_dir / "docker.cmd"
                python = str(pathlib.Path(os.sys.executable))
                cmd.write_text(f'@echo off\r\n"{python}" "{mock_script}" %*\r\nexit /b %ERRORLEVEL%\r\n', encoding="utf-8")
            docker = mock_dir / "docker"
            docker.write_text('#!/bin/sh\nexec "$MOCK_PYTHON" "$MOCK_DOCKER_SCRIPT" "$@"\n', encoding="utf-8")
            docker.chmod(0o755)

            env = os.environ.copy()
            env["PATH"] = str(mock_dir) + os.pathsep + env.get("PATH", "")
            env["MOCK_PYTHON"] = os.sys.executable
            env["MOCK_DOCKER_SCRIPT"] = str(mock_script)
            env["MOCK_DOCKER_LOG"] = str(log)
            env["MOCK_MANIFEST"] = scenario.get("manifest", "missing")
            if scenario.get("missing_local"):
                env["MOCK_MISSING_LOCAL_TAG"] = scenario["missing_local"]
            if scenario.get("push_fail"):
                env["MOCK_PUSH_FAIL_TAG"] = scenario["push_fail"]

            if shell == "PowerShell":
                command = [executable, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(PS_SCRIPT), VERSION, "-All"]
                if scenario.get("authorize"):
                    command.append("-Authorize")
                if scenario.get("dry_run"):
                    command.append("-DryRun")
                if scenario.get("replace_existing"):
                    command.append("-ReplaceExisting")
            else:
                command = [executable, str(SH_SCRIPT), VERSION, "--all"]
                if scenario.get("authorize"):
                    command.append("--authorize")
                if scenario.get("dry_run"):
                    command.append("--dry-run")
                if scenario.get("replace_existing"):
                    command.append("--replace-existing")

            result = subprocess.run(command, cwd=ROOT, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=90)
            calls = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
            return result, calls

    def test_publish_safety_scenarios(self):
        scenarios = {
            "new remote tag publishes": {"authorize": True, "expected": 0, "push_count": 4},
            "existing remote tag blocks overwrite": {"authorize": True, "manifest": "exists", "expected": "nonzero", "push_count": 0},
            "existing remote tags replace only with explicit opt-in": {"authorize": True, "replace_existing": True, "manifest": "exists", "expected": 0, "push_count": 4},
            "replacement flag does not replace publishing authorization": {"replace_existing": True, "manifest": "exists", "expected": "nonzero", "push_count": 0},
            "Docker Hub auth failure blocks publish": {"authorize": True, "manifest": "auth", "expected": "nonzero", "push_count": 0},
            "registry rate limit blocks publish": {"authorize": True, "manifest": "rate-limit", "expected": "nonzero", "push_count": 0},
            "registry connection failure blocks publish": {"authorize": True, "manifest": "network", "expected": "nonzero", "push_count": 0},
            "missing local image blocks before registry": {"authorize": True, "missing_local": "4.25.0-standard", "expected": "nonzero", "push_count": 0},
            "push failure stops remaining pushes": {"authorize": True, "push_fail": "4.25.0-dev", "expected": "nonzero", "push_count": 2},
            "dry run does not inspect registry or push": {"dry_run": True, "expected": 0, "push_count": 0},
            "missing authorization blocks publish": {"expected": "nonzero", "push_count": 0},
        }

        for shell, executable in self.runners:
            for label, scenario in scenarios.items():
                with self.subTest(shell=shell, scenario=label):
                    result, calls = self.run_scenario(shell, executable, scenario)
                    if scenario["expected"] == "nonzero":
                        self.assertNotEqual(result.returncode, 0, result.stdout)
                    else:
                        self.assertEqual(result.returncode, scenario["expected"], result.stdout)
                    image_inspects = [call for call in calls if call[:2] == ["image", "inspect"]]
                    expected_inspects = 3 if scenario.get("missing_local") else 4
                    self.assertEqual(len(image_inspects), expected_inspects, "Docker mock was not used for local image checks: " + result.stdout)
                    pushes = [call for call in calls if call and call[0] == "push"]
                    self.assertEqual(len(pushes), scenario["push_count"], result.stdout)
                    if label == "new remote tag publishes":
                        manifests = [call for call in calls if call[:2] == ["manifest", "inspect"]]
                        self.assertEqual(len(manifests), 4, result.stdout)
                        first_push = next(i for i, call in enumerate(calls) if call and call[0] == "push")
                        self.assertTrue(all(call[:2] == ["manifest", "inspect"] for call in calls[first_push - 4:first_push]))
                        self.assertIn("Publishing completed", result.stdout)
                    if label == "existing remote tags replace only with explicit opt-in":
                        manifests = [call for call in calls if call[:2] == ["manifest", "inspect"]]
                        self.assertEqual(len(manifests), 4, result.stdout)
                        first_push = next(i for i, call in enumerate(calls) if call and call[0] == "push")
                        self.assertTrue(all(call[:2] == ["manifest", "inspect"] for call in calls[first_push - 4:first_push]))
                        self.assertIn("replacement was explicitly authorized", result.stdout.lower())
                    if label in ("Docker Hub auth failure blocks publish", "registry connection failure blocks publish"):
                        self.assertNotIn("manifest is absent", result.stdout.lower())
                    if label == "missing local image blocks before registry":
                        self.assertFalse(any(call[:2] == ["manifest", "inspect"] for call in calls), result.stdout)
                    if label == "dry run does not inspect registry or push":
                        self.assertFalse(any(call[:2] == ["manifest", "inspect"] for call in calls), result.stdout)
                    if label == "missing authorization blocks publish":
                        self.assertFalse(any(call[:2] == ["manifest", "inspect"] for call in calls), result.stdout)
                    if label == "replacement flag does not replace publishing authorization":
                        self.assertFalse(any(call[:2] == ["manifest", "inspect"] for call in calls), result.stdout)
                    if label == "push failure stops remaining pushes":
                        self.assertIn("Docker push failed", result.stdout)
                    if label == "Docker Hub auth failure blocks publish":
                        self.assertIn("unauthorized", result.stdout.lower())
                    if label == "registry connection failure blocks publish":
                        self.assertIn("connection refused", result.stdout.lower())


if __name__ == "__main__":
    unittest.main(verbosity=2)
