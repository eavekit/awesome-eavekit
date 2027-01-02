"""两边都用的：读收录的仓库，查一份做好的来源对不对。只用 Python 自带的库和 cryptography，签名的那一步不装别的。"""

import base64
import hashlib
import json
import re
import tomllib
import zipfile
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any
from urllib.parse import quote

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

ROOT = Path(__file__).parent.parent
DAY, DAYS = 86400, 90
USER = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}")  # GitHub 用户名
TONGUE = re.compile(r"[a-z]{2,3}(-[A-Z][a-z]{3})?(-[A-Z]{2})?")  # 语言代码，例如 zh-CN、en
LOCALE = re.compile(r"[^/]+/locales/([^/]+)\.json")
SOURCE = "zh-CN"  # 插件都有中文，别的语言看安装包里的文字
PLAIN = {"index.json", "index.sig", "releases.json", "index.html", ".nojekyll"}


class Stop(Exception):
    """有一处不对，这次什么都不发，网上的还是原来那份。"""


def words(file: Path = ROOT / "words.toml") -> dict[str, dict[str, Any]]:
    """每个插件的 {语言: {title, about, keywords}}，zh-CN 只有关键词。"""
    got = tomllib.loads(file.read_text("utf-8"))
    for name, x in got.items():
        for tongue, told in x.items():
            want = {"keywords"} if tongue == "zh-CN" else {"title", "about", "keywords"}
            if not TONGUE.fullmatch(tongue) or set(told) != want or not _fine(told):
                raise Stop(f"words.toml 里 {name} 的 {tongue} 写得不对，格式见文件开头")
        if not {"zh-CN", "en"} <= set(x):
            raise Stop(f"words.toml 里 {name} 缺少 zh-CN 或 en")
    return got


def _fine(told: Mapping[str, Any]) -> bool:
    def text(x: Any, most: int) -> bool:
        return isinstance(x, str) and 0 < len(x) <= most and x == " ".join(x.split()) and x.isprintable()

    more = told["keywords"]
    return (isinstance(more, list) and 0 < len(more) <= 30 and all(text(x, 40) for x in more) and len({x.casefold() for x in more}) == len(more)
            and text(told.get("title", "x"), 40) and text(told.get("about", "x"), 200))


def tags(file: Path = ROOT / "tags.toml") -> dict[str, dict[str, str]]:
    """功能标签，{中文: {语言: 名称}}。"""
    got = tomllib.loads(file.read_text("utf-8"))
    for tag, x in got.items():
        names = all(TONGUE.fullmatch(k) and isinstance(v, str) and 0 < len(v) <= 20 for k, v in x.items())
        if not 0 < len(tag) <= 12 or "en" not in x or not names:
            raise Stop(f"tags.toml 里 {tag} 写得不对，格式见文件开头")
    return got


def plugins(file: Path = ROOT / "plugins.toml", told: Path = ROOT / "words.toml") -> dict[str, dict[str, Any]]:
    """收录的仓库，加上 words.toml 里的其他语言，键名是 i18n。"""
    got, known = tomllib.loads(file.read_text("utf-8")), tags()
    for name, x in got.items():
        want = "eavekit/eavekit" if name == "eavekit" else f"eavekit/eavekit-plugin-{name.replace('_', '-')}"
        fine = re.fullmatch(r"[a-z][a-z0-9_]*", name) and x.get("repo") == want and isinstance(x.get("id"), int)
        if not fine or not people(x.get("authors")) or set(x) - {"repo", "id", "authors", "tags", "withdrawn", "waiting", "title"} or ("waiting" in x) != ("title" in x):
            raise Stop(f"plugins.toml 里 {name} 写得不对，仓库应为 {want}")
        mine = x.get("tags", [])
        if not isinstance(mine, list) or not all(isinstance(k, str) and k in known for k in mine) or len(set(mine)) != len(mine) or len(mine) > 8:
            raise Stop(f"plugins.toml 里 {name} 的 tags 只能写 tags.toml 里有的，不能重复，最多 8 个")
    if odd := set(more := words(told)) ^ set(got):
        raise Stop(f"plugins.toml 和 words.toml 里的插件不一样：{'、'.join(sorted(odd))}")
    return {name: x | {"i18n": more[name], "tags": x.get("tags", [])} for name, x in got.items()}


TEXTS, LINES = ("repo", "title", "about", "license", "version", "commit", "wheel"), ("permissions", "data", "network")


def submitted(listed: Mapping[str, Any], file: Path = ROOT / "submitted.toml") -> dict[str, dict[str, Any]]:
    """登记的其他人的插件，见 docs/submit.md。只查写法，打包和签名都不读它。"""
    got = tomllib.loads(file.read_text("utf-8"))
    for name, x in got.items():
        fine = re.fullmatch(r"[a-z][a-z0-9_]*", name) and set(x) - {"web"} == {*TEXTS, *LINES, "id", "authors"} and isinstance(x["id"], int) and people(x["authors"])
        fine = fine and all(isinstance(x[k], str) and x[k].strip() for k in TEXTS) and all(isinstance(x[k], list) and all(isinstance(v, str) for v in x[k]) for k in LINES)
        fine = fine and re.fullmatch(r"[\w.-]+/[\w.-]+", x["repo"], re.A) and re.fullmatch(r"\d+\.\d+\.\d+", x["version"], re.A) and re.fullmatch(r"[0-9a-f]{40}", x["commit"])
        if not fine or not all(re.fullmatch(r"[0-9a-f]{64}", x[k]) for k in ("wheel", "web") if k in x):
            raise Stop(f"submitted.toml 里 {name} 写得不对，格式见文件开头")
        if name in listed or x["repo"].lower().startswith("eavekit/"):
            raise Stop(f"submitted.toml 里 {name} 的名字或仓库和已有的重复")
    return got


def people(authors: Any) -> bool:
    """至少一个，都是 GitHub 用户名，不重复。"""
    return isinstance(authors, list) and all(isinstance(x, str) and USER.fullmatch(x) for x in authors) and 0 < len(set(map(str.lower, authors))) == len(authors)


def credit(x: Mapping[str, Any]) -> dict[str, Any]:
    """写进清单的作者、源码地址、其他语言和功能标签，只照这个仓库里的文件，不看插件包里写的。"""
    return {"authors": x["authors"], "repository": f"https://github.com/{x['repo']}", "i18n": x["i18n"], "tags": x["tags"]}


def libraries(file: Path = ROOT / "libraries.toml") -> dict[str, dict[str, Any]]:
    """不在公开软件源上的共用包。"""
    got = tomllib.loads(file.read_text("utf-8"))
    for name, x in got.items():
        fine = re.fullmatch(r"[a-z][a-z0-9]*", name) and set(x) == {"repo", "id", "file"} and isinstance(x["id"], int) and re.fullmatch(r"eavekit/[\w.-]+", x["repo"], re.A)
        if not fine or not re.fullmatch(rf"{name}-\{{version\}}\+[a-z]+-py3-none-any\.whl", x["file"]):
            raise Stop(f"libraries.toml 里 {name} 写得不对，格式见文件开头")
    return got


def spoken(*halves: Mapping[str, bytes]) -> list[str]:
    """界面支持哪些语言，中文在最前。halves 是后端和前端各自的 {路径: 内容}，路径写成 包名/locales/en.json。

    两边都有这种语言，而且中文有的每一条它都有，才算支持。文件是空的 {} 表示这一边没有文字。没有语言文件的只有中文。"""
    both = []
    for files in halves:
        keys = {}
        for path, data in files.items():
            if got := LOCALE.fullmatch(path):
                try:
                    told = json.loads(data)
                except (ValueError, RecursionError):
                    continue
                if TONGUE.fullmatch(got[1]) and isinstance(told, dict):
                    keys[got[1]] = {k for k, v in told.items() if isinstance(v, str) and v.strip()}
        both.append({t for t, have in keys.items() if SOURCE in keys and keys[SOURCE] <= have})
    return [SOURCE, *sorted(set.intersection(*both) - {SOURCE})]


def spoken_in(pack: Path) -> list[str]:
    """插件包里能看到的语言。有的插件包里没有前端，所以登记的可以比这个少，不能多。"""
    with zipfile.ZipFile(pack) as z:
        mine = [n for n in z.namelist() if "/locales/" in n]
        back = {n.removeprefix("py/"): z.read(n) for n in mine if n.startswith("py/")}
        return spoken(back, *([{n: z.read(n) for n in mine if n.startswith("web/")}] if any(n.startswith("web/") for n in z.namelist()) else []))


def pictures(name: str, version: str) -> dict[str, bytes]:
    """shots/名字-版本/ 里换上的截图，{清单里的名字: 内容}，按文件名排。没有换的是空的。"""
    out = {}
    for file in sorted((ROOT / "shots" / f"{name}-{version}").glob("*")):
        data = file.read_bytes()
        if not re.fullmatch(r"[1-4]\.webp", file.name) or len(data) > 400_000 or not re.match(rb"RIFF....WEBP", data, re.S):
            raise Stop(f"shots/{name}-{version}/{file.name} 不能用：只收 1.webp 到 4.webp，每张不超过 400 KB")
        out[f"{hashlib.sha256(data).hexdigest()}.webp"] = data
    return out


def pictures_in(pack: Path) -> set[str]:
    """插件包自带的截图，写成清单里的名字。"""
    with zipfile.ZipFile(pack) as z:
        return {f"{hashlib.sha256(z.read(n)).hexdigest()}.{n.rpartition('.')[2]}" for n in z.namelist() if re.fullmatch(r"py/[^/]+/shots/[^/]+", n)}


def order(version: str) -> tuple[int, ...]:
    return tuple(map(int, version.split(".")))


def names(name: str, version: str) -> dict[str, str]:
    """这一版应有的两个安装包。"""
    wheel, web = ("eavekit", "eavekit-web") if name == "eavekit" else (f"eavekit_{name}", f"eavekit-{name.replace('_', '-')}-web")
    return {"wheel": f"{wheel}-{version}+eave-py3-none-any.whl", "web": f"{web}-{version}.tgz"}


def packages(repo: str, version: str, files: Mapping[str, str], sha: Mapping[str, str]) -> dict[str, dict[str, str]]:
    """GitHub 发布里的安装包从哪里下、哈希是多少。文件名里的 + 在网址里写成 %2B。"""
    return {k: {"file": f, "url": f"https://github.com/{repo}/releases/download/v{version}/{quote(f)}", "sha256": sha[k]} for k, f in files.items()}


def install(name: str, last: Mapping[str, Mapping[str, Any]], libs: Mapping[str, Mapping[str, Any]]) -> dict[str, str] | None:
    """装最新版的命令，必须一起装的都带上。last 是每个插件最新的那行。要用的插件不在清单里，就没有命令。

    框架和共用包不在公开软件源上，少写一个，pip 就会去装同名的别的包。"""
    by = {r["project"]: n for n, r in last.items()}
    need: list[str] = []

    def add(one: str) -> bool:
        if one not in need:
            for x in last[one]["depends"]:
                if (other := by.get(x.partition(" ")[0])) is None or not add(other):
                    return False
            need.append(one)
        return True

    if not all(map(add, dict.fromkeys(("eavekit", name)))):
        return None
    used = {re.match(r"[\w.-]+", x)[0] for n in need for x in last[n]["requires"]}  # type: ignore[index]
    both = [last["eavekit"], *(x for n, x in libs.items() if n in used), *(last[n] for n in need if n != "eavekit")]
    wheels = [x["packages"]["wheel"] for x in both]
    pip = " ".join(f'"{w["file"].partition("-")[0].replace("_", "-")} @ {w["url"]}#sha256={w["sha256"]}"' for w in wheels)
    webs = [last[n]["packages"]["web"] for n in dict.fromkeys(("eavekit", name))]
    sums = " ".join(f"'{w['sha256']}  {w['file']}'" for w in webs)
    get, put = " ".join(w["url"] for w in webs), " ".join(f"./{w['file']}" for w in webs)
    return {"pip": f"pip install {pip}", "npm": f"curl -fL --remote-name-all {get} && printf '%s\\n' {sums} | sha256sum -c && npm install {put}"}


def downloads(rows: Sequence[dict[str, Any]], known: Mapping[str, Any], listed: Mapping[str, Mapping[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """每一行加上 packages 和 languages，最新的一行加上 install；还有共用包那一段。known 是 releases.json。"""
    libs = {}
    for name, x in libraries().items():
        have = known["libraries"][name]["versions"]
        files = {"wheel": x["file"].format(version=(version := max(have, key=order)))}
        libs[name] = {"version": version, "repository": f"https://github.com/{x['repo']}", "packages": packages(x["repo"], version, files, have[version])}
    out = []
    for r in rows:
        sha = known["plugins"][r["name"]]["versions"].get(r["version"])
        if not sha:
            raise Stop(f"{r['name']} {r['version']} 没有记下安装包的哈希")
        if "languages" not in sha:
            raise Stop(f"{r['name']} {r['version']} 没有记下支持的语言")
        out.append(r | {"languages": sha["languages"], "packages": packages(listed[r["name"]]["repo"], r["version"], names(r["name"], r["version"]), sha)})
    last: dict[str, dict[str, Any]] = {}
    for r in sorted(out, key=lambda r: order(r["version"])):
        last[r["name"]] = r
    for name, r in last.items():
        if "eavekit" in last and (how := install(name, last, libs)):
            r["install"] = how
    return out, libs


def keys(file: Path = ROOT / "keys.txt") -> list[str]:
    return [x for line in file.read_text("utf-8").splitlines() if (x := line.partition("#")[0].strip())]


def signer(folder: Path, known: Sequence[str]) -> str:
    """清单是哪一把签的，都不是就停下。"""
    body, sign = (folder / "index.json").read_bytes(), base64.b64decode((folder / "index.sig").read_bytes())
    for key in known:
        try:
            Ed25519PublicKey.from_public_bytes(base64.b64decode(key)).verify(sign, body)
            return key
        except InvalidSignature:
            pass
    raise Stop("清单的签名不是 keys.txt 里任何一把签的")


def index(folder: Path) -> dict[str, Any]:
    """还没有清单的，当成第 0 份。"""
    file = folder / "index.json"
    return json.loads(file.read_text("utf-8")) if file.is_file() else {"serial": 0, "until": 0, "plugins": []}


def ledger(folder: Path) -> dict[str, Any]:
    """发过的安装包的哈希，releases.json。"""
    file = folder / "releases.json"
    return json.loads(file.read_text("utf-8")) if file.is_file() else {"plugins": {}}


def check(new: Path, old: Path, listed: Mapping[str, Mapping[str, Any]], now: float) -> None:
    """签名以前再查一遍，不信打包的那一步：序号只加一，发过的不变也不少，每个插件都归它自己的仓库，文件和哈希一致，没有多出来的文件。"""
    was, got = index(old), index(new)
    if got["serial"] != was["serial"] + 1:
        raise Stop(f"序号应为 {was['serial'] + 1}，实际为 {got['serial']}")
    if not now + (DAYS - 1) * DAY < got["until"] <= now + DAYS * DAY + 60:
        raise Stop("有效期不是 90 天")
    rows = {(r["name"], r["version"]): r for r in got["plugins"]}
    if len(rows) != len(got["plugins"]):
        raise Stop("同一个版本列了两次")
    gone = {(name, v) for name, x in listed.items() for v in x.get("withdrawn", ())}
    for r in was["plugins"]:
        which = r["name"], r["version"]
        if which not in gone and r["name"] in listed and rows.get(which, {}).get("sha256") != r["sha256"]:
            raise Stop(f"{r['name']} {r['version']} 已经发布过，内容变了或不见了")
    if got.get("tag_names") != tags():
        raise Stop("清单里的标签表和 tags.toml 不一样")
    fine = set(PLAIN)
    for which, r in rows.items():
        if r["name"] not in listed or r["project"] != listed[r["name"]]["repo"] or which in gone:
            raise Stop(f"{r['name']} {r['version']} 不该在清单里，它写的项目是 {r['project']}")
        if {k: r.get(k) for k in ("authors", "repository", "i18n", "tags")} != credit(listed[r["name"]]):
            raise Stop(f"{r['name']} {r['version']} 的作者、源码地址、其他语言或标签和 plugins.toml、words.toml 不一样")
        if r["file"] != f"{r['name']}-{r['version']}.eave" or hashlib.sha256((new / r["file"]).read_bytes()).hexdigest() != r["sha256"]:
            raise Stop(f"{r['file']} 和清单里的哈希不一致")
        mine, most = r.get("languages"), spoken_in(new / r["file"])
        if not isinstance(mine, list) or SOURCE not in mine or mine != [x for x in most if x in mine]:
            raise Stop(f"{r['name']} {r['version']} 写的语言和插件包里的不一样")
        if (swap := list(pictures(r["name"], r["version"]))) and r["shots"] != swap or not swap and not set(r["shots"]) <= pictures_in(new / r["file"]):
            raise Stop(f"{r['name']} {r['version']} 的截图和插件包、shots 里的都不一样")
        if any(hashlib.sha256((new / "shots" / x).read_bytes()).hexdigest() != x[:64] for x in r["shots"]):
            raise Stop(f"{r['name']} {r['version']} 的截图文件和清单里的哈希不一致")
        fine |= {r["file"], *(f"shots/{x}" for x in r["shots"])}
    had, known = ledger(old), ledger(new)
    for part in ("plugins", "libraries"):
        now = known.get(part, {})
        for name, x in had.get(part, {}).items():
            if name in now and any(now[name]["versions"].get(v, {}).get(k) != sha.get(k) for v, sha in x["versions"].items() for k in ("wheel", "web")):
                raise Stop(f"{name} 以前记下的安装包哈希变了")
            if name in now and any("languages" in sha and now[name]["versions"][v].get("languages") != sha["languages"] for v, sha in x["versions"].items()):
                raise Stop(f"{name} 以前记下的语言变了")
    bare = [{k: v for k, v in r.items() if k not in ("languages", "packages", "install")} for r in got["plugins"]]
    if (got["plugins"], got.get("libraries")) != downloads(bare, known, listed):
        raise Stop("下载地址、安装命令或语言和记下的对不上")
    if odd := sorted({f.relative_to(new).as_posix() for f in new.rglob("*") if f.is_file()} - fine):
        raise Stop(f"多出了文件：{'、'.join(odd)}")
