# 场景语言规范（scenelang 1.0）

本文件定义 `scenelang` 实现的小型场景语言及其重放语义。实现仅依赖 Python 标准库（3.11+）。

## 1. 词法

- 源文件为 UTF-8 文本；空白（空格/制表/换行）与 `#` 到行尾的注释被跳过。
- 每个 token 与每个 AST 节点都记录半开字符区间 `[start, end)` 与 1 基行列坐标；节点文本可用 `source[span.start:span.end]` 逐字取回。
- 关键字：`scene assign to share token if then else move wait at check within probe switch play true false and or not`。
- 标点：`{ } ; , . ( ) = == != <= >= < >`。
- 字面量：整数、小数、`true`/`false`、标识符（地点/对象/演员名，支持 Unicode 字母与下划线）。
- 数据引用为点分形式 `演员.字段`，如 `lead.crosses`、`group.delay`。

## 2. 语法

```ebnf
scene_file   := scene_decl probe_decl*
scene_decl   := "scene" IDENT "{" stmt* "}"
stmt         := assign_stmt | share_stmt | if_stmt | move_stmt | wait_stmt
              | check_stmt | switch_stmt | play_stmt
assign_stmt  := "assign" IDENT ("," IDENT)* "to" literal
share_stmt   := "share" "token" IDENT ["=" literal]
if_stmt      := "if" expr "then" action_stmt ["else" action_stmt]
action_stmt  := move_stmt | switch_stmt | play_stmt
move_stmt    := "move" IDENT literal
wait_stmt    := "wait" IDENT "at" IDENT
check_stmt   := "check" IDENT "within" number
switch_stmt  := "switch" IDENT literal
play_stmt    := "play" IDENT literal
probe_decl   := "probe" IDENT ("," IDENT)*
expr         := or_expr
or_expr      := and_expr ("or" and_expr)*
and_expr     := not_expr ("and" not_expr)*
not_expr     := "not" not_expr | comparison
comparison   := primary (("=="|"!="|"<"|"<="|">"|">=") primary)?
primary      := number | bool | IDENT ("." IDENT)* | "(" expr ")"
```

语句之间可用 `;` 分隔，也可仅靠相邻 token 分隔。

## 3. 运行时状态与语义

### 3.1 演员与输入

- `assign a, b to p` 把演员 `a`、`b` 的位置/值置为 `p`（布置阶段执行，按源码顺序）。
- 运行记录 `scenario.json` 的 `runs[*].<actor>` 提供演员输入字段（如 `lead.crosses`、`group.delay`）。字段必须通过登记模型 `models` 的白名单/类型/上限校验，否则 trace 的 `constraint_findings` 留痕。

### 3.2 共享 token（引用对象）

- `share token t` 声明一个跨演员共享的可变引用单元格。省略初值时，初值取**引用 `t` 的 `wait` 语句所属演员**最近一次 `assign` 的地点；无法对应时回退到源码中最后一次 assign 的目标值；显式 `= 字面量` 优先。
- `move t v`（无论是否在 `if` 内）是对同一引用对象的赋值：追加一个版本 `{version, value, writer_actor, node_id, at_time, condition_node_id}`，并更新当前值。
- `wait actor at t` 在动作执行时刻**动态读取** token 当前值并记录绑定版本与写入者。因此另一演员先前的改写会影响等待地点；之后的改写不影响本次绑定。

### 3.3 记录驱动的实际路径

- 交换包 `times` 是模拟器设备回执的动作时间线，条目 `[op, t]`，`t` 为观测时间戳（分钟）。
- 布置语句先于一切模拟动作执行。
- 动作节点（wait/move/switch/play）按时间线映射到同名语句节点（按出现顺序消费）；**执行顺序以记录为准**，可以不同于源码文本顺序。
- 时间戳互不相同：按 `(t, 原始序号)` 升序得到确认顺序。
- 相关动作时间戳相等，或记录显式 `time_order="unknown"`：顺序不可确认。引擎枚举平局组的全部合法排列作为多个“世界”（保持不同时间戳组的先后），每个世界一条完整 trace，并为每个平局相邻关系生成形如 `{kind:"ordering_tie_break", relation:"move_before_wait", at_timestamp}` 的前置条件。

### 3.4 条件与选择

- `if e then a` 在其动作事件到达时求值 `e`（输入经网关读取并记录引用来源）；布尔真则执行 then 动作并记录 `branch_decisions`（条件文本、取值、是否采用、引用 JSON Pointer）；假则记录 `branch_skipped`，嵌套 move 不产生改写。
- 使一条结论路径可达的全部选择（输入取值、分支采用、顺序裁决）都是追溯结果的一部分。

### 3.5 探针与计时约束（模拟器访问白名单）

场景只能通过源码 `probe` 声明的探针与交换包登记通道访问模拟器。`ObservationGateway` 放行：

| 通道 | 内容 |
|---|---|
| `timeline` | `times` 原始动作时间线 |
| `token_receipt:<name>` | 运行记录顶层的同名回执（如 `meetup`），用于与重放绑定值交叉核对 |
| `input:<actor.field>` | 经模型校验的演员输入 |
| `probe:<name>` | 仅当 `name` 在 `probe` 声明中；内置 `transfer` = 场景动作事件最大时间戳（转场完成时刻），`wait_time` = wait 事件时间戳 |

未在 `probe` 中列明的探针访问抛出 `PermissionError`。原始 `ops` 设备流（可能含 `irrelevant-light` 等无关操作）只供裁剪分析，不进入重放路径。

`check m within b` 在动作序列后求值 `m <= b`，结果进入 trace 的 `checks`。

## 4. 结论判定

- `missed_meetup`（集合点错过模式）：存在 `wait_bind`；约定值 = token 初始版本；若 wait 绑定值 ≠ 约定值，且 wait 之前存在同一 token 的、由另一演员写入且其值等于绑定值的 `action_move`，判定 `confirmed/True`，并输出有序因果链（share → 条件选择 → 共享改写 → wait 绑定）与三类前置（输入选择、顺序关系、对象同一性）；否则 `refuted/False`。顺序未知的运行返回 `indeterminate` 并附每个世界的判定。
- `shorter_wait`：对照两个运行的 `transfer` 探针值，`delta = transfer_old - transfer_candidate`；`delta > 0` 判定缩短复现，并同时报告 `wait_time` 差值。该结论只依赖时间戳观测，不依赖集合点顺序前提。
- 未登记的问题名产出 `generic_material`：汇总双方探针、约束、路径事件与顺序状态，保证换脚本仍有可用材料。

## 5. 切片与移交

- 切片从目标锚点出发，沿控制依赖（if→条件/then）、引用依赖（条件→输入字段→模型；wait/move→share 与全部读写点→布置初值）、观测依赖（check→probe 声明→时间线动作）求节点锥。
- 锥外语句与无关记录字段（如原始 `ops`）列入 `pruned_nodes`/`pruned_fields` 并说明理由；**模型约束整包保留且每次重放强制校验**；目标相关的现场观测段（times、token 回执）保留。
- `reduced.scene` 由保留的顶层语句的原始区间逐字拼接（加 provenance 注释），可被同一解析器重新编译。
- `reduced_program.py` 是编译产物：把切片计划与缩减证据作为 `EVIDENCE` 字面量嵌入一个仅用标准库的内核，独立完成顺序枚举、重放、判定与 `--check` 比对；不读取自身之外的文件。
- `review.py` 使用随包 `runtime/scenelang/` 重新解析 `reduced.scene` 并跑完整分析，与 `evidence.json` 的编译期核定逐项比对。

## 6. 重放边界

每份材料的结论仅对 `evidence.json` 记录的 `source.txt` / `scenario.json` sha256、运行 id 集合、对照双方与目标列表有效。更换脚本或对照运行必须重新运行 `python3 -m scenelang handoff --package <新包>`，不得跨边界套用旧结论。
