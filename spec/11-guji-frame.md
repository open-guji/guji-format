# guji-frame v0.1 规范：字框层（`NNN.frame.json`）

> 状态：**草案**（v0.1，2026-12-18，Sheldon 定方向：圈、方框等识别后，要能对一段字加标记；字本身仍写汉字），待评审。
> 格式标识：`https://open-guji.org/schema/frame/v0.1.json`
> Schema：[`schemas/guji_frame_v0.1.schema.json`](../schemas/guji_frame_v0.1.schema.json)
> 适用：book-text `original` 每章一份（有框的章才有），真源，存 main。总表见 [00](./00-总览.md)。
> 缘起：殿本《康熙字典》字头行有圈（圈里是「增」或笔画数），夹注里有八角书名框，第 3 册约 134 个圈、2205 个书名框。此前想过把圈内数字写成带圈数字 ⑮ 或 ○，被否：字要忠实写汉字，框是字外面的东西。

---

## 一、定位

- **框是标记，不是字。** 刻本上有些字被一个线框圈着：圆圈、方框、八角书名框。框里的字照常写进 [char](./02-guji-char.md)（汉字），框本身记在本层，作为**外挂在一段字上的标记**。
- 与 [entity](./05-guji-entity.md) 同一种做法：锚点用字格永久编号 `u`，附校验字 `text`；不往 char 里塞记号。
- 与专名层**正交**：书名框里的字同时是 `work` 专名，两层各记各的，允许重叠（entity 层自己内部不许重叠，见 05 §六）。
- 框的**几何**不进本层：阅读器按 [cord](./01-guji-cord.md) 里被框住各格（含叠格）的框推出外包轮廓去画；将来需要精确轮廓再加字段。
- 一格里叠着几个字（圈里上「十」下「五」）用 char 的**叠格** `.1/.2` 写，见 [02 §二](./02-guji-char.md)。叠格是字的位置，框是字外面的圈，两件事分开记。

## 二、文件结构

27 页 7 列第 5 格的圈十五（圈内上十下五）：

```json
{
  "$schema": "https://open-guji.org/schema/frame/v0.1.json",
  "book_id": "988mhdsvsz",
  "volume": 3,
  "frames": [
    {
      "id": "k00001", "kind": "circle", "role": "stroke_count", "text": "十五",
      "anchor": {"start": "27:7:5.1", "end": "27:7:5.2"},
      "u_start": 20431, "u_end": 20432,
      "source": "cv:frame_detect"
    },
    {
      "id": "k00002", "kind": "shuming", "text": "廣韻",
      "anchor": {"start": "27:7:9a", "end": "27:7:10a"},
      "u_start": 20440, "u_end": 20441,
      "source": "cv:frame_detect"
    }
  ]
}
```

对应的 char（叠格部分）：

```json
{"a": "27:7:5.1", "c": "十", "u": 20431}
{"a": "27:7:5.2", "c": "五", "u": 20432}
```

## 三、字段

### 3.1 顶层

| 字段 | 类型 | 必填 | 含义 | 取值 | 例 |
|---|---|---|---|---|---|
| `$schema` | string | 是 | 格式版本 | `https://open-guji.org/schema/frame/v0.1.json` | |
| `book_id` | string | 是 | 所属条目 id | 与同章 char 一致 | |
| `volume` | integer ≥1 | 是 | 册号 | 与同章 char 一致 | `3` |
| `frames` | array | 是 | 框条目 | 见 3.2；可以为空；数组顺序不限 | |

### 3.2 框条目（`frames[]`）

| 字段 | 类型 | 必填 | 含义 | 取值 | 例 |
|---|---|---|---|---|---|
| `id` | string | 是 | 条目编号，文件内唯一，发了不改、不复用 | `k` ＋五位数字 | `"k00001"` |
| `kind` | string | 是 | 框的形状 | 见 3.3 | `"circle"` |
| `text` | string | 是 | **校验字**：被框住的字 | 必须等于 `anchor.start`..`anchor.end` 各格的 `c` 按读序拼接 | `"十五"` |
| `anchor` | object | 是 | 起止格位（含两端） | `start`、`end` 都是格位 key（含叠格，见 [02 §二](./02-guji-char.md)）；`end` 在读序上不早于 `start` | `{"start": "27:7:5.1", "end": "27:7:5.2"}` |
| `u_start`、`u_end` | integer ≥1 | 是 | 起止格的字格永久编号，**以它为准**（[02 §4.10](./02-guji-char.md)） | 在同章 char 里存在；`anchor` 须指同一对格，冲突按 `u` 修 | `20431`、`20432` |
| `role` | string | 否 | 框的用意，给检索、阅读器用 | 只许 `circle` 用：`stroke_count`（圈里是笔画数）／`zeng`（圈里是「增」）。没有写＝普通框，不特殊处理 | `"stroke_count"` |
| `source` | string | 否 | 产出方 | `<类>:<名>`，同 punct（`cv:frame_detect`、`human:<人>`…） | `"cv:frame_detect"` |
| `note` | string | `kind: other` 必填 | 说明 | | |

不许有别的字段（schema `additionalProperties: false`）。

### 3.3 `kind`

| `kind` | 中文 | 形制 | 例 |
|---|---|---|---|
| `circle` | 圈 | 圆圈，框 1 格（可含叠格的 2–3 个字）；殿本字头行的圈 | 圈增、圈十五 |
| `shuming` | 书名框 | 八角细线框，框住夹注里一个小行内的 1–6 字，可跨列尾 | 廣韻、說文、前漢尹賞傳 |
| `square` | 方框 | 矩形线框 | |
| `other` | 其他 | 兜底，必须写 `note` | |

新增 `kind` 先改本规范和 schema（升版本）。

### 3.4 `role`

| `role` | 含义 | `text` 的样子 |
|---|---|---|
| `stroke_count` | 圈里是笔画数（殿本字头行，每组同画数的字头之前）。数值由 `text` 解出（十五＝15，二十＝20，廿一＝21） | 一…九、十、十一…十九、二十…（含廿、卅） |
| `zeng` | 圈里是「增」，标记此字头为增收字（以书的体例为准） | `增` |

**带 `role` 的框，里面的字不进全文检索，也不进「正文」的复制与朗读**：它们是版式记号，不是正文，同 [02 §4.7](./02-guji-char.md) 里图片格被检索跳过的道理。阅读器照原样画圈、显示汉字。

## 四、约束

1. **校验字**：`text` 与 char 逐字相符；不符为锚点漂移，按 [00 §四](./00-总览.md) 的 remap 处理。
2. **同一 `kind` 的框不许重叠**（同一个字不会同时在两个圈里）；**不同 `kind` 可以重叠**（书名框里的字也可以在别的框里，较少见）。
3. 框是连续一段：`u_start`、`u_end` 之间在读序上的所有格都被框住，不能挖洞。
4. `circle` 通常只框 1 个格号（含它的叠格），超过就是误检，校验器给警告，不拦。
5. `role` 只能配 `circle`（schema 强制）；`kind: other` 必带 `note`（schema 强制）。
6. 与 entity 的 `work` 专名：书名框与 `work` 实体起止常相同，**不强制一致**（框是刻本事实，专名是整理判断）；不一致时校验器只报告。

## 五、版本与维护

- 本层**不编内容版本**（同 norm、fig）；改框不升任何版本线，也不影响 char 的文本线。
- 框的产出：open-guji-cv 的页级找框（`frame_detect`）给出每个框盖住哪些格（cv 工作格式里的 `in_frame: {kind, group, pos, n}`），导出时按组写成一条；人工可增、删、改。
- 圈内文字的识别走封闭小词表（一…九、十、廿、卅、增），识出的字写进 char（含叠格），框写进本层；两边由同一次导出保证一致。
- 删了 char 里被框的格：对应框条目同批删除或改锚点；`u` 在 `u_retired` 里的框条目一律失效，校验器报错。

## 六、阅读器与派生

- **阅读器**：读 char＋cord＋frame，在被框各格外画圈／八角框／方框；悬停可显示「圈：笔画数 15」之类。`role` 的框默认淡显并跳过检索。
- **lines.md**：不变（只有字）。
- **rich.md**：框的记法由 [03 guji-markdown](./03-guji-markdown.md) 另行定（草案：`:kuang[十五]{kind=circle role=stroke_count}`），本篇不规定；定之前 rich 不输出框。
- **导出**：对外的纯文本导出遇 `role` 框默认剔除其中的字（可选保留，写成「〔圈：十五〕」），其余框只输出里面的字。

## 七、校验

- schema：`schemas/guji_frame_v0.1.schema.json`。
- 逻辑检查（book-text 校验器，另提）：① `u_start`、`u_end` 在 char 里存在且 `anchor` 与之同格；② `text` 等于 char 拼接；③ 同 `kind` 不重叠；④ 叠格的 `.n` 编号连续（见 02 §二）；⑤ `role: stroke_count` 的 `text` 能解成 1–60 的整数。

## 八、尚未定的事

- 圈外轮廓（偏心、断线）要不要进文件：现阶段不要。
- `stroke_count` 里的数值是**部外画**还是**总画**：待在第 3 册样本上量清，量清后在本篇补一句，不影响格式。
- 其他书（如其他字典）出现的新框形（双圈、菱形等）按 3.3 的办法增 `kind`。
