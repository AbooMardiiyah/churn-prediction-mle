"""Regenerate Python 3.12 / Linux x86-64 Docker dependency locks using uv."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    for service in ("common", "serving", "ui", "native"):
        command = [
            "uv", "pip", "compile", f"requirements-{service}.txt",
            "--python-version", "3.12", "--python-platform", "x86_64-manylinux_2_28",
            "--generate-hashes", "--no-annotate", "--no-header",
            "--cache-dir", "/tmp/churn-runtime-uv-cache",
            "--output-file", f"requirements-{service}.lock",
        ]
        if service != "common":
            command += ["--constraint", "requirements-common.lock"]
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
        if result.returncode:
            print(result.stderr, file=sys.stderr)
            return result.returncode
        print(f"Updated requirements-{service}.lock", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
