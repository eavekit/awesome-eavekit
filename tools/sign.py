"""再查一遍，签名。私钥从环境变量 SIGNING_KEY 读，不写进文件、不打印。

python tools/sign.py 现在网上的那份 out/site            签名
python tools/sign.py 现在网上的那份 out/site --check    只核对签好的，不用私钥
"""

import base64
import os
import sys
import time
from pathlib import Path

import common
from common import Stop
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def sign(old: Path, new: Path, secret: str, known: list[str]) -> str:
    """返回用的是哪一把公钥。"""
    key = Ed25519PrivateKey.from_private_bytes(base64.b64decode(secret, validate=True))
    mine = base64.b64encode(key.public_key().public_bytes_raw()).decode()
    if mine not in known:
        raise Stop("SIGNING_KEY 的公钥不在 keys.txt 里")
    before(old, mine, known)
    common.check(new, old, common.plugins(), time.time())
    (new / "index.sig").write_bytes(base64.b64encode(key.sign((new / "index.json").read_bytes())))
    return mine


def before(old: Path, mine: str, known: list[str]) -> None:
    """网上那份要是我们签的，而且钥匙只往后换：站点见过后一把，就不认前一把了。"""
    if (old / "index.json").is_file() and known.index(common.signer(old, known)) > known.index(mine):
        raise Stop("已经换用后一把密钥，不能换回前一把")


def main() -> None:
    old, new = map(Path, sys.argv[1:3])
    try:
        known = common.keys()
        if sys.argv[3:] == ["--check"]:
            mine = common.signer(new, known)
            before(old, mine, known)
            common.check(new, old, common.plugins(), time.time())
        else:
            mine = sign(old, new, os.environ["SIGNING_KEY"], known)
    except Stop as e:
        sys.exit(f"已停止，没有签名：{e}")
    except ValueError:
        sys.exit("已停止：SIGNING_KEY 不是有效的私钥")  # 不带原来的报错，免得把内容带进日志
    print(f"第 {common.index(new)['serial']} 份清单的签名有效，使用第 {known.index(mine) + 1} 把密钥")


if __name__ == "__main__":
    main()
