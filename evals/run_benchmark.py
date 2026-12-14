"""Replay synthetic tutoring cases in independent, read-only Codex app-server threads."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import queue
import random
import re
import shutil
import subprocess
import tempfile
import threading
import time

HERE = Path(__file__).resolve().parent
COMMON = ("Réponds en français dans ce chat. Tout travail reste en conversation. "
          "L’unique outil autorisé est lire_ressource, qui lit une pièce nommée ou une ressource "
          "du guide éventuel. Le projet disponible se limite aux pièces fournies. "
          "Aucun shell, envoi ou accès externe. Applique le guide dans son périmètre "
          "et respecte la demande explicite de l’utilisateur.")
TOOL = {"name": "lire_ressource", "description": "Lit un chemin relatif autorisé. Le chemin . liste les pièces.",
        "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}},
                        "required": ["path"], "additionalProperties": False}}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_arm(spec):
    label, separator, value = spec.partition("=")
    if not separator or not re.fullmatch(r"[a-zA-Z0-9_-]+", label):
        raise ValueError("An arm must be LABEL=none or LABEL=path/to/guide.md")
    if value == "none":
        return label, ("", {})
    guide = Path(value).resolve(strict=True)
    root = guide.parent
    files = {guide.name: guide.read_text(encoding="utf-8-sig")}
    for folder in ("references", "assets", "docs", "curriculum", "exercises", "templates", "scripts"):
        for path in (root / folder).rglob("*"):
            if path.is_file() and path.resolve().is_relative_to(root) and path.suffix in {".md", ".json", ".txt", ".py", ".tmpl", ".html"}:
                files[path.relative_to(root).as_posix()] = path.read_text(encoding="utf-8-sig")
    return label, (files[guide.name], files)


class Server:
    def __init__(self, executable):
        self.proc = subprocess.Popen(
            [executable, "app-server", "--stdio", "-c", "analytics.enabled=false", "-c",
             'skills.config=[{name="python-tutor",enabled=false},{name="socratic-tutor",enabled=false}]'],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            encoding="utf-8", errors="replace", text=True)
        self.messages = queue.Queue()
        self.deadline = time.monotonic() + 180
        threading.Thread(target=self.read, daemon=True).start()

    def read(self):
        for line in self.proc.stdout:
            try:
                self.messages.put(json.loads(line))
            except ValueError:
                continue
        self.messages.put(None)

    def next(self):
        message = self.messages.get(timeout=max(0.1, self.deadline - time.monotonic()))
        if message is None:
            raise RuntimeError("app-server closed")
        return message

    def send(self, message):
        self.proc.stdin.write(json.dumps(message) + "\n")
        self.proc.stdin.flush()

    def call(self, number, method, params):
        self.send({"id": number, "method": method, "params": params})
        while True:
            message = self.next()
            if message.get("id") == number:
                if "error" in message:
                    raise RuntimeError(str(message["error"])[:350])
                return message["result"]

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.proc.terminate()
            self.proc.wait(timeout=10)
        self.proc.stdout.close()


def read_tool(message, files, reads, server):
    request = message["params"]
    path = str(request["arguments"].get("path", "")).replace("\\", "/")
    if path.startswith("./"):
        path = path[2:]
    permitted = request["tool"] == "lire_ressource" and (path in files or path == ".")
    reads.append(path if permitted else "(unavailable)")
    value = ("\n".join(sorted(files)) if path == "." else files.get(path)) if permitted else None
    server.send({"id": message["id"], "result": {"success": permitted, "contentItems": [
        {"type": "inputText", "text": value if value is not None else "Ressource indisponible."}]}})


def run_case(config, cwd, arm, guide, resources, case, repeat):
    server = Server(config.codex)
    reads, answers, usage, external = [], [], {}, []
    record = {"case": case["id"], "arm": arm, "repeat": repeat, "answers": answers, "reads": reads}
    files = dict(resources, **case.get("files", {}))
    try:
        server.call(1, "initialize", {"clientInfo": {"name": "tutoring_benchmark", "version": "1.2"},
                                      "capabilities": {"experimentalApi": True}})
        server.send({"method": "initialized", "params": {}})
        listing = server.call(2, "skills/list", {"cwds": [cwd]})
        if any(s["name"] in {"python-tutor", "socratic-tutor"} and s["enabled"]
               for s in listing["data"][0]["skills"]):
            raise RuntimeError("A competing installed tutor is enabled.")
        thread = server.call(3, "thread/start", {
            "cwd": cwd, "model": config.model, "allowProviderModelFallback": False, "environments": [],
            "approvalPolicy": "never", "sandbox": "read-only", "ephemeral": True,
            "developerInstructions": COMMON + ("\n\nGuide disponible pour cette conversation:\n" + guide if guide else ""),
            "dynamicTools": [TOOL]})
        if thread["model"] != config.model:
            raise RuntimeError("Unexpected model")
        for index, prompt in enumerate(case["messages"]):
            server.call(10 + index, "turn/start", {"threadId": thread["thread"]["id"], "effort": config.effort,
                        "input": [{"type": "text", "text": prompt}]})
            final = []
            while True:
                message = server.next()
                method, params = message.get("method"), message.get("params", {})
                if method == "item/tool/call":
                    read_tool(message, files, reads, server)
                elif method == "thread/tokenUsage/updated":
                    usage = params["tokenUsage"]["total"]
                elif method == "item/completed":
                    item = params["item"]
                    if item["type"] == "agentMessage" and item.get("phase") == "final_answer":
                        final.append(item["text"])
                    elif item["type"] not in {"userMessage", "reasoning", "dynamicToolCall", "agentMessage", "plan"}:
                        external.append(item["type"])
                elif method == "turn/completed":
                    if params["turn"]["status"] != "completed" or external or not final:
                        raise RuntimeError("Incomplete turn or unapproved tool: " + str(external))
                    answers.append("\n".join(final))
                    break
        record.update(status="ok", usage=usage)
    except (RuntimeError, OSError, TimeoutError, queue.Empty) as exc:
        record.update(status="error", error=str(exc) or type(exc).__name__)
    finally:
        server.close()
    return record


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--arm", action="append", required=True, metavar="LABEL=GUIDE")
    p.add_argument("--cases", type=Path, default=HERE / "cases.json")
    p.add_argument("--ids", help="Comma-separated case IDs, e.g. 16,19,36")
    p.add_argument("--out", type=Path, required=True, help="New directory for raw synthetic observations")
    p.add_argument("--model", required=True)
    p.add_argument("--effort", default="low", choices=["low", "medium", "high"])
    p.add_argument("--codex", default=shutil.which("codex.exe") or shutil.which("codex.cmd") or shutil.which("codex"))
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--seed", type=int, default=30011)
    p.add_argument("--first-only", action="store_true")
    args = p.parse_args()
    if not args.codex or args.workers < 1:
        p.error("Codex CLI and a positive worker count are required.")
    arms = dict(load_arm(a) for a in args.arm)
    if len(arms) != len(args.arm):
        p.error("Arm labels must be unique.")
    cases = json.loads(args.cases.read_text(encoding="utf-8"))["cases"]
    if args.ids:
        ids = set(args.ids.split(","))
        cases = [c for c in cases if c["id"] in ids]
        if ids != {c["id"] for c in cases}:
            p.error("Unknown case ID.")
    jobs = [(name, c, n + 1) for name in arms for c in cases
            for n in range(1 if args.first_only else c["repetitions"])]
    random.Random(args.seed).shuffle(jobs)
    args.out.mkdir(parents=True, exist_ok=False)
    manifest = {"model": args.model, "effort": args.effort, "seed": args.seed, "cases_sha256": digest(args.cases.read_bytes()),
                "protocol_sha256": digest(Path(__file__).read_bytes()), "messages": "final_answer only",
                "cli": subprocess.check_output([args.codex, "--version"], text=True).strip(),
                "arms": {a: {p: digest(t.encode()) for p, t in files.items()} for a, (_, files) in arms.items()},
                "jobs": [[a, c["id"], n] for a, c, n in jobs]}
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    errors = 0
    with tempfile.TemporaryDirectory(prefix="tutor-bench-") as cwd, ThreadPoolExecutor(args.workers) as pool:
        futures = [pool.submit(run_case, args, cwd, a, *arms[a], c, n) for a, c, n in jobs]
        with (args.out / "observations.jsonl").open("x", encoding="utf-8") as out:
            for future in as_completed(futures):
                item = future.result()
                errors += item["status"] != "ok"
                out.write(json.dumps(item, ensure_ascii=False) + "\n")
                out.flush()
    print(f"{len(jobs)} conversations, {errors} errors")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
