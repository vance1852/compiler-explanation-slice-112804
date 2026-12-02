# 场馆模拟开场流程 —— 缩减场景复核报告

- 生成工具：scenelang 1.0.0（Python 标准库）
- 目标结论：missed_meetup, shorter_wait
- 原始源码 `source.txt` sha256：`0b25952beaf3eb4581a89288e42c7f56f666f28eb28eb1015625dde4cc332ec9`
- 场景记录 `scenario.json` sha256：`9be063b3d7361940e4a6e58e99c15bc9e968f835f312823ef0263019ff64c9d4`

## 1. 核定结论总览

| 结论 | 旧运行 | 修订候选 | 分类 | 核定 |
|---|---|---|---|---|
| `missed_meetup` | confirmed / True（orig） | refuted / False（v2） | premise_changed | 修订已改变实际前提：旧结论不能在修订场景原样复现 |
| `shorter_wait` | transfer=4 | transfer=2 （Δ=2 分钟） | reproduced | 转场等待确实缩短 |

**阻断核定：`old_counterexample_cannot_block_with_boundary`**

旧反例（prior）在其原始运行上经缩减重放核实成立，但其因果前提在修订候选运行的实际记录中已改变、链条不可重放；因此不能用该旧反例阻止修订版建议进入正式试行。该结论受字节指纹与运行边界约束；包内未知顺序的合法解释仍需保留并在试行中设防。

- 旧材料 `RE1`（运行 orig，范围 missed_meetup）在其原始运行上核实：成立；在修订候选 v2 上的因果链：不可重放（前提已变）。
- 单独核准项：`shorter_wait` → **approve_separately**，实际缩短 2 分钟。时序收益在对照运行的实际差异中复现，且不依赖集合点顺序前提

## 2. 关键因果链与追溯坐标

### 运行 `orig`
**世界 `confirmed` — 确认错过约定集合点（status=confirmed, value=True）**

group 的 wait 实际绑定 'east'，不同于约定集合点 'west'；差异由 lead 在此前改写同一共享对象造成。

实际走过的动作顺序：move@t=2 lead 改写 meetup: 'west'→'east'  ⇒  wait@t=4 group at meetup 绑定 'east'

2.  [share] 声明共享集结对象 meetup，约定初始地点 'west'
4.  [condition_choice] 选择条件 lead.crosses 求值为 True，then 分支被采用
5.  [shared_rewrite] 演员 lead 在 t=2 把共享对象 meetup 从 'west' 改写为 'east'（版本 v1，来源 0 号时间线记录）
6.  [wait_bind] 演员 group 在 t=4 执行 wait at meetup，动态读到当前值 'east'（读取版本 v1，写入者 lead）
    - 前置条件：输入选择 lead.crosses 必须为 True（记录观测值 True；来源 /runs/0/lead/crosses）——只有条件为真，lead 的 move 改写才在本路径可达
    - 前置条件：顺序关系 rewrite_before_wait：改写节点 n4 @t=2 先于等待节点 n6 @t=4（记录 scenario.json#/runs/orig/times）——共享对象的改写必须先于 group 的 wait 动态绑定，才会改变等待地点
    - 前置条件：共享同一引用对象 `meetup`，约定初始值 'west'——assign 建立的约定地点与 share 的是同一个引用对象

### 运行 `v2`
**世界 `confirmed` — 未发生错过集合点（status=refuted, value=False）**

wait 绑定时 meetup 仍为约定地点 'west'（改写发生在 wait 之后或未发生）。

实际走过的动作顺序：wait@t=1 group at meetup 绑定 'west'  ⇒  move@t=2 lead 改写 meetup: 'west'→'east'

2.  [share] 声明共享集结对象 meetup，约定初始地点 'west'
3.  [wait_bind] 演员 group 在 t=1 执行 wait at meetup，动态读到当前值 'west'（读取版本 v0，写入者 setup）
    - 前置条件：共享同一引用对象 `meetup`，约定初始值 'west'——assign 建立的约定地点与 share 的是同一个引用对象

### 运行 `unknown`
**世界 `w_wait_move` — 未发生错过集合点（status=refuted, value=False）**

wait 绑定时 meetup 仍为约定地点 'west'（改写发生在 wait 之后或未发生）。

实际走过的动作顺序：wait@t=2 group at meetup 绑定 'west'  ⇒  move@t=2 lead 改写 meetup: 'west'→'east'

2.  [share] 声明共享集结对象 meetup，约定初始地点 'west'
3.  [wait_bind] 演员 group 在 t=2 执行 wait at meetup，动态读到当前值 'west'（读取版本 v0，写入者 setup）
    - 前置条件：共享同一引用对象 `meetup`，约定初始值 'west'——assign 建立的约定地点与 share 的是同一个引用对象
    - 顺序裁决前置：wait_before_move @t=2：记录显式声明 time_order=unknown；需以 wait 先于 move 的平局裁决作为前置条件

**世界 `w_move_wait` — 确认错过约定集合点（status=confirmed, value=True）**

group 的 wait 实际绑定 'east'，不同于约定集合点 'west'；差异由 lead 在此前改写同一共享对象造成。

实际走过的动作顺序：move@t=2 lead 改写 meetup: 'west'→'east'  ⇒  wait@t=2 group at meetup 绑定 'east'

2.  [share] 声明共享集结对象 meetup，约定初始地点 'west'
4.  [condition_choice] 选择条件 lead.crosses 求值为 True，then 分支被采用
5.  [shared_rewrite] 演员 lead 在 t=2 把共享对象 meetup 从 'west' 改写为 'east'（版本 v1，来源 1 号时间线记录）
6.  [wait_bind] 演员 group 在 t=2 执行 wait at meetup，动态读到当前值 'east'（读取版本 v1，写入者 lead）
    - 前置条件：输入选择 lead.crosses 必须为 True（记录观测值 True；来源 /runs/2/lead/crosses）——只有条件为真，lead 的 move 改写才在本路径可达
    - 前置条件：顺序关系 rewrite_before_wait：改写节点 n4 @t=2 先于等待节点 n6 @t=2（记录 scenario.json#/runs/unknown/times）——共享对象的改写必须先于 group 的 wait 动态绑定，才会改变等待地点
    - 前置条件：共享同一引用对象 `meetup`，约定初始值 'west'——assign 建立的约定地点与 share 的是同一个引用对象
    - 顺序裁决前置：move_before_wait @t=2：记录显式声明 time_order=unknown；需以 move 先于 wait 的平局裁决作为前置条件

## 3. 无法确认先后时的合法解释（不得删除任一）

- 运行 `unknown` 世界 `w_wait_move`，顺序 ['wait', 'move']：missed_meetup=False；前置条件 ['wait_before_move']。
- 运行 `unknown` 世界 `w_move_wait`，顺序 ['move', 'wait']：missed_meetup=True；前置条件 ['move_before_wait']。

缩减程序对该运行保留全部世界并分别给出结论；在取得明确先后记录前，move-first 解释仍是足以造成错过集合点差异的合法前置，不能被静默删除。

## 4. 切片保留与删除

- 保留顶层语句节点：n1, n2, n5, n6, n7
- 保留探针：transfer, wait_time
- 依赖边 8 条；全部节点坐标见 `evidence.json:slice` 与 `analysis.replays`。
- 源脚本本身已全部位于结论依赖锥内（无锥外语句可删）。
- 缩减证据中裁剪的记录字段（完整字节仍在 `original/scenario.json`）：
  - 运行 `orig` 字段 `ops`：原始设备操作流不属于源码 probe 列明的观测面；其中与所选结论无关的操作 ['irrelevant-light'] 不进入缩减重放，完整原始流仍保存在 original/scenario.json 字节副本中
- **已登记模型前置约束整包保留**于 `evidence.json:model`，重放时强制校验合法输入字段、类型与到达延时上限；任一条违反都会在 trace 的 constraint_findings 中留痕。

## 5. 重放边界与复核方法

重放边界：
- 包目录（编制侧）：`/workspace/examples`
- 对照：`orig` → `v2`；重放运行：orig, v2, unknown
- 指纹：source `0b25952beaf3eb45…` / scenario `9be063b3d7361940…`
- 本材料的结论仅在上述脚本字节、记录与目标范围内有效；更换脚本或对照运行后须重新编译核定。

复核命令（复制整个 handoff 目录到另一办公室，仅需 Python 3.11+ 标准库）：

```bash
python3 reduced_program.py --check     # 自包含缩减程序重放并比对期望结论
python3 review.py --check              # 指纹校验 + 重编译 reduced.scene + 全量 trace 核定
python3 reduced_program.py --json      # 机器可读重放结果
```

`reduced_program.py` 不读取本目录之外的任何文件；`original/` 保存原始字节依据。
