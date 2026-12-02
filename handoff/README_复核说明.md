# 移交复核包：场馆模拟开场流程缩减程序

本目录由 `scenelang` 从指定结论（`missed_meetup`、`shorter_wait`）编译生成，
包含可在另一办公室独立运行的缩减程序与原始依据。**只依赖 Python 3.11+ 标准库。**

## 快速复核

```bash
python3 reduced_program.py --check
python3 review.py --check
```

两条命令都应以退出码 0 结束；前者是嵌入证据的自包含编译产物，
后者会校验 `original/` 与 `MANIFEST.json` 的字节指纹、重新解析 `reduced.scene`
并用随包运行时做全量追溯，再与编译期核定结论比对。

## 文件说明

| 文件 | 作用 |
|---|---|
| `reduced.scene` | 缩减后的场景源程序（同一门场景语言；保留语句为 source.txt 逐字区间，行首注释给出原节点 id 与坐标） |
| `reduced_program.py` | 编译产物：内嵌证据与迷你重放内核，单文件、零外部依赖，`--json` 输出完整判定 |
| `review.py` + `runtime/scenelang/` | 复核入口与完整运行时（解析/网关/重放/切片/审计），可查看逐事件 trace |
| `evidence.json` | 缩减证据：模型约束、选中的现场观测段、完整 trace、数据引用、切片理由、修订对照与阻断核定、期望结论 |
| `report.md` | 人读核定报告：因果链、坐标、未决顺序的两种解释、删除项与核准决定 |
| `original/` | 编制侧 `source.txt` / `scenario.json` / `manifest.json` 的字节副本（原始依据，指纹可验） |
| `MANIFEST.json` | 本目录全部交付文件的 sha256 |

## 重放边界

结论只对 `evidence.json` 中记录的源码/场景字节指纹、运行记录
（orig / v2 / unknown）与指定目标有效。组织者更换另一份脚本或对照运行后，
应在编制侧对新交换包重新运行：

```bash
python3 -m scenelang handoff --package <新交换包目录>     --targets missed_meetup,shorter_wait --out handoff_new
```

新包会从实际差异重新生成带明确边界的材料，不会沿用本包的前提结论。

## 安全约定

- 访问场馆模拟器的通道只有源码 `probe` 列明的观测与交换包登记记录通道；
  原始设备流中的无关操作（如 `irrelevant-light`）不进入重放路径。
- 顺序无法确认时，程序枚举全部合法顺序世界并保留各自前置条件，不单选解释。
- 模型 `map1` 的字段白名单、类型与 `max_delay` 约束在每次重放时强制校验。
