"""照清单里的安装命令，在全新的环境里真的装一遍。自动检查用，不碰签名。

python tools/try_install.py 有 index.json 的文件夹 [插件名...]    不写插件名就每个都试
"""

import os
import re
import subprocess
import sys
import tempfile
import venv
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import common

LOAD = """
from importlib.metadata import distributions, entry_points
print("；".join(sorted(x.load().name for x in entry_points(group="eavekit.plugins"))))
for d in distributions():
    if d.name.startswith(("eavekit", "sunlatch")) and "+" not in d.version:
        raise SystemExit(f"{d.name} {d.version} 不是从发布页装的")
"""


def run(command: str | list[str], folder: Path, path: Path | None = None) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PATH": f"{path}{os.pathsep}{os.environ['PATH']}"} if path else None
    line = ["bash", "-euo", "pipefail", "-c", command] if isinstance(command, str) else command
    return subprocess.run(line, cwd=folder, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)


def fresh(folder: Path) -> Path:
    venv.create(folder / "venv", with_pip=True)
    return folder / "venv" / ("Scripts" if os.name == "nt" else "bin")


def one(name: str, how: dict[str, str]) -> str:
    """返回哪里不对，空的就是好。"""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as at:
        folder = Path(at)
        there = fresh(folder)
        steps = {"pip": how["pip"], "加载插件": [str(there / "python"), "-c", LOAD], "pip check": "pip check", "npm": f"npm init -y >/dev/null && {how['npm']}", "npm ls": "npm ls"}
        for step, command in steps.items():
            got = run(command, folder, there)
            if got.returncode:
                return f"{name} 的 {step} 没有成：{(got.stdout + got.stderr)[-1500:]}"
    return ""


def wrong(how: dict[str, str]) -> str:
    """改掉校验码，两条命令都要停下，什么都不装。"""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as at:
        folder = Path(at)
        there = fresh(folder)
        for command in (re.sub(r"(#sha256=)\w{8}", r"\g<1>00000000", how["pip"]), re.sub(r"'\w{8}", "'00000000", how["npm"])):
            if not run(command, folder, there).returncode:
                return "校验码不对也装上了"
        return "校验码不对时仍然装了前端" if (folder / "node_modules").exists() else ""


def main() -> None:
    rows = {r["name"]: r["install"] for r in common.index(Path(sys.argv[1]))["plugins"] if "install" in r}
    names = sys.argv[2:] or list(rows)
    with ThreadPoolExecutor(4) as pool:
        bad = [x for x in [*pool.map(lambda n: one(n, rows[n]), names), wrong(rows[names[0]])] if x]
    if bad:
        sys.exit("\n\n".join(bad))
    print(f"{len(names)} 个都按命令装好了：{'、'.join(names)}。校验码不对时不会安装")


if __name__ == "__main__":
    main()
