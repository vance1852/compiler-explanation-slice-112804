"""scenelang —— 可编译、可重放、可切片移交的场馆场景语言。

公开入口：

* :func:`load_package` 读取并指纹校验交换包；
* :func:`parse_scene` 解析场景源码（带坐标）；
* :func:`replay_package` 按设备记录重放并产出可追溯 trace；
* :func:`analyze_package` 判定目标结论、修订对照与旧反例阻断核定；
* :func:`build_slice` 计算依赖锥并生成缩减场景；
* :func:`build_handoff` 生成可在另一办公室复跑的移交包。
"""

from .analysis import analyze_package
from .handoff import HandoffError, HandoffResult, build_handoff, review_handoff
from .package import Package, load_package
from .parser import ParseError, parse_scene
from .slicer import Slice, build_slice
from .runtime import ReplayResult, replay_package

__version__ = "1.0.0"

__all__ = [
    "analyze_package",
    "build_handoff",
    "build_slice",
    "HandoffError",
    "HandoffResult",
    "Package",
    "ParseError",
    "ReplayResult",
    "Slice",
    "load_package",
    "parse_scene",
    "replay_package",
    "review_handoff",
    "__version__",
]
