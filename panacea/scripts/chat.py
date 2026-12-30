#!/usr/bin/env python3
import base64
import json
import mimetypes
import pathlib
import subprocess
import sys
import urllib.error
import urllib.request


def run_opencode(model: str, messages: list, paths: list) -> str:
    if not messages:
        raise ValueError("Empty message")

    # Build a clean single-turn or multi-turn prompt for quick Island chat.
    if len(messages) == 1:
        prompt = str(messages[-1].get("content", "")).strip()
    else:
        lines = ["Continue this conversation concisely and directly in plain text:\n"]
        for m in messages[-16:]:
            role = "User" if m.get("role") == "user" else "Assistant"
            lines.append(f"{role}: {m.get('content', '')}")
        lines.append("\nAssistant:")
        prompt = "\n".join(lines)

    cmd = ["opencode", "run", "--archived", "--format", "json", "-m", model]
    for raw in paths:
        p = pathlib.Path(raw)
        if not p.is_file() or p.stat().st_size > 10 * 1024 * 1024:
            raise ValueError("File unavailable or larger than 10 MB: " + p.name)
        cmd.extend(["--file", str(p)])
    cmd.append(prompt)

    proc = subprocess.run(
        cmd,
        cwd="/tmp",
        capture_output=True,
        text=True,
        timeout=90,
    )
    chunks = []
    err_msg = ""
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except Exception:
            continue
        etype = ev.get("type")
        if etype == "text":
            t = (ev.get("part") or {}).get("text", "")
            if t:
                chunks.append(t)
        elif etype == "error":
            e = ev.get("error") or {}
            err_msg = e.get("data", {}).get("message") or e.get("message") or str(e)

    answer = "".join(chunks).strip()
    if answer:
        return answer
    if err_msg:
        raise RuntimeError(err_msg)
    stderr = (proc.stderr or "").strip()
    raise RuntimeError(stderr or f"opencode exited with code {proc.returncode}")


try:
    request = json.loads(sys.stdin.readline())
    cfg = json.loads((pathlib.Path.home() / ".config/panacea/settings.json").read_text())
    url = str(cfg.get("aiUrl", "")).strip()
    model = str(cfg.get("aiModel", "")).strip()
    if not url or not model:
        raise ValueError("Add the API address and model in launcher settings")

    messages = request.get("messages", [])[-30:]
    paths = request.get("files", [])

    if url.lower() == "opencode":
        answer = run_opencode(model, messages, paths)
        print(json.dumps({"answer": answer}, ensure_ascii=False))
        sys.exit(0)

    if not url.endswith("/chat/completions"):
        url = url.rstrip("/") + "/chat/completions"

    if paths and messages:
        parts = [{"type": "text", "text": messages[-1]["content"]}]
        for raw in paths:
            path = pathlib.Path(raw)
            if not path.is_file() or path.stat().st_size > 5 * 1024 * 1024:
                raise ValueError("File unavailable or larger than 5 MB: " + path.name)
            data = path.read_bytes()
            mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            if mime.startswith("image/"):
                parts.append(
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": "data:" + mime + ";base64," + base64.b64encode(data).decode()
                        },
                    }
                )
            else:
                try:
                    text = data.decode("utf-8")
                except UnicodeDecodeError:
                    raise ValueError("Only images and text files are supported: " + path.name)
                parts.append({"type": "text", "text": "File " + path.name + ":\n" + text})
        messages[-1]["content"] = parts

    headers = {"Content-Type": "application/json"}
    if cfg.get("aiKey"):
        headers["Authorization"] = "Bearer " + cfg["aiKey"]
    body = json.dumps({"model": model, "messages": messages}, ensure_ascii=False).encode()
    req = urllib.request.Request(url, data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=90) as response:
        data = json.load(response)
    answer = data["choices"][0]["message"]["content"]
    print(json.dumps({"answer": answer}, ensure_ascii=False))
except Exception as e:
    print(json.dumps({"error": str(e)}, ensure_ascii=False))
