# guji-cord v0.2 规范：字框坐标（`NNN.cord.json`）

> 状态：正式（v0.1，2026-10-06 用户定；2026-10-09 补到字段级，overview#497；**v0.2 2026-10-23 增 `marks` kind `figure`（插图块）**，GUJI-737 Sheldon 评审通过，见 §3.6）
> 格式标识：`https://open-guji.org/schema/cord/v0.2.json`（v0.1 文件原样仍合法；用了 `figure` 就要写 v0.2）
> Schema：[`schemas/guji_cord_v0.2.schema.json`](../schemas/guji_cord_v0.2.schema.json)（v0.1：[`guji_cord_v0.1.schema.json`](../schemas/guji_cord_v0.1.schema.json)）
> 适用：book-text `original` 每章一份，存 main，网站图文对读用。总表见 [00](./00-总览.md)。

---

## 一、定位

- **只记几何，不记字**：每一格在书影上的像素框，按格位 key（见 [02 §二](./02-guji-char.md)）挂到 char 上。要知道这一格是什么字，查 char。格（`cells[]`）里**不得**出现 `c`、`char`、`text` 字段（schema 强制）。
- 坐标用 IIIF Canvas 像素空间：`[x, y, w, h]`，左上原点，单位像素，可以是小数。
- 由 open-guji-cv 切分产出。**不跟踪内容版本**，来源记在每页的 `producers`。
- cv 内部的富信息（OCR 多候选、置信度、定字途径、人审状态）是 cv 的工作格式，**不进 book-text**；拿不准的字的候选进 [decision](./08-guji-decision.md)。

## 二、文件结构

```jsonc
{
  "$schema": "https://open-guji.org/schema/cord/v0.1.json",
  "book_id": "96mid1ogzk",
  "volume": 2,
  "pages": [
    {
      "page": 3,
      "image": {"width": 2345, "height": 3122, "sha256": "5e901f…"},
      "canvas": {"id": "https://data.kaiyuanguji.com/iiif/96mid1ogzk/canvas/02/0003", "seq": "0003", "width": 2345, "height": 3122},
      "producers": {"cv": {"tool": "open-guji-cv", "rev": "4a9c397602", "pipeline": "keben_body_v2",
                           "steps": {"border_detect": "3e33b13", "seed_admit": "4a9c397602"},
                           "products_sha": {"border_detect": "14f1c5…"},
                           "snapshot": "guji-workspace snap/96mid1ogzk/vol03"}},
      "regions": [{"id": "r1", "kind": "body", "box": [343, 335, 1692, 2482], "rules": [[[2059, 327], [2011, 2804]]]}],
      "columns": [{"col": 1, "kind": "body", "box": [1815, 335, 220, 2482]}],
      "cells":   [{"a": "3:1:1", "box": [1862, 332, 163, 128]}],
      "marks":   [{"kind": "blank", "id": "mybdqf2vsyn", "col": 1, "slot": 14, "box": [1816, 1999, 197, 98]},
                  {"kind": "excluded", "id": "modw2um5ue5", "col": 1, "slot": 9, "box": [1827, 1379, 194, 159], "note": "排除名单·非字（墨污/切坏）"}]
    }
  ]
}
```

## 三、字段

### 3.1 顶层

| 字段 | 类型 | 必填 | 含义 | 取值 | 例 |
|---|---|---|---|---|---|
| `$schema` | string | 是 | 格式版本 | `https://open-guji.org/schema/cord/v0.2.json`；没用 `figure` 的文件也可以照旧写 `…/cord/v0.1.json` | |
| `book_id` | string | 是 | 所属条目 id（book-index 的 Book 或 Work id） | 等于条目目录名 | `"96mid1ogzk"` |
| `volume` | integer ≥1 | 是 | 册号 | 等于 index.json 该章的 `n`，等于文件名 `NNN` 的数值 | `2` |
| `pages` | array | 是 | 每页一项，按 `page` 升序 | 见 3.2 | |

### 3.2 页（`pages[]`）

| 字段 | 类型 | 必填 | 含义 | 取值 | 例 |
|---|---|---|---|---|---|
| `page` | integer ≥1 | 是 | 本册扫描图顺序号 | 从 1 起；等于 char 格位 key 的「页」、IIIF canvas 的 `seq` 数值 | `3` |
| `image` | object | 否 | 本页所用图片 | `width`、`height`（像素）、`sha256`（图片文件的 SHA-256，十六进制） | 见上 |
| `canvas` | object | 是 | IIIF canvas | `id`（必填，`https://data.kaiyuanguji.com/iiif/<book_id>/canvas/<册号两位>/<page 四位>`）、`seq`（四位页号字符串）、`width`、`height` | 见上 |
| `producers` | object | 否 | 本页由谁产出 | 键为产出方；现只有 `cv`：`tool`（固定 `open-guji-cv`）、`rev`（cv 提交号）、`pipeline`（流水线名）、`steps`（各步骤的提交号）、`products_sha`（各步骤产物的 SHA-256）、`snapshot`（guji-workspace 快照名） | 见上 |
| `regions` | array | 否 | 版面区域 | 见 3.3；封面、扉页没测出版框时可以没有 | |
| `columns` | array | 否 | 每列的框 | 见 3.4 | |
| `cells` | array | 是 | 每格的框 | 见 3.5；可以为空数组 | |
| `marks` | array | 否 | 非字元素 | 见 3.6 | |

### 3.3 区域（`regions[]`）

| 字段 | 类型 | 必填 | 含义 | 取值 |
|---|---|---|---|---|
| `id` | string | 否 | 页内区域编号 | `r1`、`r2`… |
| `kind` | string | 是 | 区域类别 | `body` 正文版框／`banxin` 版心／`margin` 天头地脚。现有数据只有 `body` |
| `box` | box | 是 | 区域外框 | `[x, y, w, h]`；测不出版框的区域不收（不写 `null`） |
| `rules` | array | 否 | 界行（竖线），每条是一条折线 `[[x1, y1], [x2, y2], …]` | 从右往左排 |

### 3.4 列（`columns[]`）

| 字段 | 类型 | 必填 | 含义 | 取值 |
|---|---|---|---|---|
| `col` | integer ≥1 | 是 | 列号 | 与 char 的列号一致：页内从右往左，从 1 起；版心列、空列也占号 |
| `kind` | string | 否 | 列类别 | `body`（正文列）／`banxin`／`blank`。现有数据全是 `body` |
| `box` | box | 是 | 列框 | |

cord 收**全部**列框，包括没有字的列；char 只收有字的列和显式标 `kind: blank` 的列。

### 3.5 格（`cells[]`）

| 字段 | 类型 | 必填 | 含义 | 取值 | 例 |
|---|---|---|---|---|---|
| `a` | string | 是 | 格位 key | 必须在同章 char 里存在；正则 `^\d+:\d+:-?[1-9]\d*(?:[ab]{1,2})?(?:\.[1-9])?$`（v0.3 起子列最多两个字母；v0.4 起可带叠格后缀 `.1`–`.9`，同一格里上下叠的几个字各有一框，框自上而下排、互不重叠、都落在该格范围内，见 [02 §二](./02-guji-char.md)） | `"3:4:6a"` |
| `box` | box | 是 | 该格的像素框 | | `[1862, 332, 163, 128]` |
| ~~`id`~~ | — | **已删**（v0.2，2026-11-25 起不许有） | 原稳定框 id。两次切分同一格约 6% 对不上、手补格没有，已由 char 的字格永久编号 `u` 取代（[02 §4.10](./02-guji-char.md)）；cord 的格对 char 一律按 `a`，跨切分的身份看 char 的 `u` | — | — |

| `cut` | object | 否（2026-12-29 起） | 该格的上下切缝 | `{"t": [[x, y], …], "b": [[x, y], …]}`：`t` 上缝、`b` 下缝，各 2–24 点，左上原点页坐标（与 `box` 同一套），从左到右、x 严格递增，可带 1 位小数；左右两边是直边（连两条缝的端点）。只有上或下至少一边是折线的格才写，直的那边写两端点。见下文 | `{"t": [[1862, 334], [1940, 340.5], [2025, 333]], "b": [[1862, 460], [2025, 460]]}` |

不得有 `c`／`char`／`text`。

**`cut` 与 `box` 的关系。** `box` 是字的墨框（cv cell_shrink 收紧后），`cut` 是切分时把这一格和上下邻格分开的那两条线（cv row_segment 的折线缝，导出时经列图逆映射换到页坐标）。所以 `cut` 围出的范围一般比 `box` 宽。上下两字笔画交错、直线切不开时 cv 用折线；网站审阅卡把它画成切缝，读者「调整切分」从它起步（不带 `cut` 的格就从 `box` 起步）。不认 `cut` 的工具忽略它即可，`box` 照旧是该格的框。

### 3.6 非字元素（`marks[]`）

| 字段 | 类型 | 必填 | 含义 | 取值 |
|---|---|---|---|---|
| `kind` | string | 是 | 类别 | `blank` 版式留白格（挪抬、低格留出的空格）／`seal` 印章／`excluded` 切出来但不是字（墨污、切坏）／`figure` 插图块（v0.2；图片格的框不在这里，照旧在 `cells[]`） |
| `box` | box | 是 | 像素框 | |
| `id` | string | 否 | 标记框 id | cv 生成的 base36 短串 |
| `col` | integer | 否 | 所在列 | `blank`、`excluded` 有 |
| `slot` | integer | 否 | 列内几何格序 | 与格位 key 的「格」同一数法 |
| `occludes` | array of string | 否 | 印章压住的格位 key | 只 `seal` 用 |
| `note` | string | 否 | 说明 | `excluded` 现写「排除名单·非字（墨污/切坏）」 |
| `fig` | string | `figure` 必填，别的 kind 不许有 | 图 id，等于 char 图列的 `fig`，在同章 [fig.json](./09-guji-fig.md) 里有 | `[a-z0-9][a-z0-9-]*` |
| `span` | integer ≥1 | 否，只 `figure` 用 | 占几列，等于 char 图列的 `span` | |

`figure` 另须有 `col`（等于 char 图列的 `col`）。印章（`seal`）第一版阅读器不显示（Sheldon 2026-10-23 定）。

## 四、校验

- cord 每个 `cells[].a` 都在同章 char 里有；char 里的格可以暂时没有框（还没切到）。
- 页号、列号与 char 一致；`volume`、`book_id` 与 char 一致。
- 同一页内 `a` 不重复；`cells` 不许有 `id`（2026-11-25 起）；`marks` 的 `id` 在全章不重复。
- `marks.figure` 的 `fig`、`col`、`span`、`box` 与 char 图列、fig.json 对得上（book-text F-OV-13，见 [09 §七](./09-guji-fig.md)）。
- 叠格（`.n`）的框：同一格号下的各框按 `.1`→`.2` 自上而下排列，互不重叠；其外包框就是该格的几何范围。
- 改动 cord 不升任何版本线；cord 格位变了，说明 char 的格位也变了，按 [00 §三](./00-总览.md) 走 char 那一行。

## 五、上一版 → 本版的变化（v0.1 → v0.2，2026-10-23，GUJI-737）

- `marks[].kind` 新增 `figure`（插图块），配 `fig`（必填）、`col`（必填）、`span`（可选）；`fig`、`span` 只许 `figure` 用（schema 强制）。
- schema 补列了 v0.1 文本里已有的 `id`、`note` 两个键（v0.1 schema 本来就不拦未列出的键，不算改约束）。
- 其余不变；v0.1 文件原样是合法的 v0.2 文件。不认 `figure` 的旧工具把它当一个不认识的非字元素，不出错。

## 六、v0.3 → v0.4（2026-12-18，Sheldon 定方向）

- 格位 key 增可选叠格后缀 `.1`–`.9`，与 char v0.8 同步（[02 §二](./02-guji-char.md)）。只有含叠格的章写 v0.4；v0.1–v0.3 文件原样合法。

## 七、`cells[].cut`（2026-12-29，可选，不升版）

- 格加可选键 `cut`（上下切缝折线），由 guji-manager 导出（`formats/cut_lines.py`）在 cv 切行有折线缝的格上写，见 §3.5。
- 只是多一个可选键，schema 不拦未列出的键，不升 cord 版本；没有折线的格、旧文件都不受影响。
- 用途：网站待审卡显示切缝、读者调整切分（设计稿 kaiyuanguji-web `docs/审阅卡切分调整-设计.md`）。
