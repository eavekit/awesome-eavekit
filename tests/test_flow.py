"""从取发布到签名走一遍，GitHub 换成一张表。钥匙都是测试时现做的。"""

import base64
import hashlib
import io
import json
import re
import shutil
import tarfile
import time
import zipfile

import build
import common
import jsonschema
import pytest
import sign
import yaml
from common import DAY, Stop
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from eavekit_manager.bundle import Source, read_index

CODE = '''from eavekit import Plugin


class One(Plugin):
    name = "{name}"
    title = "{name}"
    version = "{version}"
    protocol = "0.1"
    project = "{project}"
'''

REAL = common.plugins
SHARED = common.libraries()["sunlatch"]


class Hub:
    """假的 GitHub。"""

    def __init__(self):
        self.files, self.home, self.releases = {}, {}, {}
        self.home[SHARED["repo"]] = {"id": SHARED["id"], "full_name": SHARED["repo"], "private": False}
        self.library("1.0.0")

    def library(self, version, data=b"x"):
        files = [self.asset(SHARED["file"].format(version=version), data)]
        self.releases.setdefault(SHARED["repo"], []).insert(0, {"tag_name": f"v{version}", "draft": False, "prerelease": False, "published_at": "2027", "assets": files})

    def add(self, name, version, project="", called="", back=None, front=None, shots=(), **more):
        """back 和 front 是两个安装包里的语言文件，{语言: {键: 文字}}。"""
        repo = f"eavekit/eavekit-plugin-{name}"
        self.home.setdefault(repo, {"id": len(name), "full_name": repo, "private": False})
        put, web = io.BytesIO(), io.BytesIO()
        with zipfile.ZipFile(put, "w") as z:
            info = f"eavekit_{name}-{version}+eave.dist-info"
            z.writestr(f"eavekit_{name}/__init__.py", CODE.format(name=called or name, version=version, project=project or repo))
            z.writestr(f"{info}/entry_points.txt", f"[eavekit.plugins]\n{called or name} = eavekit_{name}:One\n")
            for i, data in enumerate(shots, 1):
                z.writestr(f"eavekit_{name}/shots/{i}.webp", data)
            for lang, words in (back or {}).items():
                z.writestr(f"eavekit_{name}/locales/{lang}.json", json.dumps(words))
            z.writestr(f"{info}/METADATA", f"Metadata-Version: 2.1\nName: x\nVersion: {version}+eave\nSummary: a|b <i>\nRequires-Dist: eavekit>=0.1.9,<0.2\n\n说明\n")
        with tarfile.open(fileobj=web, mode="w:gz") as t:
            t.addfile(tarfile.TarInfo("package/package.json"))
            for lang, words in (front or {}).items():
                (at := tarfile.TarInfo(f"package/locales/{lang}.json")).size = len(data := json.dumps(words).encode())
                t.addfile(at, io.BytesIO(data))
        names = build.names(name, version)
        two = {names["wheel"]: put.getvalue(), names["web"]: web.getvalue()}
        two["SHA256SUMS"] = "".join(f"{hashlib.sha256(d).hexdigest()} *{n}\n" for n, d in two.items()).encode()
        told = {"tag_name": f"v{version}", "draft": False, "prerelease": False, "published_at": "2027"}
        self.releases.setdefault(repo, []).insert(0, {**told, "assets": [self.asset(n, d) for n, d in two.items()], **more})
        self.files[f"repos/{repo}/contents/CHANGELOG.md?ref=v{version}"] = f"## {version} - 2027-01-01\n\n- 更新 {version}\n".encode()

    def asset(self, name, data):
        number = len(self.files) + 1
        self.files[number] = data
        return {"name": name, "id": number, "size": len(data), "digest": f"sha256:{hashlib.sha256(data).hexdigest()}"}

    def __call__(self, path, accept=""):
        if path in self.files:
            return self.files[path]
        repo, _, rest = path.removeprefix("repos/").partition("/releases")
        if "/assets/" in rest:
            return self.files[int(rest.rsplit("/", 1)[1])]
        if repo not in self.home:
            raise build.Missing(path)
        return json.dumps(self.releases[repo] if rest else self.home[repo]).encode()


def pair():
    key = Ed25519PrivateKey.generate()
    return base64.b64encode(key.private_bytes_raw()).decode(), base64.b64encode(key.public_key().public_bytes_raw()).decode()


class World:
    def __init__(self, folder, monkeypatch):
        self.hub, self.live, self.out = Hub(), folder / "live", folder / "out"
        self.live.mkdir()
        self.keys = [pair(), pair()]
        self.hub.add("eavekit", "0.1.0")  # 框架的包另一种打法，这里只要目录里有它
        self.listed = {}
        self.list("eavekit", "mail", "notes")
        monkeypatch.setattr(common, "plugins", lambda: self.listed)

    def list(self, *names):
        self.listed = {n: {"repo": f"eavekit/eavekit-plugin-{n}", "id": len(n), "authors": ["someone"], "tags": ["工具"],
                           "i18n": {"zh-CN": {"keywords": ["某"]}, "en": {"title": n.title(), "about": "About", "keywords": [n]}}} for n in names}

    def build(self):
        return build.build(self.live, self.out, self.listed, self.hub)

    def sign(self, which=0):
        return sign.sign(self.live, self.out / "site", self.keys[which][0], [k[1] for k in self.keys])

    def publish(self):
        shutil.rmtree(self.live)
        shutil.copytree(self.out / "site", self.live)

    def go(self, which=0):
        new = self.build()
        if (self.out / "site").is_dir():
            self.sign(which)
            self.publish()
        return new

    def rows(self):
        return [f"{r['name']} {r['version']}" for r in common.index(self.live)["plugins"]]

    def age(self, days):
        """网上那份过了几天。"""
        got = common.index(self.live)
        body = json.dumps({**got, "until": got["until"] - days * DAY}).encode()
        (self.live / "index.json").write_bytes(body)
        (self.live / "index.sig").write_bytes(base64.b64encode(Ed25519PrivateKey.from_private_bytes(base64.b64decode(self.keys[0][0])).sign(body)))


@pytest.fixture
def it(tmp_path, monkeypatch):
    out = World(tmp_path, monkeypatch)
    out.hub.add("mail", "0.1.0")
    out.hub.add("notes", "0.1.0")
    return out


def test_the_whole_way(it):
    assert it.go() == ["eavekit 0.1.0", "mail 0.1.0", "notes 0.1.0"]
    source = Source("main", "https://x.example", it.keys[0][1])
    got = read_index(source, 0, lambda url: (it.live / url.rsplit("/", 1)[1]).read_bytes())  # 插件管理认得
    assert got["serial"] == 1 and {r["notes"] for r in got["plugins"]} == {"- 更新 0.1.0"}
    assert it.go() == [] and not (it.out / "site").exists()  # 没有变化就不动
    it.hub.add("notes", "0.2.0")
    it.hub.add("mail", "0.9.0", prerelease=True)
    it.hub.add("mail", "0.8.0", draft=True)
    assert it.go() == ["notes 0.2.0"] and common.index(it.live)["serial"] == 2
    assert it.rows() == ["eavekit 0.1.0", "mail 0.1.0", "notes 0.1.0", "notes 0.2.0"]
    text = (it.out / "README.md").read_text("utf-8")
    assert "[0.2.0](" in text and "a\\|b \\<i\\>" in text and "`>=0.1.9 <0.2`" in text and "{{" not in text


def test_signed_again_once_a_month(it):
    it.go()
    it.age(29)
    it.build()
    assert not (it.out / "site").exists()
    it.age(2)
    assert it.go() == [] and common.index(it.live)["serial"] == 2 and common.index(it.live)["until"] > time.time() + 89 * DAY


def test_sign_again_when_asked(it):
    it.go()
    build.build(it.live, it.out, it.listed, it.hub, again=True)
    assert it.sign(1) == it.keys[1][1] and common.index(it.out / "site")["serial"] == 2


def stops(it, why):
    was = {f.name: f.read_bytes() for f in it.live.rglob("*") if f.is_file()}
    with pytest.raises((Stop, build.Refused), match=why):
        it.go()
    assert {f.name: f.read_bytes() for f in it.live.rglob("*") if f.is_file()} == was


def test_a_released_file_was_replaced(it):
    it.go()
    repo = "eavekit/eavekit-plugin-notes"
    it.hub.releases[repo][0]["assets"][0]["digest"] = "sha256:" + "0" * 64
    it.hub.add("notes", "0.2.0")  # 旧版本被换的，出了新版也看得出来
    stops(it, "发布后文件被换过")


def test_sums_that_do_not_match(it):
    release = it.hub.releases["eavekit/eavekit-plugin-notes"][0]
    it.hub.files[release["assets"][2]["id"]] = it.hub.files[release["assets"][2]["id"]].replace(b"a", b"b")
    stops(it, "不一致")
    it.hub.files[release["assets"][0]["id"]] = b"other"
    stops(it, "不一致")


@pytest.mark.parametrize("change", [{"id": 99}, {"private": True}, {"full_name": "eavekit/other"}])
def test_another_repository_under_the_same_name(it, change):
    it.hub.home["eavekit/eavekit-plugin-notes"].update(change)
    stops(it, "不是登记的那个公开仓库")


def test_a_plugin_posing_as_another(it):
    it.hub.add("notes", "0.2.0", called="mail")
    stops(it, "其实是 mail-0.2.0.eave")
    it.hub.add("notes", "0.3.0", project="eavekit/eavekit-plugin-mail")
    it.build()
    with pytest.raises(Stop, match="不该在清单里"):  # 打包的一步没拦，签名的一步也会拦
        it.sign()


def test_extra_files_in_a_release(it):
    it.hub.releases["eavekit/eavekit-plugin-notes"][0]["assets"].append(it.hub.asset("more.whl", b"x"))
    stops(it, "应有两个安装包")


def test_the_signing_step_does_not_trust_the_building_step(it):
    it.go()
    it.hub.add("notes", "0.2.0")
    it.build()
    site = it.out / "site"
    good = (site / "index.json").read_bytes()

    def bad(why, change):
        got = json.loads(good)
        change(got)
        (site / "index.json").write_text(json.dumps(got), "utf-8")
        with pytest.raises(Stop, match=why):
            it.sign()
        assert not (site / "index.sig").exists()

    bad("序号", lambda x: x.update(serial=9))
    bad("有效期", lambda x: x.update(until=x["until"] + 999 * DAY))
    bad("内容变了或不见了", lambda x: x["plugins"].pop(0))
    bad("内容变了或不见了", lambda x: x["plugins"][0].update(sha256="0" * 64))
    bad("哈希不一致", lambda x: x["plugins"][-1].update(sha256="0" * 64))
    bad("列了两次", lambda x: x["plugins"].append(x["plugins"][0]))
    (site / "index.json").write_bytes(good)
    (site / "evil.js").write_text("x")
    with pytest.raises(Stop, match="多出了文件"):
        it.sign()
    (site / "evil.js").unlink()
    assert it.sign() == it.keys[0][1]


def test_only_our_keys_and_only_forward(it):
    it.go()
    it.age(40)
    it.build()
    with pytest.raises(Stop, match="不在 keys.txt"):
        sign.sign(it.live, it.out / "site", pair()[0], [k[1] for k in it.keys])
    it.sign(1)
    it.publish()
    it.hub.add("notes", "0.2.0")
    it.build()
    with pytest.raises(Stop, match="不能换回前一把"):
        it.sign(0)
    it.sign(1)
    (it.live / "index.sig").write_bytes(base64.b64encode(b"0" * 64))  # 网上那份不是我们签的
    with pytest.raises(Stop, match="任何一把"):
        it.sign(1)


def test_withdraw_a_version(it):
    it.hub.add("notes", "0.2.0")
    it.go()
    it.listed["notes"]["withdrawn"] = ["0.2.0"]
    it.go()
    assert it.rows() == ["eavekit 0.1.0", "mail 0.1.0", "notes 0.1.0"]
    assert it.build() == [] and not (it.out / "site").exists()


def test_waiting_ones_are_only_in_the_directory(it):
    it.listed["notes"] |= {"waiting": "还不能打包", "title": "便签"}
    it.go()
    assert it.rows() == ["eavekit 0.1.0", "mail 0.1.0"]
    text = (it.out / "README.md").read_text("utf-8")
    assert "[便签 \\*](" in text and "还不能打包" in text
    text = (it.out / "README.en.md").read_text("utf-8")
    assert "[Notes \\*](" in text and "\\* Notes isn't in the official source yet." in text and "还不能打包" not in text
    assert it.build() == [] and not (it.out / "site").exists()
    it.listed["notes"] = {k: v for k, v in it.listed["notes"].items() if k not in ("waiting", "title")}
    assert it.go() == ["notes 0.1.0"] and "notes 0.1.0" in it.rows()


def test_authors_come_from_our_list_only(it):
    it.go()
    assert all((r["authors"], r["repository"]) == (["someone"], f"https://github.com/{r['project']}") for r in common.index(it.live)["plugins"])
    it.listed["notes"]["authors"] = ["someone", "other-one"]
    assert it.go() == [] and common.index(it.live)["serial"] == 2  # 只改作者也重新签
    assert next(r for r in common.index(it.live)["plugins"] if r["name"] == "notes")["authors"] == ["someone", "other-one"]
    assert "[other-one](https://github.com/other-one) · [eavekit/eavekit-plugin-notes](" in (it.out / "README.md").read_text("utf-8")
    assert it.build() == [] and not (it.out / "site").exists()
    it.hub.add("notes", "0.2.0")
    it.build()
    file = it.out / "site/index.json"
    good = json.loads(file.read_bytes())
    for change in ({"authors": ["impostor"]}, {"repository": "https://github.com/x/y"}, {"i18n": {}}, {"i18n": {"en": {"title": "Impostor"}}}, {"tags": ["安全"]}):
        file.write_text(json.dumps({**good, "plugins": [*good["plugins"][:-1], good["plugins"][-1] | change]}), "utf-8")
        with pytest.raises(Stop, match="作者、源码地址、其他语言或标签"):
            it.sign()


def test_other_languages_are_in_every_row(it):
    """中文照旧取自插件包，只改了词也重新签，旧版插件管理照样认得。"""
    it.go()
    row = next(r for r in common.index(it.live)["plugins"] if r["name"] == "notes")
    assert row["title"] == "notes" and row["i18n"] == it.listed["notes"]["i18n"]
    it.listed["notes"]["i18n"]["ja"] = {"title": "メモ", "about": "短いメモ", "keywords": ["付箋"]}
    assert it.go() == [] and common.index(it.live)["serial"] == 2
    got = read_index(Source("main", "https://x.example", it.keys[0][1]), 0, lambda url: (it.live / url.rsplit("/", 1)[1]).read_bytes())
    assert next(r for r in got["plugins"] if r["name"] == "notes")["i18n"]["ja"]["title"] == "メモ"


def test_where_to_download_and_how_to_install(it):
    it.go()
    got = common.index(it.live)
    rows, known = {r["name"]: r for r in got["plugins"]}, common.ledger(it.live)["plugins"]
    told = rows["notes"]["packages"]["wheel"]
    assert told == {"file": "eavekit_notes-0.1.0+eave-py3-none-any.whl", "sha256": known["notes"]["versions"]["0.1.0"]["wheel"],
                    "url": "https://github.com/eavekit/eavekit-plugin-notes/releases/download/v0.1.0/eavekit_notes-0.1.0%2Beave-py3-none-any.whl"}
    pip, npm = rows["notes"]["install"]["pip"], rows["notes"]["install"]["npm"]
    assert pip.startswith('pip install "eavekit @ https://') and f'"eavekit-notes @ {told["url"]}#sha256={told["sha256"]}"' in pip and "sunlatch" not in pip
    assert rows["notes"]["packages"]["web"]["sha256"] in npm and "sha256sum -c && npm install ./eavekit-web-0.1.0.tgz ./eavekit-notes-web-0.1.0.tgz" in npm
    assert got["libraries"]["sunlatch"]["version"] == "1.0.0" and told["url"] in (it.out / "README.md").read_text("utf-8")
    it.hub.library("1.1.0")
    assert it.go() == [] and common.index(it.live)["libraries"]["sunlatch"]["version"] == "1.1.0"  # 共用包有新的也重新签
    assert it.build() == [] and not (it.out / "site").exists()
    it.hub.add("notes", "0.2.0")
    it.go()
    assert {r["version"]: "install" in r for r in common.index(it.live)["plugins"] if r["name"] == "notes"} == {"0.1.0": False, "0.2.0": True}


HAN, LATIN = {"a": "甲", "b": "乙"}, {"a": "A", "b": "B"}


@pytest.mark.parametrize("back, front, want", [
    (None, None, ["zh-CN"]), ({"zh-CN": HAN, "en": LATIN}, {"zh-CN": HAN, "en": LATIN}, ["zh-CN", "en"]),
    ({"zh-CN": HAN, "en": LATIN}, None, ["zh-CN"]),  # 前端还只有中文
    ({"zh-CN": HAN, "en": LATIN}, {"zh-CN": HAN, "en": {"a": "A"}}, ["zh-CN"]), ({"zh-CN": HAN, "en": LATIN | {"b": " "}}, {"zh-CN": HAN, "en": LATIN}, ["zh-CN"]),
    ({"zh-CN": HAN, "ja": LATIN, "en": LATIN, "x_y": LATIN}, {"zh-CN": HAN, "en": LATIN, "ja": LATIN, "x_y": LATIN}, ["zh-CN", "en", "ja"]),
    ({"zh-CN": HAN, "en": LATIN}, {"zh-CN": {}, "en": {}}, ["zh-CN", "en"]), ({"zh-CN": HAN, "en": LATIN}, {"zh-CN": {}}, ["zh-CN"]),  # 前端没有文字，例如检索
    ({"en": LATIN}, {"en": LATIN}, ["zh-CN"]), ({"zh-CN": HAN, "en": [1]}, {"zh-CN": HAN, "en": LATIN}, ["zh-CN"])])
def test_languages_are_read_from_both_packages(it, back, front, want):
    it.go()
    it.hub.add("notes", "0.2.0", back=back, front=front)
    it.go()
    got = {r["version"]: r["languages"] for r in common.index(it.live)["plugins"] if r["name"] == "notes"}
    assert got == {"0.1.0": ["zh-CN"], "0.2.0": want} and common.ledger(it.live)["plugins"]["notes"]["versions"]["0.2.0"]["languages"] == want
    assert ("| 简体中文、English |" in (it.out / "README.md").read_text("utf-8")) is (want == ["zh-CN", "en"])
    assert it.build() == [] and not (it.out / "site").exists()


def test_languages_are_added_to_an_old_list(it):
    """早先的清单没有语言，从已经收下的插件包里补上，补过就不再动。"""
    it.go()
    got, book = common.index(it.live), common.ledger(it.live)
    for r in got["plugins"]:
        del r["languages"], book["plugins"][r["name"]]["versions"][r["version"]]["languages"]
    (it.live / "index.json").write_bytes(body := json.dumps(got).encode())
    (it.live / "index.sig").write_bytes(base64.b64encode(Ed25519PrivateKey.from_private_bytes(base64.b64decode(it.keys[0][0])).sign(body)))
    (it.live / "releases.json").write_text(json.dumps(book), "utf-8")
    assert it.go() == [] and common.index(it.live)["serial"] == 2
    assert all(r["languages"] == ["zh-CN"] for r in common.index(it.live)["plugins"])
    assert it.build() == [] and not (it.out / "site").exists()


def test_languages_are_checked_before_signing(it):
    it.go()
    it.hub.add("notes", "0.2.0", back={"zh-CN": HAN, "en": LATIN})
    it.build()
    site = it.out / "site"
    good, book = (site / "index.json").read_text("utf-8"), (site / "releases.json").read_text("utf-8")

    def bad(why, version, told):
        got, kept = json.loads(good), json.loads(book)
        next(r for r in got["plugins"] if (r["name"], r["version"]) == ("notes", version))["languages"] = told
        if why != "对不上":
            kept["plugins"]["notes"]["versions"][version]["languages"] = told
        (site / "index.json").write_text(json.dumps(got), "utf-8")
        (site / "releases.json").write_text(json.dumps(kept), "utf-8")
        with pytest.raises(Stop, match=why):
            it.sign()

    for told in (["zh-CN", "ja"], ["en"], ["en", "zh-CN"], ["zh-CN", "zh-CN"], [], "zh-CN", None):
        bad("插件包里的不一样", "0.2.0", told)
    bad("对不上", "0.2.0", ["zh-CN", "en"])  # 插件包里有，登记的没有


def test_everything_needed_is_in_one_command():
    """少带一个，pip 就会去公开软件源装同名的别的包。"""
    def row(name, depends=(), requires=()):
        project = "eavekit/eavekit" if name == "eavekit" else f"eavekit/eavekit-plugin-{name}"
        sha = {"wheel": name, "web": name}
        return {"name": name, "version": "1.0.0", "project": project, "depends": [f"{x} >=0.1" for x in depends], "requires": ["eavekit<2,>=1", *requires],
                "packages": common.packages(project, "1.0.0", common.names(name, "1.0.0"), sha)}

    libs = {"sunlatch": {"packages": common.packages("eavekit/sunlatch", "1.0.0", {"wheel": "sunlatch-1.0.0+m-py3-none-any.whl"}, {"wheel": "s"})}}
    last = {r["name"]: r for r in (row("eavekit"), row("safety", requires=["sunlatch<2,>=1.0"]), row("mail", ["eavekit/eavekit-plugin-safety"]),
                                   row("news", ["eavekit/eavekit-plugin-mail"]), row("odd", ["eavekit/eavekit-plugin-none"]))}
    got = common.install("news", last, libs)["pip"]
    assert re.findall(r'"([\w-]+) @', got) == ["eavekit", "sunlatch", "eavekit-safety", "eavekit-mail", "eavekit-news"]
    assert common.install("odd", last, libs) is None and re.findall(r'"([\w-]+) @', common.install("eavekit", last, libs)["pip"]) == ["eavekit"]


def test_downloads_are_checked_before_signing(it):
    it.go()
    it.hub.add("notes", "0.2.0")
    it.build()
    site = it.out / "site"
    good, book = json.loads((site / "index.json").read_bytes()), json.loads((site / "releases.json").read_bytes())
    last = good["plugins"][-1]
    for change in ({"install": {"pip": "evil", "npm": ""}}, {"packages": {**last["packages"], "web": {**last["packages"]["web"], "url": "https://x.example/a.tgz"}}}):
        (site / "index.json").write_text(json.dumps({**good, "plugins": [*good["plugins"][:-1], last | change]}), "utf-8")
        with pytest.raises(Stop, match="对不上"):
            it.sign()
    (site / "index.json").write_text(json.dumps({**good, "libraries": {}}), "utf-8")
    with pytest.raises(Stop, match="对不上"):
        it.sign()
    (site / "index.json").write_text(json.dumps(good), "utf-8")
    book["plugins"]["notes"]["versions"]["0.1.0"]["wheel"] = "0" * 64
    (site / "releases.json").write_text(json.dumps(book), "utf-8")
    with pytest.raises(Stop, match="以前记下的"):
        it.sign()


@pytest.mark.parametrize("change", [{"id": 1}, {"private": True}, {"full_name": "eavekit/other"}])
def test_a_shared_package_from_another_repository(it, change):
    it.hub.home[SHARED["repo"]] |= change
    with pytest.raises(Stop, match="不是登记的"):
        it.build()


def test_a_shared_package_was_replaced(it):
    it.go()
    it.hub.releases[SHARED["repo"]].clear()
    it.hub.library("1.0.0", b"evil")
    with pytest.raises(Stop, match="被换过"):
        it.build()


def test_tags_are_from_one_table(it, monkeypatch):
    it.go()
    got = common.index(it.live)
    assert got["tag_names"] == common.tags() and {tuple(r["tags"]) for r in got["plugins"]} == {("工具",)}
    assert it.build() == [] and not (it.out / "site").exists()
    more = common.tags() | {"娱乐": {"en": "Fun"}}
    monkeypatch.setattr(common, "tags", lambda: more)
    assert it.go() == [] and common.index(it.live)["tag_names"]["娱乐"]["en"] == "Fun"  # 只改标签表也重新签
    it.hub.add("notes", "0.2.0")
    it.build()
    (it.out / "site/index.json").write_text(json.dumps(common.index(it.out / "site") | {"tag_names": {}}), "utf-8")
    with pytest.raises(Stop, match="tags.toml"):
        it.sign()


def test_tags_are_well_written(tmp_path):
    (file := tmp_path / "tags.toml").write_text('"娱乐" = { ja = "娯楽" }', "utf-8")
    with pytest.raises(Stop, match="tags.toml"):
        common.tags(file)
    text = (common.ROOT / "plugins.toml").read_text("utf-8")
    for bad in ('["没有"]', '["文件", "文件"]', '"文件"'):
        (told := tmp_path / "plugins.toml").write_text(text.replace('tags = ["文件"]', f"tags = {bad}"), "utf-8")
        with pytest.raises(Stop, match="tags"):
            REAL(told)


EN = 'en = { title = "Notes", about = "Short notes", keywords = ["memo"] }'


@pytest.mark.parametrize("lines, fine", [
    (['zh-CN = { keywords = ["笔记"] }', EN], True), ([EN], False), (['zh-CN = { keywords = ["笔记"] }'], False),
    (['zh-CN = { keywords = [] }', EN], False), (['zh-CN = { keywords = ["a", "A"] }', EN], False), (['zh-CN = { keywords = [" a"] }', EN], False),
    (['zh-CN = { title = "便签", keywords = ["笔记"] }', EN], False), (['zh-CN = { keywords = ["笔记"] }', EN.replace("Short notes", "x" * 201)], False),
    (['zh-CN = { keywords = ["笔记"] }', EN, EN.replace("en =", "EN =")], False), (['zh-CN = { keywords = ["笔记"] }', EN, EN.replace("en =", "ja =")], True),
])
def test_words_are_well_written(tmp_path, lines, fine):
    (file := tmp_path / "words.toml").write_text("\n".join(["[notes]", *lines]), "utf-8")
    if fine:
        assert "en" in common.words(file)["notes"]
    else:
        with pytest.raises(Stop, match="words.toml"):
            common.words(file)


def test_every_plugin_has_words(tmp_path):
    (file := tmp_path / "words.toml").write_text(f'[notes]\nzh-CN = {{ keywords = ["笔记"] }}\n{EN}\n', "utf-8")
    with pytest.raises(Stop, match="不一样"):
        REAL(told=file)


@pytest.mark.parametrize("who, fine", [(["a"], True), (["a-b", "C1"], True), ([], False), (None, False), ("a", False), (["a", "A"], False), (["@a"], False),
                                       (["a b"], False), (["-a"], False), (["a--b"], False), (["a" * 40], False), ([1], False), (["a/../b"], False)])
def test_authors_are_github_names(who, fine):
    assert bool(common.people(who)) is fine


GUEST = """[{name}]
repo = "{repo}"
id = 1
authors = ["someone"]
title = "示例"
about = "示例"
license = "MIT"
permissions = []
data = []
network = []
version = "1.0.0"
commit = "{commit}"
wheel = "{wheel}"
"""


def test_submitted_ones_never_get_into_the_signed_list(it, tmp_path):
    """别人的插件只登记：打包不读登记的文件，混进清单也签不了。"""
    file = tmp_path / "submitted.toml"

    def put(name="guest", repo="someone/eavekit-plugin-guest", commit="a" * 40, wheel="b" * 64, more=""):
        file.write_text(GUEST.format(name=name, repo=repo, commit=commit, wheel=wheel) + more, "utf-8")
        return common.submitted(it.listed, file)

    assert list(put()) == ["guest"]
    for bad in ({"name": "notes"}, {"repo": "eavekit/eavekit-plugin-guest"}, {"commit": "main"}, {"wheel": "x"}, {"more": "odd = 1\n"}):
        with pytest.raises(Stop, match="submitted.toml"):
            put(**bad)
    for tool in ("build", "sign", "mirror"):
        assert "submitted" not in (common.ROOT / f"tools/{tool}.py").read_text("utf-8")
    plugins = tmp_path / "plugins.toml"
    plugins.write_text('[guest]\nrepo = "someone/eavekit-plugin-guest"\nid = 1\nauthors = ["someone"]\n', "utf-8")
    with pytest.raises(Stop, match="写得不对"):
        REAL(plugins)
    it.build()
    got = common.index(it.out / "site")
    got["plugins"].append({**got["plugins"][-1], "name": "guest", "project": "someone/eavekit-plugin-guest"})
    (it.out / "site/index.json").write_text(json.dumps(got), "utf-8")
    with pytest.raises(Stop, match="不该在清单里"):
        it.sign()


def test_the_file_authors_put_in_their_repository():
    """投稿说明里的例子合格式，写错的认得出来。"""
    rule = json.loads((common.ROOT / "docs/eavekit-plugin.schema.json").read_text("utf-8"))
    good = json.loads(re.search(r"```json\n(.*?)```", (common.ROOT / "docs/submit.md").read_text("utf-8"), re.S)[1])
    look = jsonschema.Draft202012Validator(rule)
    look.check_schema(rule)
    assert look.is_valid(good) and len(base64.b64decode(good["source"]["key"], validate=True)) == 32
    assert look.is_valid({k: v for k, v in good.items() if k not in ("source", "i18n", "tags")}) and look.is_valid(good | {"source": good["source"] | {"key": pair()[1]}})
    assert all(common.people([x]) == look.is_valid(good | {"authors": [x]}) for x in ("a", "a-b", "-a", "a--b", "@a", "a" * 39, "a" * 40))
    for bad in ({"format": 2}, {"odd": 1}, {"authors": []}, {"authors": ["@a"]}, {"repository": "http://github.com/a/b"}, {"repository": "https://github.com/a/b/c"}, {"title": ""},
                {"source": {}}, *({"source": good["source"] | x} for x in ({"url": "http://a.b"}, {"url": "https://a.b/"}, {"url": "https://u:p@a.b"}, {"key": "x"},
                {"name": "a b"})), {"i18n": {}}, {"i18n": {"EN": {"title": "x"}}}, {"i18n": {"en": {}}}, {"i18n": {"en": {"odd": "x"}}}, {"i18n": {"en": {"keywords": "x"}}},
                {"tags": "文件"}, {"tags": ["文件", "文件"]}, {"tags": [""]}):
        assert not look.is_valid(good | bad), bad


def test_the_directory_in_english(it):
    """两份目录列的一样，英文那份的名称、说明和标签都是英文，互相有链接。"""
    it.hub.add("notes", "0.2.0", back={"zh-CN": HAN, "en": LATIN}, front={"zh-CN": HAN, "en": LATIN})
    it.go()
    zh, en = ((it.out / f).read_text("utf-8") for f in ("README.md", "README.en.md"))
    assert re.findall(r"/releases/tag/v[\d.]+", zh) == re.findall(r"/releases/tag/v[\d.]+", en) and "(README.en.md)" in zh and "(README.md)" in en
    row = next(x for x in en.splitlines() if "[Notes](" in x)
    assert "| About<br><sub>Tools</sub> |" in row and "| Simplified Chinese, English |" in row and "[Backend](" in row and not re.search("[一-鿿]", row)
    assert "a\\|b \\<i\\><br><sub>工具</sub>" in zh and "{{" not in zh + en


def test_english_pages_say_the_same():
    """英文页的例子、字段、标签和中文页一样，链接的文件都在。"""
    docs = common.ROOT / "docs"
    for name in ("install.md", "submit.md"):
        zh, en = ((docs / x / name).read_text("utf-8") for x in ("", "en"))
        assert re.findall("^#+", zh, re.M) == re.findall("^#+", en, re.M) and re.findall(r"```json.*?```", zh, re.S) == re.findall(r"```json.*?```", en, re.S)
        fields = [[re.findall(r"`([^`]+)`", x.split("|")[1]) for x in text.splitlines() if x.startswith("| `")] for text in (zh, en)]
        assert fields[0] == fields[1]
        for where, text in ((docs, zh), (docs / "en", en)):
            assert all((where / x).exists() for x in re.findall(r"\]\(((?!https?:|#)[^)#]+)", text))
    assert all(f"`{k}` ({x['en']})" in en for k, x in common.tags().items())


def test_pictures_can_be_changed_without_a_release(it, tmp_path, monkeypatch):
    """换的只是清单里那一版的截图，插件包和别的版本不变。签名前认得出不是我们换的。"""
    def called(data):
        return f"{hashlib.sha256(data).hexdigest()}.webp"

    def shown():
        return {r["version"]: r["shots"] for r in common.index(it.live)["plugins"] if r["name"] == "notes"}

    monkeypatch.setattr(common, "ROOT", root := tmp_path / "root")
    one, two, new = (b"RIFF0000WEBP" + x for x in (b"1", b"2", b"new"))
    it.hub.add("notes", "0.2.0", shots=[one, two])
    it.go()
    it.hub.add("notes", "0.3.0", shots=[one, two])
    it.go()
    packs = {f.name: f.read_bytes() for f in it.live.glob("*.eave")}
    (at := root / "shots/notes-0.3.0").mkdir(parents=True)
    (at / "1.webp").write_bytes(new)
    assert it.go() == [] and shown() == {"0.2.0": [called(one), called(two)], "0.3.0": [called(new)]}
    assert {f.name for f in (it.live / "shots").iterdir()} == {called(x) for x in (one, two, new)} and packs == {f.name: f.read_bytes() for f in it.live.glob("*.eave")}
    assert it.build() == [] and not (it.out / "site").exists()  # 换好了就不再动
    it.hub.add("notes", "0.4.0", shots=[one])
    it.build()
    file, pic = it.out / "site/index.json", it.out / "site/shots" / called(new)
    pic.write_bytes(one)
    with pytest.raises(Stop, match="截图文件和清单里的哈希不一致"):
        it.sign()
    pic.write_bytes(new)
    good = file.read_text("utf-8")
    for a, b in ((new, two), (one, new)):  # 换了的写回原来的，没换的写成别的
        got = json.loads(good)
        for r in got["plugins"]:
            r["shots"] = [called(b) if x == called(a) else x for x in r["shots"]]
        file.write_text(json.dumps(got), "utf-8")
        with pytest.raises(Stop, match="的截图和插件包"):
            it.sign()
    file.write_text(good, "utf-8")
    it.sign()
    (at / "2.webp").write_bytes(b"<svg>")
    with pytest.raises(Stop, match="不能用"):
        it.build()


def test_our_own_files_are_well_written():
    got = common.plugins()
    common.submitted(got)
    assert list(got)[0] == "eavekit" and len({x["id"] for x in got.values()}) == len(got)
    assert len(set(common.keys())) == len(common.keys())
    for home in (common.ROOT / "shots").iterdir():
        name, _, version = home.name.rpartition("-")
        assert name in got and common.pictures(name, version), home.name


def test_actions_are_pinned():
    for file in (common.ROOT / ".github/workflows").glob("*.yml"):
        for job in yaml.safe_load(file.read_text("utf-8"))["jobs"].values():
            for used in (s["uses"] for s in job["steps"] if "uses" in s):
                assert re.fullmatch(r"[\w./-]+@[0-9a-f]{40}", used), used


def test_only_one_job_sees_the_key():
    jobs = yaml.safe_load((common.ROOT / ".github/workflows/update.yml").read_text("utf-8"))["jobs"]
    assert [n for n, j in jobs.items() if "secrets." in str(j)] == ["sign"] and jobs["sign"]["environment"] == "signing"
    assert [n for n, j in jobs.items() if "write" in str(j["permissions"])] == ["publish", "pages"]
