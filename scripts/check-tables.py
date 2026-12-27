#!/usr/bin/env python3
"""guji-char v0.9 表格：schema 管不到的约束，外加「印本位置 → 整表位置」的参考实现。

  python3 scripts/check-tables.py [char.json … [--cord cord.json …]] [--show]

不带参数时查 examples/spec-samples 里的 v0.9 样例（CI 用）。--show 打印接成整表后的内容。
规则出处：spec/12-表格.md。
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def printed_cells(frag):
    """一个表片 → {印本右上角 (r,c): (跨行, 跨栏, 指定的 at 或 None)}，合并格只留右上角。"""
    rows, cols = frag["size"]
    special = {tuple(x["rc"]): x for x in frag.get("cells", [])}
    taken, out = {}, {}
    for rc, x in special.items():
        rs, cs = x.get("span", [1, 1])
        for r in range(rc[0], rc[0] + rs):
            for c in range(rc[1], rc[1] + cs):
                if r > rows or c > cols:
                    raise ValueError(f"合并格 {rc} 超出表片 {rows}×{cols}")
                if (r, c) in taken:
                    raise ValueError(f"单元格 {(r, c)} 被 {taken[r, c]} 与 {rc} 重复占用")
                taken[r, c] = rc
        out[rc] = (rs, cs, tuple(x["at"]) if "at" in x else None)
    for r in range(1, rows + 1):
        for c in range(1, cols + 1):
            if (r, c) not in taken:
                out[r, c] = (1, 1, None)
    return out


def resolve(doc):
    """→ {整表 id: {(行, 栏): {"extent": 占到的整表格, "from": [(页, part, r, c)…], "segs": {段号: 字}, "head": 同格行头, "todo"}}}"""
    known = {t["id"] for t in doc.get("tables", [])}
    out, used = {t: {} for t in known}, set()
    for pg in doc["pages"]:
        p, frags = pg["page"], {}
        for f in pg.get("tables", []):
            if f["part"] in frags:
                raise ValueError(f"p{p}: part {f['part']} 重复")
            try:
                cells = printed_cells(f)
            except ValueError as e:
                raise ValueError(f"p{p} part {f['part']}: {e}") from None
            frags[f["part"]] = cells
            tid = f.get("table")
            f_at = {}
            if tid is not None:
                if tid not in known:
                    raise ValueError(f"p{p}: 整表 {tid} 不在顶层 tables 里")
                used.add(tid)
                rm, cm = f["row_map"], f["col_map"]
                if [len(rm), len(cm)] != f["size"]:
                    raise ValueError(f"p{p} part {f['part']}: row_map／col_map 长度与 size 不符")
                if rm != sorted(rm) or cm != sorted(cm):
                    raise ValueError(f"p{p} part {f['part']}: row_map／col_map 须不减")
                for (r, c), (rs, cs, at) in cells.items():
                    ext = {(R, C) for R in rm[r - 1:r - 1 + rs] for C in cm[c - 1:c - 1 + cs]}
                    key = at or min(ext)
                    if at:
                        ext.add(at)
                    f_at[r, c] = key
                    g = out[tid].setdefault(key, {"extent": set(), "from": [], "segs": {}, "head": "", "todo": False})
                    g["extent"] |= ext
                    g["from"].append((p, f["part"], r, c))
                    g["todo"] |= f.get("todo", False)
            frags[f["part"]] = (cells, f_at, tid)
        for col in pg["columns"]:
            if col.get("kind") != "table":
                continue
            if col["part"] not in frags:
                raise ValueError(f"p{p} 列 {col['col']}: 没有表片 part {col['part']}")
            cells, f_at, tid = frags[col["part"]]
            rc = tuple(col["rc"])
            if rc not in cells:
                raise ValueError(f"p{p} 列 {col['col']}: rc {rc} 超出表片，或落在合并格里面（应写右上角）")
            if tid is not None and col.get("role") != "rep":
                g = out[tid][f_at[rc]]
                text = "".join(x["c"] for x in col["cells"])
                if col.get("role") == "head":
                    g["head"] += text
                else:
                    k = col.get("seg", 1)
                    g["segs"][k] = g["segs"].get(k, "") + text
    if known - used:
        raise ValueError(f"整表 {sorted(known - used)} 没有任何表片")
    for tid, cells in out.items():          # 一个整表格须是实心矩形；两个整表格不许重叠
        seen = {}
        for key, g in cells.items():
            rs, cs = zip(*g["extent"])
            if len(g["extent"]) != (max(rs) - min(rs) + 1) * (max(cs) - min(cs) + 1) or key != (min(rs), min(cs)):
                raise ValueError(f"{tid} {key}: 各片拼起来不是以它为右上角的矩形 {sorted(g['extent'])}")
            for e in g["extent"]:
                if e in seen:
                    raise ValueError(f"{tid}: 整表位置 {e} 同时属于 {seen[e]} 和 {key}")
                seen[e] = key
    return out


def check_cord(doc, cord):
    pages = {pg["page"]: pg for pg in cord["pages"]}
    for pg in doc["pages"]:
        q = pages.get(pg["page"], {})
        have = {f["part"]: f for f in q.get("tables", [])}
        frags = {f["part"]: f for f in pg.get("tables", [])}
        for part, f in have.items():
            if part not in frags:
                raise ValueError(f"p{pg['page']}: cord 多出表片 {part}")
            a = {tuple(x["rc"]) for x in f["cells"]}
            if a != set(printed_cells(frags[part])) or len(a) != len(f["cells"]):
                raise ValueError(f"p{pg['page']} part {part}: cord 的单元格与 char 对不上")
        if have and set(frags) - set(have):
            raise ValueError(f"p{pg['page']}: cord 缺表片 {sorted(set(frags) - set(have))}")
        keys = {c["a"] for col in pg["columns"] for c in col["cells"]}
        extra = {c["a"] for c in q.get("cells", [])} - keys
        if extra:
            raise ValueError(f"p{pg['page']}: cord 有 char 没有的格 {sorted(extra)[:3]}")


def main(argv):
    show = "--show" in argv
    argv = [a for a in argv if a != "--show"]
    i = argv.index("--cord") if "--cord" in argv else len(argv)
    chars, cords = argv[:i], argv[i + 1:]
    if not argv:
        d = os.path.join(ROOT, "examples", "spec-samples")
        chars = sorted(glob.glob(os.path.join(d, "sample.char-v0.9*.json")))
        cords = sorted(glob.glob(os.path.join(d, "sample.cord-v0.5*.json")))
    load = lambda p: json.load(open(p, encoding="utf-8"))
    by_vol = {(c["book_id"], c["volume"]): c for c in map(load, cords)}
    bad = 0
    for p in chars:
        doc = load(p)
        try:
            res = resolve(doc)
            cord = by_vol.get((doc["book_id"], doc["volume"]))
            if cord:
                check_cord(doc, cord)
        except ValueError as e:
            print(f"✗ {os.path.basename(p)}: {e}")
            bad += 1
            continue
        print(f"✓ {os.path.basename(p)}: {len(res)} 张整表，{sum(map(len, res.values()))} 个整表格" + ("，cord 对上" if cord else ""))
        if show:
            for tid, cells in res.items():
                for k in sorted(cells, key=lambda k: (k[1], k[0])):
                    g = cells[k]
                    if g["segs"] or g["head"]:
                        print(f"  {tid} 行{k[0]} 栏{k[1]} 占{len(g['extent'])}: {'〔' + g['head'] + '〕' if g['head'] else ''}{' ／ '.join(g['segs'][s] for s in sorted(g['segs']))}   ← {g['from']}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
