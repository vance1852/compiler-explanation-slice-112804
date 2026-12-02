#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""移交包复核入口：校验字节指纹，重编译 reduced.scene 并全量重放核定。

用法:
    python3 review.py            # 人读复核报告
    python3 review.py --json     # 机器可读复核结果
    python3 review.py --check    # 任一步骤不一致则退出码 1
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "runtime"))

from scenelang.handoff import review_handoff  # noqa: E402


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    as_json = "--json" in argv
    check = "--check" in argv
    result = review_handoff(HERE)
    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(result["human_report"])
    if check and not result["ok"]:
        print("\n[REVIEW] 复核未通过：", file=sys.stderr)
        for problem in result["problems"]:
            print("  - " + problem, file=sys.stderr)
        return 1
    if check:
        print("\n[REVIEW] 指纹、缩减场景重放与编译核定全部一致。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
