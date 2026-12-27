#!/usr/bin/env python3
"""表格：schema 管不到的约束，外加「印本位置 → 整表 → 现代行列」的参考实现。规则出处：spec/12-表格.md。

  python3 scripts/check-tables.py                                   查 examples/spec-samples/tables/ 下全部样例（CI 用）
  python3 scripts/check-tables.py 目录 [--show]                     查一个目录（char.json，可有 cord.json、punct.json）；--show 打印现代排法
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Bad(ValueError):
    pass


def col_id(tab, pos):
    """表格短行的列号：第一位是页内第几块，后面每两位依次是表格行、表格列、行。"""
    return tab * 1000000 + pos[0] * 10000 + pos[1] * 100 + pos[2]


def printed(pg):
    """一页 → {tab: {"size", "todo", "cells": {(表格行, 表格列): {"span": (行, 列), "lines": [短行…]}}}}，合并格只留右上角。"""
    out, p = {}, pg["page"]
    for t in pg.get("tables", []):
        if t["tab"] in out:
            raise Bad(f"p{p}: 第 {t['tab']} 块表重复")
        ns, nt = t["size"]
        cells, taken = {}, {}
        for m in t.get("merge", []):
            (s, k), (a, b) = m["at"], m["span"]
            if s + a - 1 > ns or k + b - 1 > nt:
                raise Bad(f"p{p}: 合并格 {m['at']} 超出 {ns}×{nt}")
            for x in range(s, s + a):
                for y in range(k, k + b):
                    if (x, y) in taken:
                        raise Bad(f"p{p}: 单元格 {(x, y)} 被两个合并格占用")
                    taken[x, y] = (s, k)
            cells[s, k] = {"span": (a, b), "lines": []}
        for x in range(1, ns + 1):
            for y in range(1, nt + 1):
                if (x, y) not in taken:
                    cells[x, y] = {"span": (1, 1), "lines": []}
        out[t["tab"]] = {"size": (ns, nt), "todo": t.get("todo", False), "cells": cells}
    for c in pg["columns"]:
        if c.get("kind") != "table":
            continue
        where = f"p{p} 列 {c['col']}"
        if c["tab"] not in out:
            raise Bad(f"{where}: 本页没有第 {c['tab']} 块表")
        if c["col"] != col_id(c["tab"], c["pos"]):
            raise Bad(f"{where}: 列号与 pos {c['pos']} 对不上，应为 {col_id(c['tab'], c['pos'])}")
        at = tuple(c["pos"][:2])
        if at not in out[c["tab"]]["cells"]:
            raise Bad(f"{where}: {at} 超出表格，或落在合并格里面（应写右上角）")
        out[c["tab"]]["cells"][at]["lines"].append(c)
        for x in c["cells"]:
            if x["a"].split(":")[:2] != [str(p), str(c["col"])]:
                raise Bad(f"{where}: 格位 {x['a']} 不属于这一短行")
    for tab, t in out.items():
        for at, c in t["cells"].items():
            n = [x["pos"][2] for x in c["lines"]]
            if sorted(n) != list(range(1, len(n) + 1)):
                raise Bad(f"p{p} 第 {tab} 块 {at}: 格内行号应从 1 起连续（空行写 cells: []），现为 {n}")
            if n and not max(c["lines"], key=lambda x: x["pos"][2])["cells"]:
                raise Bad(f"p{p} 第 {tab} 块 {at}: 最左一行是空行，不用记")
    return out


def tabs(char):
    """从格内空行推出制表符（12 §五）：→ (标点条目, [拿不准的格])。
    同一竖栏里，至少两格在空行之后从同一行号起头，那个行号就是一个制表位；到第 k 个制表位要 k 个制表符。"""
    out, odd = [], []
    for pg in char["pages"]:
        for tab, t in printed(pg).items():
            runs = {}                              # 竖栏 → [(空行后起头的行号, 格, 短行序号, 按行号排的短行)]
            for (s, k), c in t["cells"].items():
                ls = sorted(c["lines"], key=lambda x: x["pos"][2])
                for i, x in enumerate(ls):
                    if i and x["cells"] and not ls[i - 1]["cells"]:
                        runs.setdefault(s, []).append((x["pos"][2], (s, k), i, ls))
            for s, rs in runs.items():
                n = [r[0] for r in rs]
                stops = sorted({x for x in n if n.count(x) > 1})
                done = {}
                for start, at, i, ls in sorted(rs, key=lambda r: (r[1], r[0])):
                    if start not in stops:
                        odd.append((pg["page"], tab, at))
                        continue
                    need = stops.index(start) + 1 - done.get(at, 0)
                    done[at] = stops.index(start) + 1
                    prev = [y for y in ls[:i] if y["cells"]]
                    x = prev[-1]["cells"][-1] if prev else ls[i]["cells"][0]
                    out.append({"mark": "\t" * need, "kind": "tab", "pos": "after" if prev else "before", "anchor": x["a"], "u": x["u"], "pre_char": x["c"]})
    return out, odd


def resolve(char):
    """→ {id: {"grid": {(S, T): 单元格}, "size": (S 数, T 数)}}。S、T 是整表的表格行、表格列。
    单元格：span、segs（{段: [字格…]}，字格带 page）、from（[(页, 块, 表格行, 表格列)…]）、todo。"""
    pages = {pg["page"]: printed(pg) for pg in char["pages"]}
    out, used = {}, {}
    for tb in char.get("tables", []):
        tid = tb["id"]
        if tid in out:
            raise Bad(f"表 {tid} 重复")
        grid, last = {}, 0
        whole = {}
        for m in tb.get("merge", []):
            (s, k), (a, b) = m["at"], m["span"]
            for x in range(s, s + a):
                for y in range(k, k + b):
                    if (x, y) in whole:
                        raise Bad(f"{tid}: 整表位置 {(x, y)} 被两个 merge 占用")
                    whole[x, y] = (s, k)

        def put(key, extent, src, chars, todo):
            for e in list(extent):
                if e in whole:
                    key = whole[e]
            g = grid.setdefault(key, {"extent": set(), "from": [], "segs": {}, "todo": False})
            g["extent"] |= extent
            g["from"].append(src)
            g["todo"] |= todo
            for seg, x in chars:
                g["segs"].setdefault(seg, []).append(x)

        for i, part in enumerate(tb["parts"]):
            p, tab = part["page"], part.get("tab", 1)
            where = f"{tid} 第 {i + 1} 块（p{p}:{tab}）"
            if p not in pages or tab not in pages[p]:
                raise Bad(f"{where}: char 里没有这块表")
            if (p, tab) in used:
                raise Bad(f"{where}: 已经属于 {used[p, tab]}")
            used[p, tab] = tid
            frag = pages[p][tab]
            ns, nt = frag["size"]
            hs = part.get("head_seg")
            if part.get("join") and i == 0 and "prev" not in tb:
                raise Bad(f"{where}: 第一块不能 join（跨册的要写 prev）")
            first = max(last, 1) if part.get("join") else last + 1
            if hs:
                first += 1                       # 抽出来的表头占前一个表格行
            strips = part.get("strips") or list(range(first, first + ns))
            tiers = part.get("tiers") or list(range(1, nt + 1))
            for name, arr, n in (("strips", strips, ns), ("tiers", tiers, nt)):
                if len(arr) != n:
                    raise Bad(f"{where}: {name} 有 {len(arr)} 项，这块表印了 {n}")
                nz = [x for x in arr if x]
                if nz != sorted(nz):
                    raise Bad(f"{where}: {name} 须不减")
            if hs and strips[0] < 2:
                raise Bad(f"{where}: head_seg 前面没有位置放表头")
            last = max([last] + strips)
            for (s, k), c in frag["cells"].items():
                ext = {(S, T) for S in strips[s - 1:s - 1 + c["span"][0]] for T in tiers[k - 1:k - 1 + c["span"][1]] if S and T}
                if not ext:
                    continue
                key = min(ext)
                chars = [(x.get("seg", 1), {**x, "page": p}) for ln in c["lines"] for x in ln["cells"]]
                src = (p, tab, s, k)
                if hs and s == 1:
                    put((key[0] - 1, key[1]), {(S - 1, T) for S, T in ext if S == key[0]}, src, [x for x in chars if x[0] == hs], frag["todo"])
                    chars = [x for x in chars if x[0] != hs]
                put(key, ext, src, chars, frag["todo"])
        seen = {}
        for key, g in grid.items():              # 拼起来须是以 key 为角的实心矩形，互不重叠
            ss, ts = zip(*g["extent"])
            g["span"] = (max(ss) - min(ss) + 1, max(ts) - min(ts) + 1)
            if key != (min(ss), min(ts)) or len(g["extent"]) != g["span"][0] * g["span"][1]:
                raise Bad(f"{tid} {key}: 拼起来不是矩形 {sorted(g.pop('extent'))}")
            for e in g.pop("extent"):
                if e in seen:
                    raise Bad(f"{tid}: 整表位置 {e} 同时属于 {seen[e]} 和 {key}")
                seen[e] = key
        for m in tb.get("merge", []):
            if tuple(m["at"]) not in grid or grid[tuple(m["at"])]["span"] != tuple(m["span"]):
                raise Bad(f"{tid}: merge {m} 有一部分没有印")
        out[tid] = {"grid": grid, "size": (max(s for s, _ in seen), max(t for _, t in seen))}
    return out


def modern(tb, res):
    """整表 → 现代排法：{"rows", "cols", "cells": {(行, 列): {rowspan, colspan, th, segs, from, todo}}, "missing"}。
    row=strip（缺省）：表格行→现代的行，表格列→现代的列；row=tier 对调。missing 是没有印的位置（不是空格）。"""
    flip = tb.get("row", "strip") == "tier"
    h = tb.get("head", {})
    S, T = res["size"]
    f = (lambda s, t: (t, s)) if flip else (lambda s, t: (s, t))
    cells, cover = {}, set()
    for (s, t), g in res["grid"].items():
        rs, cs = f(*g["span"])
        r, c = f(s, t)
        cells[r, c] = {"rowspan": rs, "colspan": cs, "th": s <= h.get("strips", 0) or t <= h.get("tiers", 0),
                       "segs": [g["segs"][k] for k in sorted(g["segs"])], "from": g["from"], "todo": g["todo"]}
        cover |= {(r + i, c + j) for i in range(rs) for j in range(cs)}
    rows, cols = f(S, T)
    miss = [(r, c) for r in range(1, rows + 1) for c in range(1, cols + 1) if (r, c) not in cover]
    return {"rows": rows, "cols": cols, "cells": cells, "missing": miss}


def text(cell):
    """一格的文字：小字用〈〉括起，段与段之间用 ／。"""
    out = []
    for seg in cell["segs"]:
        s, note = "", False
        for x in seg:
            n = x.get("lane", "main") != "main"
            s += ("〈" if n else "〉") if n != note else ""
            s, note = s + x["c"], n
        out.append(s + ("〉" if note else ""))
    return "／".join(out)


def check_cord(char, cord):
    q = {pg["page"]: pg for pg in cord["pages"]}
    for pg in char["pages"]:
        c = q.get(pg["page"])
        if not c:
            continue
        pr, have = printed(pg), {t["tab"]: t for t in c.get("tables", [])}
        if have and set(have) != set(pr):
            raise Bad(f"p{pg['page']}: cord 与 char 的表格块对不上")
        for tab, t in have.items():
            at = [tuple(x["at"]) for x in t["cells"]]
            if set(at) != set(pr[tab]["cells"]) or len(set(at)) != len(at):
                raise Bad(f"p{pg['page']} 第 {tab} 块: cord 的单元格与 char 对不上")
        extra = {x["a"] for x in c["cells"]} - {x["a"] for k in pg["columns"] for x in k["cells"]}
        if extra:
            raise Bad(f"p{pg['page']}: cord 有 char 没有的格 {sorted(extra)[:3]}")


def check_dir(d):
    load = lambda n: json.load(open(os.path.join(d, n), encoding="utf-8"))
    has = lambda n: os.path.exists(os.path.join(d, n))
    char = load("char.json")
    us = [x["u"] for pg in char["pages"] for c in pg["columns"] for x in c["cells"]]
    if len(set(us)) != len(us) or max(us) > char["u_max"]:
        raise Bad("u 重复或超过 u_max")
    res = resolve(char)
    if has("cord.json"):
        check_cord(char, load("cord.json"))
    if has("punct.json"):
        key = lambda ps: {(x["u"], x["pos"]): (x["mark"], x["anchor"], x["pre_char"]) for x in ps}
        have, want = key([x for x in load("punct.json")["punctuations"] if x.get("kind") == "tab"]), key(tabs(char)[0])
        if have != want:
            raise Bad(f"制表符与格内空行对不上：{sorted(set(have.items()) ^ set(want.items()))[:3]}")
    return {tb["id"]: modern(tb, res[tb["id"]]) for tb in char.get("tables", [])}


def main(argv):
    show = "--show" in argv
    dirs = [a for a in argv if a != "--show"]
    base = os.path.join(ROOT, "examples", "spec-samples", "tables")
    want_bad = [] if dirs else sorted(glob.glob(os.path.join(base, "invalid", "*", "")))
    dirs = dirs or [d for d in sorted(glob.glob(os.path.join(base, "*", ""))) if os.path.basename(d[:-1]) != "invalid"]
    fail = 0
    for d in dirs:
        name = os.path.basename(d.rstrip("/"))
        try:
            for tid, m in check_dir(d).items():
                full = sum(any(c["segs"]) for c in m["cells"].values())
                print(f"✓ {name} {tid}: 现代 {m['rows']} 行 × {m['cols']} 列，有字 {full} 格" + (f"，没有印的 {len(m['missing'])} 格" if m["missing"] else ""))
                if show:
                    for r in range(1, m["rows"] + 1):
                        row = []
                        for c in range(1, m["cols"] + 1):
                            x = m["cells"].get((r, c))
                            if x:
                                row.append(("!" if x["th"] else "") + (text(x) or "_") + (f"{{{x['rowspan']}×{x['colspan']}}}" if (x["rowspan"], x["colspan"]) != (1, 1) else ""))
                            else:
                                row.append("·" if (r, c) in m["missing"] else "^")
                        print("  " + " | ".join(row))
        except Bad as e:
            print(f"✗ {name}: {e}")
            fail += 1
    for d in want_bad:
        try:
            check_dir(d)
        except Bad as e:
            print(f"✓ 该拦的拦住了 {os.path.basename(d[:-1])}: {e}")
        else:
            print(f"✗ 该拦的没拦住 {d}")
            fail += 1
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
