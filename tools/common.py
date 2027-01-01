"""两边都用的：读收录的仓库，查一份做好的来源对不对。只用 Python 自带的库和 cryptography，签名的那一步不装别的。"""

import base64
import hashlib
import json
import re
import tomllib
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

ROOT = Path(__file__).parent.parent
DAY, DAYS = 86400, 90
USER = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}")  # GitHub 用户名
TONGUE = re.compile(r"[a-z]{2,3}(-[A-Z][a-z]{3})?(-[A-Z]{2})?")  # 语言代码，例如 zh-CN、en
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
        fine |= {r["file"], *(f"shots/{x}" for x in r["shots"])}
    if odd := sorted({f.relative_to(new).as_posix() for f in new.rglob("*") if f.is_file()} - fine):
        raise Stop(f"多出了文件：{'、'.join(odd)}")
