"""同步镜像：验签以后才换，停在哪一步都还是完整的一份。"""

import json
import os
import time

import mirror
import pytest
from test_flow import World


@pytest.fixture
def it(tmp_path, monkeypatch):
    out = World(tmp_path, monkeypatch)
    out.hub.add("mail", "0.1.0")
    out.hub.add("notes", "0.1.0")
    out.go()
    out.to, out.asked, out.swap = tmp_path / "mirror", [], {}
    out.to.mkdir()
    return out


def sync(it):
    def get(url):
        name = url.removeprefix("https://x/")
        it.asked.append(name)
        if name in it.swap:
            return it.swap[name]
        try:
            return (it.live / name).read_bytes()
        except FileNotFoundError as e:
            raise OSError(404) from e

    return mirror.sync("https://x", it.to, [k[1] for k in it.keys], get)


def have(it):
    return {f.relative_to(it.to).as_posix(): f.read_bytes() for f in it.to.rglob("*") if f.is_file()}


def whole(it):
    """手里这份自己对得上：签名对，要的文件都在。"""
    body, sign = (it.to / "index.json").read_bytes(), (it.to / "index.sig").read_bytes()
    mirror.which(body, sign, [k[1] for k in it.keys])
    return all(mirror.fine(it.to / n, s) for n, s in mirror.wanted(json.loads(body)).items())


def test_copy_then_only_ask_for_the_signature(it):
    assert "下载了 3 个文件" in sync(it) and whole(it)
    assert "releases.json" not in have(it) and it.asked[-1] != "index.json"  # 清单最后才换上
    it.asked.clear()
    assert "没有变化" in sync(it) and it.asked == ["index.sig"]
    (it.to / "notes-0.1.0.eave").write_bytes(b"broken")
    assert "下载了 1 个文件" in sync(it) and whole(it)
    it.hub.add("notes", "0.2.0")
    it.go()
    it.asked.clear()
    assert "第 2 份" in sync(it) and it.asked == ["index.sig", "index.json", "notes-0.2.0.eave"] and whole(it)


@pytest.mark.parametrize("name, data", [("notes-0.2.0.eave", b"evil"), ("index.json", b"<html>"), ("index.sig", b"<html>"), ("index.json", b'{"serial": 9}')])
def test_anything_wrong_leaves_the_old_one(it, name, data):
    sync(it)
    was = have(it)
    it.hub.add("notes", "0.2.0")
    it.go()
    it.swap[name] = data
    with pytest.raises((mirror.Stop, ValueError)):
        sync(it)
    assert have(it) == was and whole(it)


def test_cut_off_halfway_goes_on_later(it):
    sync(it)
    it.hub.add("notes", "0.2.0")
    it.hub.add("mail", "0.2.0")
    it.go()
    (held := it.live / "notes-0.2.0.eave").rename(it.live / "x")
    with pytest.raises(OSError):
        sync(it)
    assert whole(it) and json.loads((it.to / "index.json").read_bytes())["serial"] == 1
    (it.live / "x").rename(held)
    it.asked.clear()
    assert "下载了 1 个文件" in sync(it) and whole(it)


def test_older_expired_or_an_earlier_key(it):
    sync(it)
    old = {n: (it.live / n).read_bytes() for n in ("index.json", "index.sig")}
    it.hub.add("notes", "0.2.0")
    it.build()
    it.sign(1)
    it.publish()
    assert "第 2 份" in sync(it)
    it.swap = old
    with pytest.raises(mirror.Stop, match="旧"):
        sync(it)
    it.swap = {}
    it.age(200)
    with pytest.raises(mirror.Stop, match="过期"):
        sync(it)
    assert whole(it)


def test_withdrawn_files_stay_for_two_days(it):
    it.hub.add("notes", "0.2.0")
    it.go()
    sync(it)
    it.listed["notes"]["withdrawn"] = ["0.2.0"]
    it.go()
    sync(it)
    file = it.to / "notes-0.2.0.eave"
    assert file.is_file()
    os.utime(file, (time.time() - mirror.KEEP - 60,) * 2)
    (it.to / "robots.txt").write_text("x")
    sync(it)
    assert not file.exists() and (it.to / "robots.txt").exists() and whole(it)


@pytest.mark.parametrize("row", [{"file": "../x-0.1.0.eave"}, {"file": "index.json"}, {"sha256": "x"}, {"shots": ["../../a.webp"]}])
def test_names_cannot_leave_the_folder(row):
    with pytest.raises(mirror.Stop):
        mirror.wanted({"plugins": [{"file": "a-0.1.0.eave", "sha256": "0" * 64, **row}]})
