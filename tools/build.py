"""看收录的仓库有没有新的正式发布，核对、打包、列清单，写进 out/。不签名，也碰不到私钥。

python tools/build.py 现在网上的那份 out/            有变化或快到期才写新的清单
python tools/build.py 现在网上的那份 out/ --again    没有变化也写一份，换密钥时用

out/site 是新的来源，没有变化就没有这个文件夹；out/README.md 和 README.en.md 是插件目录。有一处不对就全部停下。
"""

import hashlib
import json
import re
import shutil
import subprocess
import sys
import tarfile
import time
import zipfile
from collections.abc import Callable, Collection, Mapping
from concurrent.futures import ThreadPoolExecutor
from email.parser import Parser
from pathlib import Path
from typing import Any

import common
from common import DAY, DAYS, ROOT, Stop, names, order
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from eavekit_manager.bundle import Refused, framework_want, pack, publish

AGAIN = 60 * DAY  # 有效期不到这么久就重签，正好一个月一次
MOST = 50 * 1024 * 1024
# 两份插件目录各自的说法。waiting 的原因只有中文，英文那份不写原因
WORDS: dict[str, dict[str, Any]] = {
    "zh-CN": {"file": "README.in.md", "and": "、", "back": "后端", "front": "前端", "any": "不限", "wait": "{title}暂未加入官方更新源：{why}。",
              "tongues": {"zh-CN": "简体中文", "en": "English"}},
    "en": {"file": "README.en.in.md", "and": ", ", "back": "Backend", "front": "Frontend", "any": "any", "wait": "{title} isn't in the official source yet.",
           "tongues": {"zh-CN": "Simplified Chinese", "en": "English"}},
}
VERSION = re.compile(r"v(\d{1,6}\.\d{1,6}\.\d{1,6})")


class Missing(Stop):
    """GitHub 说没有。"""


def gh(path: str, accept: str = "application/vnd.github+json") -> bytes:
    for wait in (1, 3, 8, 0):
        got = subprocess.run(["gh", "api", path, "-H", f"Accept: {accept}"], capture_output=True)
        if got.returncode == 0:
            return got.stdout
        if b"HTTP 404" in got.stderr:
            raise Missing(f"没有 {path}")
        time.sleep(wait)
    raise Stop(f"没有取到 {path}：{got.stderr.decode('utf-8', 'replace').strip()}")


def prints(name: str, release: Mapping[str, Any]) -> tuple[str, dict[str, str], dict[str, Mapping[str, Any]]]:
    """一个发布的版本、两个包的 SHA-256 和全部文件。哈希是 GitHub 自己算的。"""
    version = VERSION.fullmatch(release["tag_name"])[1]  # type: ignore[index]
    files = {a["name"]: a for a in release["assets"]}
    want = names(name, version)
    if set(files) != {*want.values(), "SHA256SUMS"}:
        raise Stop(f"{name} {version} 的发布里应有两个安装包和 SHA256SUMS，实际是 {'、'.join(sorted(files)) or '空的'}")
    out = {}
    for kind, file in want.items():
        got = re.fullmatch(r"sha256:([0-9a-f]{64})", files[file].get("digest") or "")
        if not got or files[file]["size"] > MOST:
            raise Stop(f"{name} {version} 的 {file} 没有 SHA-256，或者太大")
        out[kind] = got[1]
    return version, out, files


def look(name: str, x: Mapping[str, Any], known: Mapping[str, Mapping[str, str]], packed: Collection[str], folder: Path, ask: Callable[..., bytes] = gh) -> dict[str, Any]:
    """一个仓库：发过的版本有没有被换掉，有没有新的。有就取下来打成插件包放进 folder。返回要新记下的 {版本: 哈希和语言}。

    known 是记过哈希的，packed 是已经在清单里的。写了 waiting 的只进目录，不打包。"""
    repo = x["repo"]
    home = json.loads(ask(f"repos/{repo}"))
    if (home["id"], home["full_name"]) != (x["id"], repo) or home["private"]:
        raise Stop(f"{repo} 不是登记的那个公开仓库")
    formal = [r for r in json.loads(ask(f"repos/{repo}/releases?per_page=100")) if not r["draft"] and not r["prerelease"] and VERSION.fullmatch(r["tag_name"])]
    for r in formal:
        if (v := r["tag_name"][1:]) in known:
            if (now := prints(name, r)[1]) != {k: known[v][k] for k in now}:
                raise Stop(f"{name} {v} 发布后文件被换过")
    formal = [r for r in formal if r["tag_name"][1:] not in x.get("withdrawn", ())]
    if not formal:
        raise Stop(f"{repo} 没有正式发布")
    last = max(formal, key=lambda r: order(r["tag_name"][1:]))
    version, sha, files = prints(name, last)
    have = {*(known if "waiting" in x else packed)} - {*x.get("withdrawn", ())}
    if version in have or have and order(version) < max(map(order, have)):
        return {}
    told = {file.lstrip("*"): s for s, file in (line.split() for line in _take(repo, files["SHA256SUMS"], ask).decode().splitlines())}
    got = {}
    for kind, file in names(name, version).items():
        got[kind] = folder / file
        got[kind].write_bytes(data := _take(repo, files[file], ask))
        if not hashlib.sha256(data).hexdigest() == sha[kind] == told.get(file):
            raise Stop(f"{name} {version} 的 {file} 和 SHA256SUMS 不一致")
    mine = {**sha, "at": last["published_at"], "languages": languages(name, got)}
    if "waiting" in x:
        with zipfile.ZipFile(got["wheel"]) as z:
            told = Parser().parsestr(z.read(next(n for n in z.namelist() if n.endswith(".dist-info/METADATA"))).decode("utf-8"))
        return {version: {**mine, "about": told["Summary"] or "", "requires": told.get_all("Requires-Dist") or []}}
    log = folder / "CHANGELOG.md"
    try:
        log.write_bytes(ask(f"repos/{repo}/contents/CHANGELOG.md?ref=v{version}", "application/vnd.github.raw"))
    except Missing:  # 早先的写在说明的「升级记录」里，说明在安装包里有
        log = None
    file, data = pack(got["wheel"], None if name == "eavekit" else got["web"], log)
    if file != f"{name}-{version}.eave":
        raise Stop(f"{repo} 发的其实是 {file}")
    (folder / file).write_bytes(data)
    return {version: mine}


def languages(name: str, got: Mapping[str, Path]) -> list[str]:
    """两个安装包都支持的语言。框架的文字都在后端。"""
    with zipfile.ZipFile(got["wheel"]) as z:
        back = {n: z.read(n) for n in z.namelist() if "/locales/" in n}
    if name == "eavekit":
        return common.spoken(back)
    with tarfile.open(got["web"]) as t:
        return common.spoken(back, {m.name: t.extractfile(m).read() for m in t.getmembers() if m.isfile() and "/locales/" in m.name})  # type: ignore[union-attr]


def library(name: str, x: Mapping[str, Any], known: Mapping[str, Mapping[str, str]], ask: Callable[..., bytes] = gh) -> dict[str, Any]:
    """一个共用包：发过的有没有被换掉，有没有新的。只记哈希，不下载。返回要新记下的 {版本: 哈希}。"""
    home = json.loads(ask(f"repos/{x['repo']}"))
    if (home["id"], home["full_name"]) != (x["id"], x["repo"]) or home["private"]:
        raise Stop(f"{x['repo']} 不是登记的那个公开仓库")
    have = {}
    for r in json.loads(ask(f"repos/{x['repo']}/releases?per_page=100")):
        if not r["draft"] and not r["prerelease"] and (v := VERSION.fullmatch(r["tag_name"])):
            files = {a["name"]: a.get("digest") or "" for a in r["assets"]}
            if sha := re.fullmatch(r"sha256:([0-9a-f]{64})", files.get(x["file"].format(version=v[1]), "")):
                have[v[1]] = {"wheel": sha[1], "at": r["published_at"]}
    if not have:
        raise Stop(f"{x['repo']} 没有正式发布")
    if any(v in have and have[v]["wheel"] != sha["wheel"] for v, sha in known.items()):
        raise Stop(f"{name} 发布后文件被换过")
    last = max(have, key=order)
    return {} if any(order(v) >= order(last) for v in known) else {last: have[last]}


def _take(repo: str, asset: Mapping[str, Any], ask: Callable[..., bytes]) -> bytes:
    return ask(f"repos/{repo}/releases/assets/{asset['id']}", "application/octet-stream")


def build(old: Path, out: Path, listed: Mapping[str, Mapping[str, Any]], ask: Callable[..., bytes] = gh, again: bool = False) -> list[str]:
    """返回新收的。again 是没有变化也写一份。"""
    known, kept = common.ledger(old)["plugins"], common.ledger(old).get("libraries", {})
    was, site = common.index(old), out / "site"
    packed: dict[str, set[str]] = {}
    for r in was["plugins"]:
        packed.setdefault(r["name"], set()).add(r["version"])
    for r in was["plugins"]:  # 早先收的没有记语言，从插件包里补
        if "languages" not in (had := known.get(r["name"], {}).get("versions", {}).get(r["version"], {"languages": []})):
            had["languages"] = common.spoken_in(old / r["file"])
    shutil.rmtree(out, ignore_errors=True)
    (work := out / "work").mkdir(parents=True)

    def one(name: str) -> dict[str, Any]:
        (at := work / name).mkdir()
        try:
            return look(name, listed[name], known.get(name, {}).get("versions", {}), packed.get(name, set()), at, ask)
        except Refused as e:
            raise Stop(f"{listed[name]['repo']}：{e}") from e

    with ThreadPoolExecutor(6) as pool:
        fresh = dict(zip(listed, pool.map(one, listed), strict=True))
    shared = {n: {"repo": x["repo"], "versions": {**(had := kept.get(n, {}).get("versions", {})), **library(n, x, had, ask)}} for n, x in common.libraries().items()}
    told = shared != kept or any(not {"packages", "languages"} <= set(r) for r in was["plugins"])  # 共用包有新的，或者以前的清单还没有下载地址、语言
    gone = {f"{n}-{v}.eave" for n, x in listed.items() for v in x.get("withdrawn", ())}
    stale = [r["file"] for r in was["plugins"] if r["file"] in gone or r["name"] not in listed]
    told = told or any({k: r.get(k) for k in common.credit(x)} != common.credit(x) for r in was["plugins"] if (x := listed.get(r["name"])))  # 作者、其他语言或标签改过
    told = told or any((swap := list(common.pictures(r["name"], r["version"]))) and r["shots"] != swap for r in was["plugins"])  # 换了截图
    told = told or bool(was["serial"]) and was.get("tag_names") != common.tags()
    if again or any(fresh.values()) or stale or told or was["until"] < time.time() + AGAIN:
        site.mkdir()
        for r in was["plugins"]:
            if r["file"] not in stale:
                shutil.copy(old / r["file"], site)
        for name, new in fresh.items():
            for v in () if "waiting" in listed[name] else new:
                shutil.copy(work / name / f"{name}-{v}.eave", site)
        if was["serial"]:
            shutil.copy(old / "index.json", site)
        publish(site, Ed25519PrivateKey.generate(), DAYS)  # 只借它列清单，签名扔掉，真的在 sign.py 里签
        (site / "index.sig").unlink()
        got = common.index(site)
        for r in got["plugins"]:
            for shot, data in (swap := common.pictures(r["name"], r["version"])).items():
                (site / "shots").mkdir(exist_ok=True)
                (site / "shots" / shot).write_bytes(data)
            r["shots"] = list(swap) or r["shots"]
        used = {x for r in got["plugins"] for x in r["shots"]}
        for file in (site / "shots").glob("*"):
            if file.name not in used:
                file.unlink()
        known = {n: {"repo": x["repo"], "versions": {**known.get(n, {}).get("versions", {}), **fresh[n]}} for n, x in listed.items()}
        rows, libs = common.downloads([r | common.credit(listed[r["name"]]) for r in got["plugins"]], book := {"format": 1, "plugins": known, "libraries": shared}, listed)
        (site / "index.json").write_bytes(json.dumps({**got, "tag_names": common.tags(), "libraries": libs, "plugins": rows}, ensure_ascii=False, indent=1).encode())
        body = json.dumps(book, ensure_ascii=False, indent=1) + "\n"
        (site / "releases.json").write_text(body, "utf-8", newline="\n")
        (site / ".nojekyll").touch()
        (site / "index.html").write_text((ROOT / "tools/index.html").read_text("utf-8"), "utf-8", newline="\n")
    shutil.rmtree(work)
    now = common.index(site if site.is_dir() else old)
    for lang, file in (("zh-CN", "README.md"), ("en", "README.en.md")):
        (out / file).write_text(readme(now, listed, known, lang), "utf-8", newline="\n")
    return [f"{n} {v}" for n, new in fresh.items() for v in new]


def readme(got: Mapping[str, Any], listed: Mapping[str, Mapping[str, Any]], known: Mapping[str, Mapping[str, Any]], lang: str = common.SOURCE) -> str:
    """插件目录，说明文字在 tools/README.in.md 和 README.en.in.md。英文的名称、说明取自 words.toml，标签取自 tags.toml。"""
    say, marks = WORDS[lang], common.tags()

    def row(name: str) -> str:
        x = listed[name]
        mine = x["i18n"].get(lang, {})
        if "waiting" in x:
            version = max(known[name]["versions"], key=order)
            r = {**known[name]["versions"][version], "title": x["title"], "version": version}
        else:
            r = max((r for r in got["plugins"] if r["name"] == name), key=lambda r: order(r["version"]))
        repo = x["repo"]
        title = mine.get("title", r["title"]) + (" \\*" if "waiting" in x else "")
        need = framework_want(r).partition(" ")[2].replace(",", " ") or say["any"]
        text = re.sub(r"([|\\`*_<>\[\]])", r"\\\1", " ".join(mine.get("about", r["about"]).split()))
        if x["tags"]:
            text += f"<br><sub>{' · '.join(marks[k].get(lang, k) for k in x['tags'])}</sub>"
        pic = "manager" if name == "eavekit" else name
        image = f'<img src="https://raw.githubusercontent.com/eavekit/eavekit/main/docs/icons/{pic}-tile.svg" width="32" alt="">' if name != "eavekit" else ""
        need = "" if name == "eavekit" else f" `{need}` |"
        who = say["and"].join(f"[{a}](https://github.com/{a})" for a in x["authors"])
        home = f"{who} · [{repo}](https://github.com/{repo})"
        files = r.get("packages") or common.packages(repo, r["version"], names(name, r["version"]), known[name]["versions"][r["version"]])
        home += f" | {say['and'].join(say['tongues'].get(k, k) for k in r.get('languages', ()))}"
        home += f" | [{say['back']}]({files['wheel']['url']}) · [{say['front']}]({files['web']['url']})"
        return f"| {image} | [{title}](https://github.com/{repo}) | {text} | {home} | [{r['version']}](https://github.com/{repo}/releases/tag/v{r['version']}) |{need}"

    day = time.strftime("%Y-%m-%d", time.gmtime(got["until"] + 8 * 3600))
    wait = "".join(f"\n\\* {say['wait'].format(title=x['i18n'].get(lang, {}).get('title', x['title']), why=x['waiting'])}\n" for x in listed.values() if "waiting" in x)
    fill = {"WAITING": wait, "PLUGINS": "\n".join(row(n) for n in listed if n != "eavekit"), "MANY": str(len(listed) - 1),
            "FRAMEWORK": row("eavekit").removeprefix("|  "), "SERIAL": str(got["serial"]), "UNTIL": day}
    return re.sub(r"\{\{([A-Z]+)\}\}", lambda m: fill[m[1]], (ROOT / "tools" / say["file"]).read_text("utf-8"))


def main() -> None:
    old, out = map(Path, sys.argv[1:3])
    try:
        new = build(old, out, common.plugins(), again=sys.argv[3:] == ["--again"])
    except (Stop, Refused) as e:
        sys.exit(f"已停止，没有更新：{e}")
    print(f"新收录：{'、'.join(new) or '没有'}。{'已写好新的清单，等待签名' if (out / 'site').is_dir() else '清单不用更新'}")


if __name__ == "__main__":
    main()
