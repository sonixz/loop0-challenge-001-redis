#!/usr/bin/env python3
"""Checkpoint-driven CodeCrafters stage runner: ONE step per invocation.

A step is:
  1. read the current stage with `codecrafters task --raw`;
  2. refuse to act if that stage is not in the allow-list, or has failed too often;
  3. run the independent checks (a command you give);
  4. run the official `codecrafters test`;
  5. only with --submit: run `codecrafters submit`, then read the current stage again
     to see whether CodeCrafters advanced on its own;
  6. write redacted logs and append the step to a checkpoint file; print one outcome.

It never loops, never polls in the background and never touches the browser. The coding
agent (or a person) changes the code between steps. Uses documented CLI commands only.

Outcomes (exit code):
  NEXT       0  stage passed and submitted; CodeCrafters advanced to another allowed stage
  PASSED     0  stage passed `test` (no --submit given)
  SCOPE_END  0  stage passed and submitted; the new current stage is outside the allow-list
  GATE       3  stage passed and submitted, but the current stage did not change
  FAILED     1  independent checks or the official tester failed
  BLOCKED    2  out-of-scope stage, repeated failures, paid/access message, or unclear output
"""

import argparse
import datetime as dt
import json
import os
import re
import shlex
import subprocess
import sys
import time

ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
REDACT = [
    (re.compile(r"git\.codecrafters\.io/\S+"), "git.codecrafters.io/<redacted>"),
    (re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"), "<redacted-id>"),
]
# Messages that mean "you need to pay or lack access": stop, never retry.
PAYWALL = re.compile(r"membership|subscribe|upgrade your|requires? access|not available on your plan|\blocked\b",
                     re.IGNORECASE)
QUEUE = re.compile(r"You are in queue", re.IGNORECASE)
SLUG = re.compile(r"\(#([a-z0-9]{3})\)")


def clean(text):
    text = ANSI.sub("", text).replace("\r", "")
    for pattern, repl in REDACT:
        text = pattern.sub(repl, text)
    return text


def run(cmd, cwd, timeout=600):
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout,
                          shell=isinstance(cmd, str))
    return proc.returncode, clean(proc.stdout + proc.stderr)


def current_stage(cli, checkout):
    rc, out = run([cli, "task", "--raw"], checkout, timeout=60)
    first = out.strip().splitlines()[0] if out.strip() else ""
    m = SLUG.search(first)
    return (m.group(1) if m else None), first.lstrip("# ").strip()


def tester_verdict(output, slug):
    """'passed', 'failed', 'paid' or 'unclear' for the given stage, from tester output."""
    # Only CodeCrafters' own messages count: tester, compile and program lines echo the stage's Redis
    # commands (Pub/Sub stages send SUBSCRIBE), which must not read as a paywall.
    own = "\n".join(line for line in output.splitlines()
                     if not re.match(r"\s*\[(tester::|compile\]|your_program\])", line)
                     and not line.startswith("Upgrade to skip the wait"))
    if PAYWALL.search(own):
        return "paid"
    tag = f"[tester::#{slug.upper()}]"
    stage_pass = f"{tag} Test passed." in output
    stage_fail = f"{tag} Test failed" in output
    overall_pass = "Test passed. Congrats!" in output
    if stage_pass and overall_pass and not stage_fail:
        return "passed"
    if stage_fail or "Test failed" in output:
        return "failed"
    return "unclear"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--checkout", required=True, help="path to the CodeCrafters submission repository")
    ap.add_argument("--cli", default=os.environ.get("CODECRAFTERS_CLI", "codecrafters"))
    ap.add_argument("--allow", required=True, help="comma-separated stage slugs this run may act on, in order")
    ap.add_argument("--independent", required=True,
                    help="shell command for the independent checks; {checkout} and {slug} are substituted")
    ap.add_argument("--submit", action="store_true", help="also submit when the official test passes")
    ap.add_argument("--max-failures", type=int, default=2, help="stop after this many failed steps on one stage")
    ap.add_argument("--state", required=True, help="checkpoint JSON file (appended)")
    ap.add_argument("--logs", required=True, help="directory for redacted logs")
    ap.add_argument("--recheck", type=int, default=3, help="bounded re-reads of the stage after a submit (5 s apart)")
    args = ap.parse_args()

    allow = [s.strip().lower() for s in args.allow.split(",") if s.strip()]
    checkout = os.path.abspath(args.checkout)
    os.makedirs(args.logs, exist_ok=True)
    state = {"steps": []}
    if os.path.exists(args.state):
        with open(args.state) as f:
            state = json.load(f)
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    step = {"utc": now, "submit": args.submit}

    def finish(outcome, reason, code):
        step.update(outcome=outcome, reason=reason)
        state["steps"].append(step)
        with open(args.state, "w") as f:
            json.dump(state, f, indent=2)
            f.write("\n")
        print(f"{outcome}: {reason}")
        return code

    def save(name, text):
        n = len(state["steps"]) + 1  # step number keeps every log; a later step never overwrites an earlier one
        path = os.path.join(args.logs, f"{allow.index(slug) + 1:02d}-{slug}-step{n}-{name}.log")
        header = f"# stage_runner · {name} · stage #{slug} · utc {now}\n"
        with open(path, "w") as f:
            f.write(header + text)
        step.setdefault("logs", []).append(os.path.relpath(path))

    slug, title = current_stage(args.cli, checkout)
    step.update(stage=slug, title=title)
    if slug is None:
        return finish("BLOCKED", f"could not read the current stage ({title!r})", 2)
    if slug not in allow:
        return finish("BLOCKED", f"current stage #{slug} ({title}) is outside the allow-list; nothing run", 2)
    fails = sum(1 for s in state["steps"] if s.get("stage") == slug and s.get("outcome") == "FAILED")
    if fails >= args.max_failures:
        return finish("BLOCKED", f"#{slug} already failed {fails} times; needs a person to look", 2)

    rc, out = run(args.independent.format(checkout=shlex.quote(checkout), slug=slug), os.getcwd())
    save("independent", out)
    step["independent"] = "passed" if rc == 0 else "failed"
    if rc != 0:
        return finish("FAILED", f"independent checks failed for #{slug}", 1)

    _, out = run([args.cli, "test"], checkout)
    save("test", out)
    verdict = tester_verdict(out, slug)
    step.update(official_test=verdict, queued=bool(QUEUE.search(out)))
    if verdict == "paid":
        return finish("BLOCKED", "tester output mentions membership or access; not retrying", 2)
    if verdict != "passed":
        return finish("FAILED" if verdict == "failed" else "BLOCKED", f"official test {verdict} for #{slug}",
                      1 if verdict == "failed" else 2)
    if not args.submit:
        return finish("PASSED", f"#{slug} passed the official test (not submitted)", 0)

    _, out = run([args.cli, "submit", "-m", f"Stage {slug} via stage_runner"], checkout)
    save("submit", out)
    verdict = tester_verdict(out, slug)
    step["official_submit"] = verdict
    if verdict != "passed":
        return finish("BLOCKED" if verdict in ("paid", "unclear") else "FAILED",
                      f"official submit {verdict} for #{slug}", 2 if verdict in ("paid", "unclear") else 1)

    new_slug, new_title = slug, title
    for i in range(max(1, args.recheck)):
        new_slug, new_title = current_stage(args.cli, checkout)
        if new_slug != slug:
            break
        if i + 1 < args.recheck:
            time.sleep(5)
    step.update(next_stage=new_slug, next_title=new_title, advanced_without_browser=new_slug != slug)
    if new_slug == slug:
        return finish("GATE", f"#{slug} passed, but the current stage is unchanged: confirm it in the web app", 3)
    if new_slug in allow:
        return finish("NEXT", f"#{slug} passed and submitted; CodeCrafters moved to #{new_slug} ({new_title})", 0)
    return finish("SCOPE_END", f"#{slug} passed; next stage #{new_slug} ({new_title}) is outside the allow-list", 0)


if __name__ == "__main__":
    sys.exit(main())
