"""Upload a folder to the PS5 through "PS5 Web File Manager" (port 8888).

usage: py upload.py <ip> <local folder> <remote parent folder>
"""
import json
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen


def call(url, data, headers=None):
    with urlopen(Request(url, data=data, headers=headers or {}, method="POST"), timeout=300) as reply:
        text = reply.read().decode("utf-8", "replace")
    result = json.loads(text) if text.strip() else {"ok": True}
    if not result.get("ok", True):
        raise SystemExit(f"console refused: {text}")
    return result


def main():
    ip, local, remote = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
    base = f"http://{ip}:8888"
    # param.json goes last so the console does not register a half-copied title.
    files = sorted((p for p in local.rglob("*") if p.is_file()), key=lambda p: (p.name == "param.json", str(p)))
    rels = [f"{local.name}/{p.relative_to(local).as_posix()}" for p in files]
    sizes = [p.stat().st_size for p in files]
    form = {"Content-Type": "application/x-www-form-urlencoded"}
    task = call(f"{base}/api/upload/prepare", urlencode({
        "path": remote, "src": rels[0], "total": sum(sizes), "count": len(files),
        "rels": "\n".join(rels), "sizes": "\n".join(map(str, sizes)),
    }).encode(), form)
    for index, (path, rel, size) in enumerate(zip(files, rels, sizes), start=1):
        call(f"{base}/api/upload-file", path.read_bytes(), {
            "Content-Type": "application/octet-stream", "X-WFM-Task-ID": str(task["task_id"]),
            "X-WFM-Index": str(index), "X-WFM-Path": quote(remote, safe=""), "X-WFM-Rel": quote(rel, safe=""),
            "X-WFM-Size": str(size), "X-WFM-Overwrite": "1",
        })
        print(f"{index}/{len(files)} {rel} ({size} bytes)")
    try:
        call(f"{base}/api/upload/finish", urlencode({"task_id": task["task_id"]}).encode(), form)
    except HTTPError as error:
        # The console closes the task by itself after the last file and then answers 404.
        if error.code != 404:
            raise
    print("done")


if __name__ == "__main__":
    main()
