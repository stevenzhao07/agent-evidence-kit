# -*- coding: utf-8 -*-
"""regen_fixed.py — 证明那两条失败只是两处平台相关写法，给出两行修法后应逐字节一致。

不改对方仓的任何文件；只在本机重算并比对。
  A 现行写法：sorted(out.iterdir())（Windows 下 PurePath 比较会做大小写折叠，README 被排到最后）
             + write_text(...) 不带 newline（Windows 上 \n 变成 \r\n）
  B 修法：按文件名字符串字节序排 + newline="\n"
"""
import hashlib
import importlib.util
import pathlib
import sys

sys.stdout.reconfigure(encoding="utf-8")
REPO = pathlib.Path(r"D:\Workbuddy\inbound\aac-vectors-20261223")
sys.path.insert(0, str(REPO / "python"))


def load(name):
    p = REPO / "python" / "scripts" / ("generate_evidence_layer_%s_vectors.py" % name)
    spec = importlib.util.spec_from_file_location("gen_" + name, p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def sha(b):
    return hashlib.sha256(b).hexdigest()


def run(name):
    m = load(name)
    vec = REPO / "vectors" / "evidence-layer" / name
    files = m.build()
    hand = [p.name for p in vec.iterdir() if p.is_file() and p.name not in files and p.name != "SHA256SUMS"]
    out = {n: d for n, d in files.items()}
    for h in hand:                      # README 等手写件：哈希计入清单，内容不动
        out[h] = (vec / h).read_bytes()

    # A 现行写法（照抄 write()）
    tmp_a = pathlib.Path(r"D:\Workbuddy\inbound\aac-regen-A-%s" % name)
    tmp_a.mkdir(parents=True, exist_ok=True)
    for n, d in files.items():
        (tmp_a / n).write_bytes(d)
    for h in hand:
        (tmp_a / h).write_bytes((vec / h).read_bytes())
    lines_a = [f"{sha(p.read_bytes())}  {p.name}" for p in sorted(tmp_a.iterdir())
               if p.is_file() and p.name != "SHA256SUMS"]
    sums_a = tmp_a / "SHA256SUMS"
    sums_a.write_text("\n".join(lines_a) + "\n", encoding="utf-8")
    a_ok = all((tmp_a / p.name).read_bytes() == p.read_bytes() for p in vec.iterdir() if p.is_file())

    # B 修法：字节序 + newline="\n"
    tmp_b = pathlib.Path(r"D:\Workbuddy\inbound\aac-regen-B-%s" % name)
    tmp_b.mkdir(parents=True, exist_ok=True)
    for n, d in files.items():
        (tmp_b / n).write_bytes(d)
    for h in hand:
        (tmp_b / h).write_bytes((vec / h).read_bytes())
    order = sorted([p.name for p in tmp_b.iterdir() if p.is_file() and p.name != "SHA256SUMS"],
                   key=lambda s: s.encode())
    lines_b = [f"{sha((tmp_b / n).read_bytes())}  {n}" for n in order]
    sums_b = tmp_b / "SHA256SUMS"
    with sums_b.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines_b) + "\n")
    b_ok = all((tmp_b / p.name).read_bytes() == p.read_bytes() for p in vec.iterdir() if p.is_file())

    print("== %s：清单 %d 件（含手写 %s）" % (name, len(out), hand))
    print("   A 现行写法逐字节一致:", a_ok)
    print("      committed %d B/%d CRLF | A %d B/%d CRLF" % (
        (vec / "SHA256SUMS").stat().st_size, (vec / "SHA256SUMS").read_bytes().count(b"\r\n"),
        sums_a.stat().st_size, sums_a.read_bytes().count(b"\r\n")))
    print("   B 修法后逐字节一致:", b_ok)
    return a_ok, b_ok


if __name__ == "__main__":
    ra = run("padding")
    rb = run("retention")
    print("\n结论：现行写法在两处平台上不一致；改成按字节序 + newline='\\n' 后两份清单逐字节一致：",
          ra[1] and rb[1])
