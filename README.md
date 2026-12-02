# 场馆建议试跑的程序切片与可移交反例

`examples/source.txt` 是场地方提交的演练源码，`examples/scenario.json` 保存合成场景、设备回执及交接记录。引用均指本地虚构地点和对象。

本仓库在原始交换包约定（`bundle.py` 字节指纹校验）之上，提供一套纯 Python 标准库实现的**场景语言编译器 / 重放器 / 依赖切片器 / 修订对照核定工具** `scenelang`，用于从指定结论（如 `missed_meetup`、`shorter_wait`）生成可移交另一办公室复核的**缩减程序 + 原始依据包**。

## 资料约定

演练名称和观测探针为本地合同。赋值给 meetup 更改引用同一集结点对象，`times` 记录模拟器实际观察的动作先后（条目为 `[动作, 时间戳]`；时间戳平局且 `time_order="unknown"` 时先后不可确认）。模型 `map1` 声明允许的输入字段、类型和到达延时上限 `max_delay`。`prior` 表示已经存在并关联合同版本的复核材料（如 `RE1` 针对 `orig` 的 `missed_meetup`）。

## 检查交接（原始约定，保持不变）

使用 Python 3.11 或更新版本，依赖为标准库。根目录执行 `python3 -m unittest -v` 检查输入及字节指纹（含 `tests/` 下的完整行为测试，共 37 项）。运行 `python3 bundle.py` 查看资料清单和源行数，运行 `python3 bundle.py --source` 查看原文。可以传入同结构的目录。`manifest.json` 保存源码与场景的字节指纹。

## 场景语言（摘要）

```text
scene trial {
  assign lead, group to west;                       # 给不同演员布置地点/值
  share token meetup;                               # 声明跨演员共享的可变引用对象
  if lead.crosses then move meetup east;            # 演员条件 + 共享对象改写
  wait group at meetup;                             # 另一演员在共享对象处等待（动态读当前值）
  check transfer within 6                           # 计时约束（metric <= bound）
}
probe transfer, wait_time                          # 列明允许访问场馆模拟器的观测操作
```

另有 `switch <设备> <值>`、`play <对象> <值>`、`if ... else ...`、比较/逻辑表达式与 `share token x = <字面量>` 初值语法，详见 [`SCENE_LANGUAGE.md`](SCENE_LANGUAGE.md)。

关键语义：

- **实际路径由设备记录驱动**：布置语句（assign/share）先初始化；`times` 中动作的先后决定 `if` 内 move 与 wait 的执行顺序（可与源码文本顺序不同，如 `v2` 中 wait 先于 move）。
- **唯一模拟器访问面**：重放只经过 `ObservationGateway` 白名单通道（`timeline`、`token_receipt`、`input`、源码 `probe` 声明的探针）；未列明探针直接拒绝，原始 `ops` 流（含 `irrelevant-light`）不进入重放。
- **追溯三线索**：每个 AST 节点带行列/偏移坐标；每条 trace 事件带节点 id、坐标与数据引用 JSON Pointer；共享 token 保留全部版本、写入演员、条件选择与 wait 读取版本。
- **顺序未决不单选**：平局/`unknown` 时枚举全部合法顺序世界，每个世界独立判定并留下平局裁决前置条件，另一个合法解释不会被删除。

## 命令行

```bash
# 解析 + 结构/模型/记录清单
python3 -m scenelang inspect --package examples

# 按记录重放，输出逐事件追溯（--json 输出完整 trace）
python3 -m scenelang replay --package examples
python3 -m scenelang replay --package examples --run unknown

# 修订对照、分类与旧反例阻断核定（--json 为机器可读完整分析）
python3 -m scenelang compare --package examples

# 只计算依赖锥并打印缩减场景（--out 写目录）
python3 -m scenelang slice --package examples --targets missed_meetup,shorter_wait

# 生成完整可移交复核包（默认 out=handoff，构建后自动运行两条自检）
python3 -m scenelang handoff --package examples \
    --targets missed_meetup,shorter_wait --out handoff

# 复核已生成的移交包
python3 -m scenelang review handoff --check
```

所有命令都接受任意同结构交换包目录。换脚本演示包在 [`fixtures/script_b/`](fixtures/script_b)（含与结论无关的设备/媒体语句和第三个探针），其对照修订**保持**旧反例因果前提，核定结果为 `block_formal_trial`（旧反例 RE2 可阻止试行），同时计时收益仍可单独核准；对应生成包为 `handoff-script-b/`。

## 移交包内容（`handoff/`）

| 文件 | 作用 |
|---|---|
| `reduced.scene` | 缩减场景源程序；保留语句为 `source.txt` 对应区间逐字片段，注释给出原节点 id 与坐标 |
| `reduced_program.py` | **编译产物**：内嵌证据与自包含重放内核，单文件、仅标准库；`python3 reduced_program.py --check` 复算并比对期望结论，`--json` 输出结果 |
| `review.py` + `runtime/scenelang/` | 复核入口与完整运行时：校验指纹、重编译 `reduced.scene`、全量 trace/审计并与编译期核定比对 |
| `evidence.json` | 缩减证据：模型约束、选中的现场观测段、全部运行/世界的完整 trace、数据引用、切片理由与删除项、对照分类、prior 核定、阻断决策、期望结论 |
| `report.md` / `README_复核说明.md` | 中文核定报告（因果链、坐标、未决双解释、删除清单、核准决定、重放边界）与复核步骤 |
| `original/` | `source.txt` / `scenario.json` / `manifest.json` 的字节副本（原始依据） |
| `MANIFEST.json` | 包内全部交付文件的 sha256 |

在另一办公室只需复制整个目录（甚至只复制 `reduced_program.py`），Python 3.11+ 即可运行；程序不读取移交目录之外的任何文件，也不依赖编制者机器上的私有场地数据。已在隔离模式 `python3 -I` 与空目录单文件场景下验证。

## 对照核定规则

对 `comparison.questions` 中的每个目标：

- `missed_meetup`（集合点错过模式）：重建“约定初值 → 另一演员条件改写共享 token → wait 动态绑定”的因果链；比较旧运行与候选运行的使能前提（分支取值、改写与等待的先后、绑定地点、回执印证）。前提变化 → `premise_changed`，旧反例链条在候选上不可重放；前提不变且结论复现 → `reproduced`，旧反例仍可阻断；顺序未知 → `indeterminate_order`，双世界并存。
- `shorter_wait`（转场耗时差异）：以 `transfer` 探针（时间线动作最后时间戳）的旧/候选实际差值为准，不依赖集合点顺序前提；本包数据为 4 → 2，正好缩短 2 分钟。
- `prior` 材料先在其引用运行上重放核实，再判定其因果链能否在候选运行上重放，输出 `block_formal_trial` / `old_counterexample_cannot_block_with_boundary` / `indeterminate_needs_ordering_evidence` 三种决定，并把不受影响的目标列入 `separate_approvals` 单独核准。

## 代码布局

```
scenelang/            语言与工具包（全部标准库）
  ast_nodes.py        AST 节点与源码区间 Span
  lexer.py            词法（行列/偏移坐标、# 注释）
  parser.py           递归下降解析
  semantics.py        共享对象初值等语义规则
  package.py          交换包指纹读取与模型约束校验
  gateway.py          模拟器观测白名单网关与顺序世界枚举
  runtime.py          记录驱动重放与 trace 生成
  conclusions.py      missed_meetup / shorter_wait 判定
  slicer.py           依赖锥切片、缩减源码与编译计划
  analysis.py         对照分类、prior 核定、阻断决策
  standalone.py       自包含缩减程序内核源码模板
  handoff.py          移交包生成与 review 逻辑
  cli.py / __main__.py 命令行
tests/                37 项 unittest（解析/模型/重放/审计/切片/可移植性/CLI）
fixtures/script_b/    第二个脚本与对照运行（阻断分支演示）
handoff/              examples 包的生成移交材料（交付物）
handoff-script-b/     script_b 包的生成移交材料（交付物）
bundle.py             原始字节指纹读取工具（保持不变）
```
