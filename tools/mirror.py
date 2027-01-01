"""把官方更新源同步到一个文件夹，当静态文件公开出去。不需要私钥。要求见 docs/mirror.md。

python tools/mirror.py 要公开的文件夹

先验签，再下载、核对，都齐了才换清单。有一处不对就停下，文件夹里还是原来那份。这个文件不引用别的工具，只要旁边上一层有 keys.txt。
"""

import argparse
import base64
import hashlib
import json
import os
import re
import secrets
import sys
import time
import urllib.request
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

HOMES = ("https://eavekit.github.io/awesome-eavekit", "https://raw.githubusercontent.com/eavekit/awesome-eavekit/site")
MOST, SECONDS = 50 * 1024 * 1024, 120
KEEP = 2 * 86400  # 清单里没有了的文件再留这么久，拿着旧清单的还能下完
PACK, SHOT = re.compile(r"[a-z0-9_]+-\d+\.\d+\.\d+\.eave"), re.compile(r"[0-9a-f]{64}\.(webp|png|jpg)")


class Stop(Exception):
    """有一处不对，不换。"""


def fetch(url: str) -> bytes:
    until = time.monotonic() + SECONDS
    with urllib.request.urlopen(urllib.request.Request(url, headers={"user-agent": "eavekit-mirror"}), timeout=20) as r:  # noqa: S310  地址是写死的
        data = bytearray()
        while piece := r.read1(65536):
            data += piece
            if len(data) > MOST or time.monotonic() > until:
                raise OSError(f"{url} 过大或过慢")
        if r.length:
            raise OSError(f"{url} 没有下完")
        return bytes(data)


def keys(file: Path) -> list[str]:
    return [x for line in file.read_text("utf-8").splitlines() if (x := line.partition("#")[0].strip())]


def which(body: bytes, sign: bytes, known: Sequence[str]) -> int:
    """是第几把公钥签的。"""
    try:
        raw = base64.b64decode(sign, validate=True)
    except ValueError:
        raise Stop("签名的格式不对") from None
    for i, key in enumerate(known):
        try:
            Ed25519PublicKey.from_public_bytes(base64.b64decode(key)).verify(raw, body)
            return i
        except InvalidSignature:
            pass
    raise Stop("清单的签名不对")


def wanted(got: dict[str, Any]) -> dict[str, str]:
    """清单要的文件和哈希。名字不合规矩的不收，免得写到别处去。"""
    out = {}
    for row in got["plugins"]:
        if not PACK.fullmatch(row["file"]) or not re.fullmatch(r"[0-9a-f]{64}", row["sha256"]):
            raise Stop(f"清单里的文件名不对：{row['file']}")
        out[row["file"]] = row["sha256"]
        for shot in row.get("shots", ()):
            if not SHOT.fullmatch(shot):
                raise Stop(f"清单里的截图名不对：{shot}")
            out[f"shots/{shot}"] = shot[:64]
    return out


def put(file: Path, data: bytes) -> None:
    """写完整了再改名，别人不会读到半个文件。"""
    file.parent.mkdir(parents=True, exist_ok=True)
    temp = file.with_name(f".{file.name}.{secrets.token_hex(4)}")
    try:
        with temp.open("wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        temp.chmod(0o644)
        temp.replace(file)
    finally:
        temp.unlink(missing_ok=True)


def fine(file: Path, sha256: str) -> bool:
    return file.is_file() and hashlib.sha256(file.read_bytes()).hexdigest() == sha256


def sync(home: str, folder: Path, known: Sequence[str], get: Callable[[str], bytes] = fetch) -> str:
    """从一个地址同步，返回做了什么。"""
    index, signature, now = folder / "index.json", folder / "index.sig", time.time()
    mine = -1, -1  # 手里这份是第几把公钥签的、第几份
    if index.is_file() and signature.is_file():
        try:
            mine = which(index.read_bytes(), signature.read_bytes(), known), json.loads(index.read_bytes())["serial"]
        except Stop:
            pass  # 手里的坏了，重新取
    sign = get(f"{home}/index.sig")
    same = mine[1] >= 0 and sign == signature.read_bytes()
    body = index.read_bytes() if same else get(f"{home}/index.json")
    new = which(body, sign, known)
    got = json.loads(body)
    if got["until"] < now:
        raise Stop("清单已过期")
    if (new, got["serial"]) < mine:
        raise Stop(f"第 {got['serial']} 份清单比手里的第 {mine[1]} 份旧")
    want = wanted(got)
    lack = [name for name, sha in want.items() if not fine(folder / name, sha)]
    for name in lack:
        data = get(f"{home}/{name}")
        if hashlib.sha256(data).hexdigest() != want[name]:
            raise Stop(f"{name} 和清单里的哈希不一致")
        put(folder / name, data)
    if not same:
        put(index, body)
        put(signature, sign)
    for file in (*folder.glob("*.eave"), *(folder / "shots").glob("*")):
        name = file.relative_to(folder).as_posix()
        if name in want:
            os.utime(file)  # 从不在清单里的那天开始算
        elif PACK.fullmatch(name) or SHOT.fullmatch(file.name):
            if file.stat().st_mtime < now - KEEP:
                file.unlink()
    return f"第 {got['serial']} 份，{'没有变化' if same and not lack else f'下载了 {len(lack)} 个文件'}"


def main() -> None:
    ask = argparse.ArgumentParser(description="把官方更新源同步到一个文件夹")
    ask.add_argument("folder", type=Path, help="要公开的文件夹，只放镜像")
    ask.add_argument("--keys", type=Path, default=Path(__file__).parent.parent / "keys.txt", help="公钥，默认用仓库里的 keys.txt")
    told = ask.parse_args()
    told.folder.mkdir(parents=True, exist_ok=True)
    known, wrong = keys(told.keys), []
    for home in HOMES:
        try:
            return print(sync(home, told.folder, known))
        except (Stop, OSError, ValueError, KeyError, TypeError) as e:
            wrong.append(f"{home}：{e}")
    sys.exit("没有同步，镜像保持原样。\n" + "\n".join(wrong))


if __name__ == "__main__":
    main()
