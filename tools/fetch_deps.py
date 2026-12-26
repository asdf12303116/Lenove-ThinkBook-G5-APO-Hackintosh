#!/usr/bin/env python3
"""按 versions.lock.json 下载并校验上游发布包，解压到 .cache/deps/。"""

from __future__ import annotations

import hashlib
import io
import json
import shutil
import sys
import tarfile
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


def ensure_archive(archive: Path, key: str, name: str, item: dict) -> None:
    if archive.exists() and sha256(archive) == item["sha256"]:
        print(f"[缓存] {name} {item['version']}")
        return
    print(f"[下载] {name} {item['version']} <- {item['url']}")
    archive.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(item["url"], headers={"User-Agent": "hackintosh-build/1"})
    tmp = archive.with_name(archive.name + ".part")
    with urllib.request.urlopen(req, timeout=180) as r, tmp.open("wb") as f:
        shutil.copyfileobj(r, f)
    actual = sha256(tmp)
    if actual != item["sha256"]:
        tmp.unlink(missing_ok=True)
        raise SystemExit(f"SHA256 不匹配: {key}\n  期望 {item['sha256']}\n  实际 {actual}")
    tmp.replace(archive)


def _ar_members(data: bytes):
    if not data.startswith(b"!<arch>\n"):
        raise SystemExit("不是有效的 Debian ar 包")
    off = 8
    while off + 60 <= len(data):
        header = data[off:off + 60]
        off += 60
        name = header[:16].decode("ascii", "replace").strip().rstrip("/")
        size = int(header[48:58].decode("ascii").strip())
        body = data[off:off + size]
        off += size + (size & 1)
        yield name, body


def extract_deb(name: str, item: dict, extracted: Path) -> None:
    archive = CACHE / f"{name}.deb"
    ensure_archive(archive, name, name, item)
    if (extracted / ".complete").exists():
        return
    if extracted.exists():
        shutil.rmtree(extracted)
    extracted.mkdir(parents=True)

    data_member = None
    for member_name, body in _ar_members(archive.read_bytes()):
        if member_name.startswith("data.tar"):
            data_member = body
            break
    if data_member is None:
        raise SystemExit(f"{name}: Debian 包缺少 data.tar")

    with tarfile.open(fileobj=io.BytesIO(data_member), mode="r:*") as tf:
        members = {}
        for m in tf.getmembers():
            path = m.name[2:] if m.name.startswith("./") else m.name
            members[path.lstrip("/")] = m

        def read_member(path: str) -> bytes:
            seen = set()
            while True:
                if path in seen:
                    raise SystemExit(f"{name}: 固件符号链接循环: {path}")
                seen.add(path)
                m = members.get(path)
                if m is None:
                    raise SystemExit(f"{name}: Debian 包缺少文件: {path}")
                if m.isfile():
                    f = tf.extractfile(m)
                    if f is None:
                        raise SystemExit(f"{name}: 无法读取: {path}")
                    return f.read()
                if m.issym():
                    target = m.linkname
                    if not target.startswith("/"):
                        target = str((Path(path).parent / target))
                    path = str(Path(target)).lstrip("./")
                    continue
                raise SystemExit(f"{name}: 不是普通文件: {path}")

        base = item.get("package_dir", "").strip("/")
        for filename in item.get("files", []):
            data = read_member(f"{base}/{filename}")
            (extracted / filename).write_bytes(data)
        for path in members:
            if path.endswith("/firmware-amd-graphics/copyright"):
                (extracted / "copyright.txt").write_bytes(read_member(path))
                break
    (extracted / ".complete").write_text("ok\n")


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

    if kind == "deb":
        extract_deb(name, item, extracted)
        return extracted

    if kind == "tar":
        archive = CACHE / f"{name}.tar.gz"
        ensure_archive(archive, name, name, item)
        if not (extracted / ".complete").exists():
            if extracted.exists():
                shutil.rmtree(extracted)
            extracted.mkdir(parents=True)
            with tarfile.open(archive, "r:*") as tf:
                for member in tf.getmembers():
                    target = (extracted / member.name).resolve()
                    if not str(target).startswith(str(extracted.resolve())):
                        raise SystemExit(f"压缩包包含非法路径: {member.name}")
                tf.extractall(extracted)
            (extracted / ".complete").write_text("ok\n")
        return extracted

    if kind != "zip":
        raise SystemExit(f"{name}: 不支持的依赖类型 {kind!r}")

    archive = CACHE / f"{name}.zip"
    ensure_archive(archive, name, name, item)

    if not (extracted / ".complete").exists():
        if extracted.exists():
            shutil.rmtree(extracted)
        extracted.mkdir(parents=True)
        with zipfile.ZipFile(archive) as z:
            for member in z.infolist():
                if (member.filename.startswith("__MACOSX/")
                        or "/__MACOSX/" in member.filename
                        or Path(member.filename).name.startswith("._")):
                    continue
                # 防止压缩包内路径穿越
                target = (extracted / member.filename).resolve()
                if not str(target).startswith(str(extracted.resolve())):
                    raise SystemExit(f"压缩包包含非法路径: {member.filename}")
                z.extract(member, extracted)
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
