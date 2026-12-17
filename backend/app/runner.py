"""Run learners' Python code in a separate, time- and memory-limited process.

This is a *basic* sandbox suitable for a classroom or a local install: the code
runs in its own process, in an empty temporary directory, with a minimal
environment, a wall-clock timeout and (on Linux/macOS) CPU, memory and file-size
limits. It is NOT a security boundary against a determined attacker; for a
public deployment run the app inside a container or VM with no secrets and no
network (see README).
"""
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field

MAX_OUTPUT = 10_000  # characters of stdout/stderr returned to the learner

try:
    import resource
except ImportError:  # Windows
    resource = None


@dataclass
class RunResult:
    stdout: str = ""
    stderr: str = ""
    timed_out: bool = False
    returncode: int = 0
    tests: list = field(default_factory=list)

    @property
    def ok(self):
        return not self.timed_out and self.returncode == 0

    def to_dict(self):
        return {
            "stdout": self.stdout,
            "stderr": self.stderr,
            "timed_out": self.timed_out,
            "returncode": self.returncode,
            "ok": self.ok,
            "tests": self.tests,
        }


def _limits(timeout, memory_mb):
    def apply():
        if resource is None:
            return
        cpu = int(timeout) + 1
        resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu))
        mem = memory_mb * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (mem, mem))
        resource.setrlimit(resource.RLIMIT_FSIZE, (1024 * 1024, 1024 * 1024))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    return apply


def python_executable():
    """Path of a Python interpreter for running learners' code.

    Under uWSGI (e.g. on PythonAnywhere) sys.executable is the uWSGI binary,
    not Python, so look for the interpreter of the current virtualenv instead.
    The PYTHON_RUNNER environment variable overrides the choice.
    """
    override = os.environ.get("PYTHON_RUNNER")
    if override:
        return override
    exe = sys.executable or ""
    if os.path.basename(exe).lower().startswith("python"):
        return exe
    candidates = [
        os.path.join(sys.prefix, "bin", "python3"),
        os.path.join(sys.prefix, "Scripts", "python.exe"),
        shutil.which("python3"),
        shutil.which("python"),
    ]
    for candidate in candidates:
        if candidate and os.path.exists(candidate):
            return candidate
    return exe


def _truncate(text):
    if len(text) > MAX_OUTPUT:
        return text[:MAX_OUTPUT] + "\n... output truncated ..."
    return text


# Every child program starts by switching its pipes to UTF-8. Without this,
# Python on Windows talks to pipes in the ANSI code page (e.g. cp1251) and
# crashes on emoji. "-I" ignores PYTHONIOENCODING, so it is done in code.
_UTF8_PRELUDE = """
import sys
for _stream in (sys.stdin, sys.stdout, sys.stderr):
    _stream.reconfigure(encoding="utf-8", errors="replace")
del _stream
"""

# Runs the learner's program from main.py so tracebacks name "<your code>".
_PROGRAM = _UTF8_PRELUDE + """
with open("main.py", encoding="utf-8") as _f:
    _src = _f.read()
exec(compile(_src, "<your code>", "exec"), {"__name__": "__main__"})
"""


def _run(program, stdin_text, timeout, memory_mb, user_code=None):
    with tempfile.TemporaryDirectory(prefix="pyb-run-") as workdir:
        if user_code is not None:
            with open(os.path.join(workdir, "main.py"), "w", encoding="utf-8") as f:
                f.write(user_code)
        env = {"PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1", "PATH": os.defpath}
        if os.name == "nt" and "SYSTEMROOT" in os.environ:
            env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]  # Python on Windows needs it to start
        try:
            proc = subprocess.run(
                [python_executable(), "-I", "-X", "utf8", "-c", _UTF8_PRELUDE + program],
                input=stdin_text,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                cwd=workdir,
                env=env,
                preexec_fn=_limits(timeout, memory_mb) if resource else None,
            )
        except subprocess.TimeoutExpired as exc:
            out = exc.stdout or ""
            if isinstance(out, bytes):
                out = out.decode("utf-8", "replace")
            return RunResult(
                stdout=_truncate(out),
                stderr=f"Time limit exceeded: your program ran longer than {timeout} seconds.\n"
                       "Check for an infinite loop or an input() call with no input given.",
                timed_out=True,
                returncode=-1,
            )
        return proc.stdout, proc.stderr, proc.returncode


def run_code(code, stdin_text="", timeout=5, memory_mb=256):
    """Run a whole program and return what it printed."""
    result = _run(_PROGRAM, stdin_text, timeout, memory_mb, user_code=code)
    if isinstance(result, RunResult):
        return result
    stdout, stderr, rc = result
    return RunResult(stdout=_truncate(stdout), stderr=_clean_traceback(stderr), returncode=rc)


# The harness runs inside the child process. It defines the learner's code,
# evaluates every test call and prints a JSON report after a random marker so
# that ordinary print() output from the learner cannot be confused with it.
_HARNESS = r'''
import ast, contextlib, io, json, sys, traceback
payload = json.loads(sys.stdin.read())
marker = payload["marker"]
captured = io.StringIO()
ns = {"__name__": "__main__"}
report = {"error": None, "tests": []}
real_stdout = sys.stdout
try:
    with contextlib.redirect_stdout(captured):
        exec(compile(payload["code"], "<your code>", "exec"), ns)
except BaseException:
    report["error"] = traceback.format_exc(limit=-3)
else:
    for test in payload["tests"]:
        item = {"call": test["call"], "expected": test["expected"]}
        try:
            expected = ast.literal_eval(test["expected"])
            with contextlib.redirect_stdout(captured):
                got = eval(test["call"], ns)
            item["got"] = repr(got)
            if isinstance(expected, float) and isinstance(got, (int, float)) and not isinstance(got, bool):
                ok = abs(got - expected) < 1e-9
            else:
                # 1 == True in Python, but a learner returning True instead of 1 is a mistake.
                ok = got == expected and isinstance(got, bool) == isinstance(expected, bool)
            item["passed"] = bool(ok)
        except BaseException as exc:
            item["got"] = f"{type(exc).__name__}: {exc}"
            item["passed"] = False
        report["tests"].append(item)
real_stdout.write("\n" + marker + json.dumps(report))
real_stdout.write("\n__USER_OUTPUT__" + json.dumps(captured.getvalue()))
'''


def check_exercise(code, tests, timeout=5, memory_mb=256):
    """Run the learner's code and the exercise tests; return a RunResult with .tests."""
    marker = "__REPORT_" + secrets.token_hex(16) + "__"
    payload = json.dumps({"code": code, "tests": tests, "marker": marker})
    result = _run(_HARNESS, payload, timeout, memory_mb)
    if isinstance(result, RunResult):
        result.tests = [{"call": t["call"], "expected": t["expected"], "got": "—", "passed": False}
                        for t in tests]
        return result

    stdout, stderr, rc = result
    if marker not in stdout:
        return RunResult(stdout="", stderr=_clean_traceback(stderr) or "Your program stopped unexpectedly.",
                         returncode=rc or 1,
                         tests=[{**t, "got": "—", "passed": False} for t in tests])

    report_part = stdout.split(marker, 1)[1]
    report_json, _, user_out = report_part.partition("\n__USER_OUTPUT__")
    report = json.loads(report_json)
    user_stdout = json.loads(user_out) if user_out else ""
    err = _clean_traceback(report["error"] or "")
    if report["error"]:
        report["tests"] = [{**t, "got": "—", "passed": False} for t in tests]
    return RunResult(stdout=_truncate(user_stdout), stderr=err,
                     returncode=1 if report["error"] else 0, tests=report["tests"])


def _clean_traceback(text):
    """Hide the runner's own frames so learners only see lines from their code."""
    if not text:
        return ""
    lines, skipping = [], False
    for line in text.splitlines():
        if 'File "<string>"' in line:
            skipping = True          # drop this frame header ...
            continue
        if skipping and line.startswith("    "):
            continue                 # ... and its source line / ^^^ markers
        skipping = False
        lines.append(line)
    return _truncate("\n".join(lines).strip())
