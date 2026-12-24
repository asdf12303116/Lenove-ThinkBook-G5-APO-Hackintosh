#!/usr/bin/env python3
"""按 versions.lock.json 下载并校验上游发布包，解压到 .cache/deps/。"""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / "versions.lock.json"
CACHE = ROOT / ".cache" / "deps"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def download(name: str, item: dict) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    extracted = CACHE / name
    kind = item.get("type", "zip")

    if kind == "file":
        filename = item.get("filename") or Path(item["url"]).name
        target = extracted / filename
        if target.exists() and sha256(target) == item["sha256"]:
            print(f"[缓存] {name} {item['version']}")
            return extracted
        print(f"[下载] {name} {item['version']} <- {item['url']}")
        extracted.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(item["url"], headers={"User-Agent": "hackintosh-build/1"})
        tmp = target.with_name(target.name + ".part")
        with urllib.request.urlopen(req, timeout=120) as r, tmp.open("wb") as f:
            shutil.copyfileobj(r, f)
        actual = sha256(tmp)
        if actual != item["sha256"]:
            tmp.unlink(missing_ok=True)
            raise SystemExit(f"SHA256 不匹配: {name}\n  期望 {item['sha256']}\n  实际 {actual}")
        tmp.replace(target)
        (extracted / ".complete").write_text("ok\n")
        return extracted

    archive = CACHE / f"{name}.zip"

    if archive.exists() and sha256(archive) == item["sha256"]:
        print(f"[缓存] {name} {item['version']}")
    else:
        print(f"[下载] {name} {item['version']} <- {item['url']}")
        req = urllib.request.Request(item["url"], headers={"User-Agent": "hackintosh-build/1"})
        tmp = archive.with_suffix(".zip.part")
        with urllib.request.urlopen(req, timeout=120) as r, tmp.open("wb") as f:
            shutil.copyfileobj(r, f)
        actual = sha256(tmp)
        if actual != item["sha256"]:
            tmp.unlink(missing_ok=True)
            raise SystemExit(f"SHA256 不匹配: {name}\n  期望 {item['sha256']}\n  实际 {actual}")
        tmp.replace(archive)

    if not (extracted / ".complete").exists():
        if extracted.exists():
            shutil.rmtree(extracted)
        extracted.mkdir(parents=True)
        with zipfile.ZipFile(archive) as z:
            for member in z.infolist():
                # 防止压缩包内路径穿越
                target = (extracted / member.filename).resolve()
                if not str(target).startswith(str(extracted.resolve())):
                    raise SystemExit(f"压缩包包含非法路径: {member.filename}")
            z.extractall(extracted)
        (extracted / ".complete").write_text("ok\n")
    return extracted


def main() -> int:
    lock = json.loads(LOCK.read_text())
    for name, item in lock["artifacts"].items():
        download(name, item)
    print(f"完成：{len(lock['artifacts'])} 个依赖已校验并解压到 {CACHE.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
