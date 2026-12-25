"""Frame size and small helpers shared by the clip scripts."""
import subprocess, sys

W, H, FPS = 1080, 1920, 30


def fail(msg):
    print("ERROR:", msg, file=sys.stderr)
    sys.exit(1)


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        fail(r.stderr[-1500:])
