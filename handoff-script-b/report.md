# 场馆模拟开场流程 —— 缩减场景复核报告

- 生成工具：scenelang 1.0.0（Python 标准库）
- 目标结论：missed_meetup, shorter_wait
- 原始源码 `source.txt` sha256：`02d48ed08506afd521dda1942bba7487b65b0b385c1a46d4c7e73c3c272fc40f`
- 场景记录 `scenario.json` sha256：`4421899a3ac682a29801de51b43608e3d79aaf76a9d60604b3392a9bcfdae3e0`

## 1. 核定结论总览

| 结论 | 旧运行 | 修订候选 | 分类 | 核定 |
|---|---|---|---|---|
| `missed_meetup` | confirmed / True（b_old） | confirmed / True（b_rev） | reproduced | 结论在缩减场景复现，且关键因果前提未变 |
| `shorter_wait` | transfer=5 | transfer=4 （Δ=1 分钟） | reproduced | 转场等待确实缩短 |

**阻断核定：`block_formal_trial`**

旧反例的因果前提在修订候选运行中仍然成立，旧反例可以阻止该建议进入正式试行。

- 旧材料 `RE2`（运行 b_old，范围 missed_meetup）在其原始运行上核实：成立；在修订候选 b_rev 上的因果链：可重放（旧反例仍有效）。
- 单独核准项：`missed_meetup` → **do_not_approve**。旧反例链在修订版仍复现，该建议不能进入正式试行
- 单独核准项：`shorter_wait` → **approve_separately**，实际缩短 1 分钟。时序收益在对照运行的实际差异中复现，且不依赖集合点顺序前提

## 2. 关键因果链与追溯坐标

### 运行 `b_old`
**世界 `confirmed` — 确认错过约定集合点（status=confirmed, value=True）**

group 的 wait 实际绑定 'east'，不同于约定集合点 'west'；差异由 lead 在此前改写同一共享对象造成。

实际走过的动作顺序：move@t=3 lead 改写 meetup: 'west'→'east'  ⇒  wait@t=5 group at meetup 绑定 'east'

3.  [share] 声明共享集结对象 meetup，约定初始地点 'west'
6.  [condition_choice] 选择条件 lead.crosses 求值为 True，then 分支被采用
7.  [shared_rewrite] 演员 lead 在 t=3 把共享对象 meetup 从 'west' 改写为 'east'（版本 v1，来源 0 号时间线记录）
8.  [wait_bind] 演员 group 在 t=5 执行 wait at meetup，动态读到当前值 'east'（读取版本 v1，写入者 lead）
    - 前置条件：输入选择 lead.crosses 必须为 True（记录观测值 True；来源 /runs/0/lead/crosses）——只有条件为真，lead 的 move 改写才在本路径可达
    - 前置条件：顺序关系 rewrite_before_wait：改写节点 n10 @t=3 先于等待节点 n12 @t=5（记录 scenario.json#/runs/b_old/times）——共享对象的改写必须先于 group 的 wait 动态绑定，才会改变等待地点
    - 前置条件：共享同一引用对象 `meetup`，约定初始值 'west'——assign 建立的约定地点与 share 的是同一个引用对象

### 运行 `b_rev`
**世界 `confirmed` — 确认错过约定集合点（status=confirmed, value=True）**

group 的 wait 实际绑定 'east'，不同于约定集合点 'west'；差异由 lead 在此前改写同一共享对象造成。

实际走过的动作顺序：move@t=2 lead 改写 meetup: 'west'→'east'  ⇒  wait@t=4 group at meetup 绑定 'east'

3.  [share] 声明共享集结对象 meetup，约定初始地点 'west'
6.  [condition_choice] 选择条件 lead.crosses 求值为 True，then 分支被采用
7.  [shared_rewrite] 演员 lead 在 t=2 把共享对象 meetup 从 'west' 改写为 'east'（版本 v1，来源 0 号时间线记录）
8.  [wait_bind] 演员 group 在 t=4 执行 wait at meetup，动态读到当前值 'east'（读取版本 v1，写入者 lead）
    - 前置条件：输入选择 lead.crosses 必须为 True（记录观测值 True；来源 /runs/1/lead/crosses）——只有条件为真，lead 的 move 改写才在本路径可达
    - 前置条件：顺序关系 rewrite_before_wait：改写节点 n10 @t=2 先于等待节点 n12 @t=4（记录 scenario.json#/runs/b_rev/times）——共享对象的改写必须先于 group 的 wait 动态绑定，才会改变等待地点
    - 前置条件：共享同一引用对象 `meetup`，约定初始值 'west'——assign 建立的约定地点与 share 的是同一个引用对象

## 3. 无法确认先后时的合法解释（不得删除任一）

本包所有相关运行的动作先后均可由时间戳确认，无未决顺序世界。

## 4. 切片保留与删除

- 保留顶层语句节点：n1, n3, n11, n12, n13
- 保留探针：transfer, wait_time
- 依赖边 8 条；全部节点坐标见 `evidence.json:slice` 与 `analysis.replays`。
- 删除的锥外语法语句：
  - `n2` assign @ 1:42：`assign staff, visitors to lobby` — 不在所选结论的依赖锥内，删除不改变目标结论
  - `n4` share_token @ 1:95：`share token audio` — 不在所选结论的依赖锥内，删除不改变目标结论
  - `n5` switch @ 1:114：`switch light lobby` — 不在所选结论的依赖锥内，删除不改变目标结论
  - `n8` if @ 1:134：`if staff.night then play announcement hall` — 不在所选结论的依赖锥内，删除不改变目标结论
- 缩减证据中裁剪的记录字段（完整字节仍在 `original/scenario.json`）：
  - 运行 `b_old` 字段 `ops`：原始设备操作流不属于源码 probe 列明的观测面；其中与所选结论无关的操作 ['light-on', 'announce', 'irrelevant-light'] 不进入缩减重放，完整原始流仍保存在 original/scenario.json 字节副本中
  - 运行 `b_rev` 字段 `ops`：原始设备操作流不属于源码 probe 列明的观测面；其中与所选结论无关的操作 ['light-on', 'announce'] 不进入缩减重放，完整原始流仍保存在 original/scenario.json 字节副本中
- **已登记模型前置约束整包保留**于 `evidence.json:model`，重放时强制校验合法输入字段、类型与到达延时上限；任一条违反都会在 trace 的 constraint_findings 中留痕。

## 5. 重放边界与复核方法

重放边界：
- 包目录（编制侧）：`/workspace/fixtures/script_b`
- 对照：`b_old` → `b_rev`；重放运行：b_old, b_rev
- 指纹：source `02d48ed08506afd5…` / scenario `4421899a3ac682a2…`
- 本材料的结论仅在上述脚本字节、记录与目标范围内有效；更换脚本或对照运行后须重新编译核定。

复核命令（复制整个 handoff 目录到另一办公室，仅需 Python 3.11+ 标准库）：

```bash
python3 reduced_program.py --check     # 自包含缩减程序重放并比对期望结论
python3 review.py --check              # 指纹校验 + 重编译 reduced.scene + 全量 trace 核定
python3 reduced_program.py --json      # 机器可读重放结果
```

`reduced_program.py` 不读取本目录之外的任何文件；`original/` 保存原始字节依据。
