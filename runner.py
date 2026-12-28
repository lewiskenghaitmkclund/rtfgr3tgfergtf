"""Run one script and relay its output and a heartbeat to the app.

Protocol on stdout: \x1elog\x1e<line> and \x1ebeat\x1e. stdin is inherited by
the script, and the script stays in this process group so one signal kills both.
"""
import argparse
import codecs
import os
import select
import subprocess
import sys
import threading

BEAT_SECONDS = 3
_out_lock = threading.Lock()


def emit(kind, payload=""):
    with _out_lock:
        sys.stdout.write(f"\x1e{kind}\x1e{payload}\n")
        sys.stdout.flush()


def beat(done):
    while not done.wait(BEAT_SECONDS):
        emit("beat")


def relay(stream):
    """Emit whole lines, plus a partial one (an input() prompt) once output pauses."""
    fd = stream.fileno()
    decode = codecs.getincrementaldecoder("utf-8")("replace").decode
    pending = ""
    while True:
        ready, _, _ = select.select([fd], [], [], 0.2 if pending else None)
        if not ready:
            emit("log", pending)
            pending = ""
            continue
        chunk = os.read(fd, 65536)
        if not chunk:
            break
        *lines, pending = (pending + decode(chunk)).split("\n")
        for line in lines:
            emit("log", line.rstrip("\r"))
        if len(pending) > 4096:
            emit("log", pending)
            pending = ""
    if pending:
        emit("log", pending)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cwd", required=True)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command

    done = threading.Event()
    threading.Thread(target=beat, args=(done,), daemon=True).start()
    try:
        proc = subprocess.Popen(
            command, cwd=args.cwd, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
    except OSError as e:
        emit("log", f"❌ cannot start: {e}")
        return 127
    relay(proc.stdout)
    code = proc.wait()
    done.set()
    return code if code >= 0 else 128 - code


if __name__ == "__main__":
    sys.exit(main())
