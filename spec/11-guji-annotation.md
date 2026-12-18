# guji-annotation v0.1 规范：标注层（`NNN.annotation.json`）

> 状态：**草案**（v0.1，2026-12-18，Sheldon 定方向：圈、方框等识别后，要能对一段字加标记，字本身仍写汉字；同日改为更一般的「标注」，框只是其中一个 `type`），待评审。
> 格式标识：`https://open-guji.org/schema/annotation/v0.1.json`
> Schema：[`schemas/guji_annotation_v0.1.schema.json`](../schemas/guji_annotation_v0.1.schema.json)
> 适用：book-text `original` 每章一份（有标注的章才有，章条目写 `annotation_file`，见 [07 §3.3](./07-book-text-条目布局.md)），真源，存 main。总表见 [00](./00-总览.md)。
> 缘起：殿本《康熙字典》字头行有圈（圈里是「增」或笔画数），夹注里有八角书名框，第 3 册约 134 个圈、2205 个书名框。此前想过把圈内数字写成带圈数字 ⑮ 或 ○，被否：字要忠实写汉字，框是字外面的东西。

---

## 一、定位

- **标注是外挂在一段字上的标记，不是字。** 字照常写进 [char](./02-guji-char.md)（汉字）；刻本上「附在这段字上」的东西（线框、圈、将来的圈点、批注等）记在本层。
- 做法同 [entity](./05-guji-entity.md)：锚点用字格永久编号 `u`，附校验字 `text`；不往 char 里塞记号。
- **本层是通用壳**：每条标注有 `type`（大类）、`kind`（形态）、可选 `role`（用意）。`type` 由本规范登记（§三·3），现在只登记了 `frame`（框）；新类型加进登记表、改 schema 即可，不动 char。
- 与专名层**正交**：书名框里的字同时是 `work` 专名，两层各记各的，允许重叠（entity 层自己内部不许重叠，见 05 §六）。标点仍在 punct 层。
- 几何不进本层：阅读器按 [cord](./01-guji-cord.md) 里被标注各格（含叠格）的框推出外包轮廓去画；将来需要精确轮廓再加字段。
- 一格里叠着几个字（圈里上「十」下「五」）用 char 的**叠格** `.1/.2` 写，见 [02 §二](./02-guji-char.md)。叠格是字的位置，标注是字外面的东西，两件事分开记。

## 二、文件结构

27 页 7 列第 5 格的圈十五（圈内上十下五）与夹注里的书名框：

```json
{
  "$schema": "https://open-guji.org/schema/annotation/v0.1.json",
  "book_id": "988mhdsvsz",
  "volume": 3,
  "annotations": [
    {
      "id": "n00001", "type": "frame", "kind": "circle", "role": "stroke_count", "text": "十五",
      "anchor": {"start": "27:7:5.1", "end": "27:7:5.2"},
      "u_start": 20431, "u_end": 20432,
      "source": "cv:frame_detect"
    },
    {
      "id": "n00002", "type": "frame", "kind": "shuming", "text": "廣韻",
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
| `$schema` | string | 是 | 格式版本 | `https://open-guji.org/schema/annotation/v0.1.json` | |
| `book_id` | string | 是 | 所属条目 id | 与同章 char 一致 | |
| `volume` | integer ≥1 | 是 | 册号 | 与同章 char 一致 | `3` |
| `annotations` | array | 是 | 标注条目 | 见 3.2；可以为空；数组顺序不限 | |

### 3.2 标注条目（`annotations[]`）

| 字段 | 类型 | 必填 | 含义 | 取值 | 例 |
|---|---|---|---|---|---|
| `id` | string | 是 | 条目编号，文件内唯一，发了不改、不复用 | `n` ＋五位数字 | `"n00001"` |
| `type` | string | 是 | 大类 | 登记表见 3.3，白名单之外不许写 | `"frame"` |
| `kind` | string | 是 | 该大类下的形态 | 取值随 `type`，见 3.3 | `"circle"` |
| `role` | string | 否 | 用意，给检索、阅读器用 | 取值随 `type`＋`kind`，见 3.3；不写＝普通标注，不特殊处理 | `"stroke_count"` |
| `text` | string | 是 | **校验字**：被标注的字 | 必须等于 `anchor.start`..`anchor.end` 各格的 `c` 按读序拼接 | `"十五"` |
| `anchor` | object | 是 | 起止格位（含两端） | `start`、`end` 都是格位 key（含叠格，见 [02 §二](./02-guji-char.md)）；`end` 在读序上不早于 `start` | `{"start": "27:7:5.1", "end": "27:7:5.2"}` |
| `u_start`、`u_end` | integer ≥1 | 是 | 起止格的字格永久编号，**以它为准**（[02 §4.10](./02-guji-char.md)） | 在同章 char 里存在；`anchor` 须指同一对格，冲突按 `u` 修 | `20431`、`20432` |
| `source` | string | 否 | 产出方 | `<类>:<名>`，同 punct（`cv:frame_detect`、`human:<人>`…） | `"cv:frame_detect"` |
| `note` | string | `kind: other` 必填；别处可选 | 说明 | | |

不许有别的字段（schema `additionalProperties: false`）。某个 `type` 将来要带自己的数据（如批注的正文），在登记表里为它加字段，不让条目自由扩。

### 3.3 `type` 登记表

**现在只登记一个：**

| `type` | 中文 | 是什么 |
|---|---|---|
| `frame` | 框 | 刻本上圈住一段字的线框 |

**`frame` 的 `kind`：**

| `kind` | 中文 | 形制 | 例 |
|---|---|---|---|
| `circle` | 圈 | 圆圈，框 1 格（可含叠格的 2–3 个字）；殿本字头行的圈 | 圈增、圈十五 |
| `shuming` | 书名框 | 八角细线框，框住夹注里一个小行内的 1–6 字，可跨列尾 | 廣韻、說文、前漢尹賞傳 |
| `square` | 方框 | 矩形线框 | |
| `other` | 其他 | 兜底，必须写 `note` | |

**`frame` 的 `role`（只许 `kind: circle` 用）：**

| `role` | 含义 | `text` 的样子 |
|---|---|---|
| `stroke_count` | 圈里是笔画数（殿本字头行，每组同画数的字头之前）。数值由 `text` 解出（十五＝15，二十＝20，廿一＝21） | 一…九、十、十一…十九、二十…（含廿、卅） |
| `zeng` | 圈里是「增」，标记此字头为增收字（以书的体例为准） | `增` |

**带 `role` 的标注，里面的字不进全文检索，也不进「正文」的复制与朗读**：它们是版式记号，不是正文，同 [02 §4.7](./02-guji-char.md) 里图片格被检索跳过的道理。阅读器照原样显示汉字并画出标注。

**预留（尚未登记，要用时先改本规范和 schema）：** `seal`（印）、`emphasis`（圈点、侧点）、`note`（眉批、旁注、行间批——它们自己有正文，要先定正文放哪）、`strike`（涂抹）、`ruby`（注音）。新增 `type` 同时登记它的 `kind`、`role` 和渲染方式。

## 四、约束

1. **校验字**：`text` 与 char 逐字相符；不符为锚点漂移，按 [00 §四](./00-总览.md) 的 remap 处理。
2. **同一 `type`＋`kind` 的标注不许重叠**（同一个字不会同时在两个圈里）；**不同 `type` 或 `kind` 可以重叠**。
3. 标注是连续一段：`u_start`、`u_end` 之间在读序上的所有格都被覆盖，不能挖洞。
4. `frame` 的 `circle` 通常只框 1 个格号（含它的叠格），超过就是误检，校验器给警告，不拦。
5. `role` 只能配 `frame`＋`circle`；`kind: other` 必带 `note`（schema 强制）。
6. 与 entity 的 `work` 专名：书名框与 `work` 实体起止常相同，**不强制一致**（框是刻本事实，专名是整理判断）；不一致时校验器只报告。

## 五、版本与维护

- 本层**不编内容版本**（同 norm、fig）；改标注不升任何版本线，也不影响 char 的文本线。
- `frame` 的产出：open-guji-cv 的页级找框（`frame_detect`）给出每个框盖住哪些格（cv 工作格式里的 `in_frame: {kind, group, pos, n}`），导出时按组写成一条；人工可增、删、改。
- 圈内文字的识别走封闭小词表（一…九、十、廿、卅、增），识出的字写进 char（含叠格），标注写进本层；两边由同一次导出保证一致。
- 删了 char 里被标注的格：对应条目同批删除或改锚点；`u` 在 `u_retired` 里的条目一律失效，校验器报错。

## 六、阅读器与派生

- **阅读器**：读 char＋cord＋annotation，按 `type`／`kind` 画出标注（框：圈、八角框、方框）；悬停可显示「圈：笔画数 15」之类。带 `role` 的默认淡显并跳过检索。不认识的 `type` 一律忽略，只显示字。
- **lines.md**：不变（只有字）。
- **rich.md**：标注写成 `:ann[十五]{type=frame kind=circle role=stroke_count}`（2026-12-18 定，见 [03 §四·8](./03-guji-markdown.md)、[syntax §18](./syntax.md#18-标注-ann)）；与专名等交叉、没法嵌套的标注不在 rich 里输出。
- **导出**：对外的纯文本导出遇带 `role` 的标注默认剔除其中的字（可选保留，写成「〔圈：十五〕」），其余标注只输出里面的字。

## 七、校验

- schema：`schemas/guji_annotation_v0.1.schema.json`。
- 逻辑检查（book-text 校验器 F-OV-20 叠格、F-OV-21 标注层）：① `u_start`、`u_end` 在 char 里存在且 `anchor` 与之同格；② `text` 等于 char 拼接；③ 同 `type`＋`kind` 不重叠；④ 叠格的 `.n` 编号连续（见 02 §二）；⑤ `role: stroke_count` 的 `text` 能解成 1–60 的整数。

## 八、尚未定的事

- 圈外轮廓（偏心、断线）要不要进文件：现阶段不要。
- ~~`stroke_count` 里的数值是部外画还是总画~~：**已定，是部外画**（字头除去部首后的笔画，不含部首本身）。2026-12-18 在殿本第 3 册上量过：把圈里读出的数同其后字头的 Unicode 部首＋部外画（Unihan `kRSUnicode`）逐个对，圈内数＝部外画的有 39 个，其余对不上的都是后面紧跟的是另一个圈或字头认错，没有一个是总画；叠写的十一（亶，部外 11）、十九（亹，部外 19）也对得上。用法：校验时可拿它核圈内数（八／九、二／三认错时尤其有用），但不作硬约束（字头本身可能被误认）。
- 预留的 `type` 何时登记，看实际数据里先碰到哪一种。
