"""Write self-contained reports or compare a fresh run with the published files."""

import argparse, json
from pathlib import Path


def publish(root, report, extras=None):
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--check", action="store_true", help="Compare all outputs without writing"
    )
    check = parser.parse_args().check
    out = root / "reports"
    text = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    html = (
        (root / "viewer.html")
        .read_text(encoding="utf-8")
        .replace("/*REPORT*/", text.replace("<", "\\u003c"))
    )
    files = {
        "results.json": text.encode(),
        "index.html": html.encode(),
        **(extras or {}),
    }
    if not check:
        out.mkdir(exist_ok=True)
    stale = []
    for name, content in files.items():
        path = out / name
        if not check:
            path.write_bytes(content)
        elif not path.exists() or path.read_bytes() != content:
            stale.append(name)
    if stale:
        raise SystemExit("Output mismatch: " + ", ".join(stale))
    for k, v in report["metrics"]:
        print(k, v)
    print("Verified" if check else "Generated", len(files), "artifacts")
