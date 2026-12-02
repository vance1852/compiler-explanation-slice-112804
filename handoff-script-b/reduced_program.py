#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""缩减场景重放程序（scenelang 自动生成，请勿手工修改）。

用法:
    python3 reduced_program.py            # 人类可读复核报告
    python3 reduced_program.py --json     # 机器可读结果
    python3 reduced_program.py --check   # 与编译时核定的期望结论比对，不一致则退出码 1

本文件自包含：证据与编译计划已嵌入 EVIDENCE，只使用 Python 标准库，
不会读取本文件之外的任何场地数据。重放边界见 EVIDENCE["boundary"]。
"""
import argparse
import itertools
import json
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

EVIDENCE = {'format': 'scenelang-handoff-evidence/1', 'tool': {'name': 'scenelang', 'version': '1.0.0'}, 'targets': ['missed_meetup', 'shorter_wait'], 'boundary': {'package_folder': '/workspace/fixtures/script_b', 'source_sha256': '02d48ed08506afd521dda1942bba7487b65b0b385c1a46d4c7e73c3c272fc40f', 'scenario_sha256': '4421899a3ac682a29801de51b43608e3d79aaf76a9d60604b3392a9bcfdae3e0', 'comparison_old': 'b_old', 'comparison_candidate': 'b_rev', 'replay_runs': ['b_old', 'b_rev'], 'tool': 'scenelang 1.0.0', 'rule': '结论仅在上述字节指纹与运行记录构成的重放边界内有效；换脚本/换对照运行必须重新编译与核定。'}, 'source': {'source_name': 'source.txt', 'sha256': '02d48ed08506afd521dda1942bba7487b65b0b385c1a46d4c7e73c3c272fc40f', 'reduced_scene': 'reduced.scene', 'original_copy': 'original/source.txt'}, 'scenario': {'sha256': '4421899a3ac682a29801de51b43608e3d79aaf76a9d60604b3392a9bcfdae3e0', 'original_copy': 'original/scenario.json'}, 'model': {'id': 'mapB', 'valid_vars': ['crosses', 'delay', 'night'], 'max_delay': 6, 'checks': [{'var': 'lead.crosses', 'type': 'bool'}, {'var': 'group.delay', 'type': 'int'}, {'var': 'staff.night', 'type': 'bool'}]}, 'runs': [{'id': 'b_old', 'inputs': {'lead': {'crosses': True}, 'group': {'delay': 3}, 'staff': {'night': True}}, 'times': [['move', 3], ['wait', 5]], 'meetup': 'east'}, {'id': 'b_rev', 'inputs': {'lead': {'crosses': True}, 'group': {'delay': 3}, 'staff': {'night': True}}, 'times': [['move', 2], ['wait', 4]], 'meetup': 'east'}], 'comparison': {'old': 'b_old', 'candidate': 'b_rev', 'questions': ['missed_meetup', 'shorter_wait']}, 'prior': [{'ref': 'RE2', 'run': 'b_old', 'scope': ['missed_meetup'], 'contract': 'mapB-v1'}], 'plan': {'scene_name': 'gala', 'targets': ['missed_meetup', 'shorter_wait'], 'probes': ['transfer', 'wait_time'], 'statements': [{'id': 'n1', 'kind': 'assign', 'span': {'start': 13, 'end': 39, 'line': 1, 'col': 14, 'end_line': 1, 'end_col': 39, 'location': '1:14'}, 'text': 'assign lead, group to west', 'targets': ['lead', 'group'], 'value': 'west', 'value_raw': 'west'}, {'id': 'n3', 'kind': 'share_token', 'span': {'start': 74, 'end': 92, 'line': 1, 'col': 75, 'end_line': 1, 'end_col': 92, 'location': '1:75'}, 'text': 'share token meetup', 'name': 'meetup', 'initial': None, 'initial_raw': None}, {'id': 'n11', 'kind': 'if', 'span': {'start': 177, 'end': 214, 'line': 1, 'col': 178, 'end_line': 1, 'end_col': 214, 'location': '1:178'}, 'text': 'if lead.crosses then move meetup east', 'condition': {'id': 'n9', 'kind': 'ref', 'span': {'start': 180, 'end': 192, 'line': 1, 'col': 181, 'end_line': 1, 'end_col': 192, 'location': '1:181'}, 'text': 'lead.crosses', 'ref': 'lead.crosses'}, 'then': {'id': 'n10', 'kind': 'move', 'span': {'start': 198, 'end': 214, 'line': 1, 'col': 199, 'end_line': 1, 'end_col': 214, 'location': '1:199'}, 'text': 'move meetup east', 'token': 'meetup', 'value': 'east', 'value_raw': 'east'}, 'else': None}, {'id': 'n12', 'kind': 'wait', 'span': {'start': 216, 'end': 236, 'line': 1, 'col': 217, 'end_line': 1, 'end_col': 236, 'location': '1:217'}, 'text': 'wait group at meetup', 'actor': 'group', 'token': 'meetup'}, {'id': 'n13', 'kind': 'check', 'span': {'start': 238, 'end': 261, 'line': 1, 'col': 239, 'end_line': 1, 'end_col': 261, 'location': '1:239'}, 'text': 'check transfer within 8', 'metric': 'transfer', 'bound': 8.0, 'op': 'le'}], 'source_sha256': '02d48ed08506afd521dda1942bba7487b65b0b385c1a46d4c7e73c3c272fc40f'}, 'slice': {'targets': ['missed_meetup', 'shorter_wait'], 'retained_body_ids': ['n1', 'n3', 'n11', 'n12', 'n13'], 'retained_probe_names': ['transfer', 'wait_time'], 'reasons': {'n12': ['anchor:missed_meetup 结论的 wait 绑定观测', '共享对象 meetup 的另一个 wait 读取点', 'anchor:shorter_wait 的时间线 wait 动作'], 'n3': ['共享对象 meetup 的声明（跨演员引用同一对象）'], 'n1': ["为共享对象 meetup 的等待演员 group 提供约定初始地点 'west' 的布置"], 'n10': ['另一演员对共享对象 meetup 的改写点（跨演员影响）', 'anchor:shorter_wait 的转场 move 动作', 'if then 动作'], 'n11': ['改写 meetup 的条件选择（路径可达性）'], 'n9': ['条件表达式：使改写路径可达的选择', 'if 条件（实际求值的选择）'], 'n13': ['anchor:shorter_wait 的计时约束 check transfer within 8'], 'n15': ['anchor:shorter_wait 需要的 probe 声明']}, 'cone_edges': [{'from': 'n12', 'to': 'n12', 'relation': 'target_anchor'}, {'from': 'n12', 'to': 'n3', 'relation': 'shared_token_ref'}, {'from': 'n3', 'to': 'n1', 'relation': 'initial_base_place'}, {'from': 'n12', 'to': 'n10', 'relation': 'shared_token_write'}, {'from': 'n10', 'to': 'n11', 'relation': 'control_dependency'}, {'from': 'n13', 'to': 'n13', 'relation': 'target_anchor'}, {'from': 'n10', 'to': 'n3', 'relation': 'shared_token_ref'}, {'from': 'n10', 'to': 'n10', 'relation': 'shared_token_write'}], 'pruned_nodes': [{'id': 'n2', 'kind': 'assign', 'span': {'start': 41, 'end': 72, 'line': 1, 'col': 42, 'end_line': 1, 'end_col': 72, 'location': '1:42'}, 'text': 'assign staff, visitors to lobby', 'reason': '不在所选结论的依赖锥内，删除不改变目标结论'}, {'id': 'n4', 'kind': 'share_token', 'span': {'start': 94, 'end': 111, 'line': 1, 'col': 95, 'end_line': 1, 'end_col': 111, 'location': '1:95'}, 'text': 'share token audio', 'reason': '不在所选结论的依赖锥内，删除不改变目标结论'}, {'id': 'n5', 'kind': 'switch', 'span': {'start': 113, 'end': 131, 'line': 1, 'col': 114, 'end_line': 1, 'end_col': 131, 'location': '1:114'}, 'text': 'switch light lobby', 'reason': '不在所选结论的依赖锥内，删除不改变目标结论'}, {'id': 'n8', 'kind': 'if', 'span': {'start': 133, 'end': 175, 'line': 1, 'col': 134, 'end_line': 1, 'end_col': 175, 'location': '1:134'}, 'text': 'if staff.night then play announcement hall', 'reason': '不在所选结论的依赖锥内，删除不改变目标结论'}], 'pruned_fields': [{'run_id': 'b_old', 'field': 'ops', 'removed_value': ['light-on', 'announce', 'irrelevant-light', 'move', 'wait', 'check'], 'reason': "原始设备操作流不属于源码 probe 列明的观测面；其中与所选结论无关的操作 ['light-on', 'announce', 'irrelevant-light'] 不进入缩减重放，完整原始流仍保存在 original/scenario.json 字节副本中", 'unrelated_ops': ['light-on', 'announce', 'irrelevant-light']}, {'run_id': 'b_rev', 'field': 'ops', 'removed_value': ['light-on', 'announce', 'move', 'wait', 'check'], 'reason': "原始设备操作流不属于源码 probe 列明的观测面；其中与所选结论无关的操作 ['light-on', 'announce'] 不进入缩减重放，完整原始流仍保存在 original/scenario.json 字节副本中", 'unrelated_ops': ['light-on', 'announce']}], 'retained_node_ids_all': ['n1', 'n3', 'n11', 'n9', 'n10', 'n12', 'n13', 'n15'], 'reduced_scene_sha256': '888ef997f2959da9551c35f635a79bee3b2d8b728d0e4e894ff65c91bbfeebb6'}, 'analysis': {'tool': {'name': 'scenelang', 'version': '1.0.0'}, 'fingerprints': {'source.txt': '02d48ed08506afd521dda1942bba7487b65b0b385c1a46d4c7e73c3c272fc40f', 'scenario.json': '4421899a3ac682a29801de51b43608e3d79aaf76a9d60604b3392a9bcfdae3e0'}, 'targets': ['missed_meetup', 'shorter_wait'], 'run_ids': ['b_old', 'b_rev'], 'replays': {'b_old': {'run_id': 'b_old', 'ordering': {'status': 'confirmed', 'basis': '按 times 时间戳升序确认动作先后', 'events': [{'seq': 0, 'op': 'move', 't': 3, 'raw': ['move', 3]}, {'seq': 1, 'op': 'wait', 't': 5, 'raw': ['wait', 5]}], 'worlds': []}, 'traces': [{'pkg_fingerprints': {'source.txt': '02d48ed08506afd521dda1942bba7487b65b0b385c1a46d4c7e73c3c272fc40f', 'scenario.json': '4421899a3ac682a29801de51b43608e3d79aaf76a9d60604b3392a9bcfdae3e0'}, 'run_id': 'b_old', 'world_id': 'confirmed', 'ordering_status': 'confirmed', 'ordering_basis': '按 times 时间戳升序确认动作先后', 'path_node_ids': ['n1', 'n2', 'n3', 'n4', 'n9', 'n11', 'n10', 'n12', 'n5', 'n7', 'n13'], 'events': [{'seq': 1, 'kind': 'setup_assign', 'node_id': 'n1', 'node_kind': 'assign', 'span': {'start': 13, 'end': 39, 'line': 1, 'col': 14, 'end_line': 1, 'end_col': 39, 'location': '1:14'}, 'text': 'assign lead, group to west', 'actor': None, 'detail': {'targets': ['lead', 'group'], 'value': 'west', 'refs': [{'ref': 'lead.place', 'kind': 'actor_state', 'origin': 'source.txt#1:14', 'value': 'west'}, {'ref': 'group.place', 'kind': 'actor_state', 'origin': 'source.txt#1:14', 'value': 'west'}]}, 'refs': []}, {'seq': 2, 'kind': 'setup_assign', 'node_id': 'n2', 'node_kind': 'assign', 'span': {'start': 41, 'end': 72, 'line': 1, 'col': 42, 'end_line': 1, 'end_col': 72, 'location': '1:42'}, 'text': 'assign staff, visitors to lobby', 'actor': None, 'detail': {'targets': ['staff', 'visitors'], 'value': 'lobby', 'refs': [{'ref': 'staff.place', 'kind': 'actor_state', 'origin': 'source.txt#1:42', 'value': 'lobby'}, {'ref': 'visitors.place', 'kind': 'actor_state', 'origin': 'source.txt#1:42', 'value': 'lobby'}]}, 'refs': []}, {'seq': 3, 'kind': 'share_token', 'node_id': 'n3', 'node_kind': 'share_token', 'span': {'start': 74, 'end': 92, 'line': 1, 'col': 75, 'end_line': 1, 'end_col': 92, 'location': '1:75'}, 'text': 'share token meetup', 'actor': None, 'detail': {'token': 'meetup', 'initial': 'west', 'initial_source': 'assign_wait_actor:group'}, 'refs': []}, {'seq': 4, 'kind': 'share_token', 'node_id': 'n4', 'node_kind': 'share_token', 'span': {'start': 94, 'end': 111, 'line': 1, 'col': 95, 'end_line': 1, 'end_col': 111, 'location': '1:95'}, 'text': 'share token audio', 'actor': None, 'detail': {'token': 'audio', 'initial': 'lobby', 'initial_source': 'assign_last_base_place'}, 'refs': []}, {'seq': 5, 'kind': 'condition_eval', 'node_id': 'n9', 'node_kind': 'ref', 'span': {'start': 180, 'end': 192, 'line': 1, 'col': 181, 'end_line': 1, 'end_col': 192, 'location': '1:181'}, 'text': 'lead.crosses', 'actor': None, 'detail': {'condition': 'lead.crosses', 'value': True, 'taken': True, 'refs': [{'ref': 'lead.crosses', 'kind': 'input_field', 'origin': '/runs/0/lead/crosses', 'value': True, 'span': {'start': 180, 'end': 192, 'line': 1, 'col': 181, 'end_line': 1, 'end_col': 192, 'location': '1:181'}, 'model_validated': True}]}, 'refs': []}, {'seq': 6, 'kind': 'branch', 'node_id': 'n11', 'node_kind': 'if', 'span': {'start': 177, 'end': 214, 'line': 1, 'col': 178, 'end_line': 1, 'end_col': 214, 'location': '1:178'}, 'text': 'if lead.crosses then move meetup east', 'actor': None, 'detail': {'taken': True, 'condition_value': True, 'then_node_id': 'n10', 'at_time': 3}, 'refs': []}, {'seq': 7, 'kind': 'action_move', 'node_id': 'n10', 'node_kind': 'move', 'span': {'start': 198, 'end': 214, 'line': 1, 'col': 199, 'end_line': 1, 'end_col': 214, 'location': '1:199'}, 'text': 'move meetup east', 'actor': None, 'detail': {'token': 'meetup', 'actor': 'lead', 'at_time': 3, 'timeline_seq': 0, 'before': 'west', 'after': 'east', 'version': 1, 'caused_by_condition': True, 'refs': [{'ref': 'meetup', 'kind': 'shared_token_write', 'origin': 'source.txt#1:199', 'value': 'east', 'version': 1, 'writer_actor': 'lead'}, {'ref': 'times[0]', 'kind': 'simulator_timeline', 'origin': 'scenario.json#/runs/0/times/0', 'value': ['move', 3]}]}, 'refs': []}, {'seq': 8, 'kind': 'wait_bind', 'node_id': 'n12', 'node_kind': 'wait', 'span': {'start': 216, 'end': 236, 'line': 1, 'col': 217, 'end_line': 1, 'end_col': 236, 'location': '1:217'}, 'text': 'wait group at meetup', 'actor': None, 'detail': {'actor': 'group', 'token': 'meetup', 'at_time': 5, 'timeline_seq': 1, 'bound_place': 'east', 'read_version': 1, 'read_version_writer': 'lead', 'read_version_node': 'n10', 'refs': [{'ref': 'meetup', 'kind': 'shared_token_read', 'origin': 'source.txt#1:217', 'value': 'east', 'version': 1}]}, 'refs': []}, {'seq': 9, 'kind': 'node_not_observed', 'node_id': 'n5', 'node_kind': 'switch', 'span': {'start': 113, 'end': 131, 'line': 1, 'col': 114, 'end_line': 1, 'end_col': 131, 'location': '1:114'}, 'text': 'switch light lobby', 'actor': None, 'detail': {'op': 'switch', 'note': '该动作未出现在本运行的设备时间线中，不在实际路径上'}, 'refs': []}, {'seq': 10, 'kind': 'node_not_observed', 'node_id': 'n7', 'node_kind': 'play', 'span': {'start': 153, 'end': 175, 'line': 1, 'col': 154, 'end_line': 1, 'end_col': 175, 'location': '1:154'}, 'text': 'play announcement hall', 'actor': None, 'detail': {'op': 'play', 'note': '该动作未出现在本运行的设备时间线中，不在实际路径上'}, 'refs': []}, {'seq': 11, 'kind': 'check', 'node_id': 'n13', 'node_kind': 'check', 'span': {'start': 238, 'end': 261, 'line': 1, 'col': 239, 'end_line': 1, 'end_col': 261, 'location': '1:239'}, 'text': 'check transfer within 8', 'actor': None, 'detail': {'node_id': 'n13', 'metric': 'transfer', 'value': 5, 'op': 'le', 'bound': 8.0, 'passed': True, 'span': {'start': 238, 'end': 261, 'line': 1, 'col': 239, 'end_line': 1, 'end_col': 261, 'location': '1:239'}}, 'refs': []}], 'branch_decisions': [{'if_node_id': 'n11', 'condition_node_id': 'n9', 'condition_text': 'lead.crosses', 'value': True, 'taken': True, 'span': {'start': 177, 'end': 214, 'line': 1, 'col': 178, 'end_line': 1, 'end_col': 214, 'location': '1:178'}, 'refs': [{'ref': 'lead.crosses', 'kind': 'input_field', 'origin': '/runs/0/lead/crosses', 'value': True, 'span': {'start': 180, 'end': 192, 'line': 1, 'col': 181, 'end_line': 1, 'end_col': 192, 'location': '1:181'}, 'model_validated': True}], 'run_id': 'b_old', 'world_id': 'confirmed'}], 'token_objects': [{'name': 'meetup', 'declared_node_id': 'n3', 'initial_value': 'west', 'initial_source': 'assign_wait_actor:group', 'versions': [{'version': 0, 'value': 'west', 'kind': 'initial', 'node_id': 'n3', 'at_time': None, 'writer_actor': 'setup', 'condition_node_id': None, 'source_span': {'start': 74, 'end': 92, 'line': 1, 'col': 75, 'end_line': 1, 'end_col': 92, 'location': '1:75'}}, {'version': 1, 'value': 'east', 'kind': 'rewrite', 'node_id': 'n10', 'at_time': 3, 'writer_actor': 'lead', 'condition_node_id': 'n11', 'timeline_seq': 0, 'source_span': {'start': 198, 'end': 214, 'line': 1, 'col': 199, 'end_line': 1, 'end_col': 214, 'location': '1:199'}}], 'read_events': [{'event_seq': 9, 'node_id': 'n12', 'at_time': 5, 'version': 1, 'bound_place': 'east'}]}, {'name': 'audio', 'declared_node_id': 'n4', 'initial_value': 'lobby', 'initial_source': 'assign_last_base_place', 'versions': [{'version': 0, 'value': 'lobby', 'kind': 'initial', 'node_id': 'n4', 'at_time': None, 'writer_actor': 'setup', 'condition_node_id': None, 'source_span': {'start': 94, 'end': 111, 'line': 1, 'col': 95, 'end_line': 1, 'end_col': 111, 'location': '1:95'}}], 'read_events': []}], 'constraint_findings': [], 'observations': [{'seq': 1, 'channel': 'timeline', 'target': 'runs[0].times', 'allowed': True, 'detail': {'events': [{'seq': 0, 'op': 'move', 't': 3, 'raw': ['move', 3]}, {'seq': 1, 'op': 'wait', 't': 5, 'raw': ['wait', 5]}]}}, {'seq': 2, 'channel': 'input', 'target': 'lead.crosses', 'allowed': True, 'detail': {'value': True, 'origin': '/runs/0/lead/crosses'}}, {'seq': 3, 'channel': 'probe:transfer', 'target': 'transfer', 'allowed': True, 'detail': {'value': 5}}, {'seq': 4, 'channel': 'probe:transfer', 'target': 'transfer', 'allowed': True, 'detail': {'value': 5}}, {'seq': 5, 'channel': 'probe:wait_time', 'target': 'wait_time', 'allowed': True, 'detail': {'value': 5}}, {'seq': 6, 'channel': 'probe:ambient', 'target': 'ambient', 'allowed': True, 'detail': {'value': None}}, {'seq': 7, 'channel': 'token_receipt', 'target': 'meetup', 'allowed': True, 'detail': {'value': 'east', 'origin': '/runs/0/meetup'}}, {'seq': 8, 'channel': 'token_receipt', 'target': 'audio', 'allowed': False, 'detail': {'reason': '运行记录未提供该共享对象回执'}}], 'probes': {'transfer': 5, 'wait_time': 5, 'ambient': None}, 'checks': [{'node_id': 'n13', 'metric': 'transfer', 'value': 5, 'op': 'le', 'bound': 8.0, 'passed': True, 'span': {'start': 238, 'end': 261, 'line': 1, 'col': 239, 'end_line': 1, 'end_col': 261, 'location': '1:239'}}], 'nodes': [{'id': 'scene14', 'kind': 'scene', 'span': {'start': 0, 'end': 263, 'line': 1, 'col': 1, 'end_line': 1, 'end_col': 263, 'location': '1:1'}, 'text': 'scene gala { assign lead, group to west; assign staff, visitors to lobby; share token meetup; share token audio; switch light lobby; if staff.night then play announcement hall; if lead.crosses then move meetup east; wait group at meetup; check transfer within 8 }', 'name': 'gala', 'source_name': 'source.txt'}, {'id': 'n1', 'kind': 'assign', 'span': {'start': 13, 'end': 39, 'line': 1, 'col': 14, 'end_line': 1, 'end_col': 39, 'location': '1:14'}, 'text': 'assign lead, group to west', 'targets': ['lead', 'group'], 'value': 'west', 'value_raw': 'west'}, {'id': 'n2', 'kind': 'assign', 'span': {'start': 41, 'end': 72, 'line': 1, 'col': 42, 'end_line': 1, 'end_col': 72, 'location': '1:42'}, 'text': 'assign staff, visitors to lobby', 'targets': ['staff', 'visitors'], 'value': 'lobby', 'value_raw': 'lobby'}, {'id': 'n3', 'kind': 'share_token', 'span': {'start': 74, 'end': 92, 'line': 1, 'col': 75, 'end_line': 1, 'end_col': 92, 'location': '1:75'}, 'text': 'share token meetup', 'name': 'meetup', 'initial': None, 'initial_raw': None}, {'id': 'n4', 'kind': 'share_token', 'span': {'start': 94, 'end': 111, 'line': 1, 'col': 95, 'end_line': 1, 'end_col': 111, 'location': '1:95'}, 'text': 'share token audio', 'name': 'audio', 'initial': None, 'initial_raw': None}, {'id': 'n5', 'kind': 'switch', 'span': {'start': 113, 'end': 131, 'line': 1, 'col': 114, 'end_line': 1, 'end_col': 131, 'location': '1:114'}, 'text': 'switch light lobby', 'object': 'light', 'value': 'lobby', 'value_raw': 'lobby'}, {'id': 'n8', 'kind': 'if', 'span': {'start': 133, 'end': 175, 'line': 1, 'col': 134, 'end_line': 1, 'end_col': 175, 'location': '1:134'}, 'text': 'if staff.night then play announcement hall', 'condition': {'id': 'n6', 'kind': 'ref', 'span': {'start': 136, 'end': 147, 'line': 1, 'col': 137, 'end_line': 1, 'end_col': 147, 'location': '1:137'}, 'text': 'staff.night', 'ref': 'staff.night'}, 'then': {'id': 'n7', 'kind': 'play', 'span': {'start': 153, 'end': 175, 'line': 1, 'col': 154, 'end_line': 1, 'end_col': 175, 'location': '1:154'}, 'text': 'play announcement hall', 'object': 'announcement', 'value': 'hall', 'value_raw': 'hall'}, 'else': None}, {'id': 'n6', 'kind': 'ref', 'span': {'start': 136, 'end': 147, 'line': 1, 'col': 137, 'end_line': 1, 'end_col': 147, 'location': '1:137'}, 'text': 'staff.night', 'ref': 'staff.night'}, {'id': 'n7', 'kind': 'play', 'span': {'start': 153, 'end': 175, 'line': 1, 'col': 154, 'end_line': 1, 'end_col': 175, 'location': '1:154'}, 'text': 'play announcement hall', 'object': 'announcement', 'value': 'hall', 'value_raw': 'hall'}, {'id': 'n11', 'kind': 'if', 'span': {'start': 177, 'end': 214, 'line': 1, 'col': 178, 'end_line': 1, 'end_col': 214, 'location': '1:178'}, 'text': 'if lead.crosses then move meetup east', 'condition': {'id': 'n9', 'kind': 'ref', 'span': {'start': 180, 'end': 192, 'line': 1, 'col': 181, 'end_line': 1, 'end_col': 192, 'location': '1:181'}, 'text': 'lead.crosses', 'ref': 'lead.crosses'}, 'then': {'id': 'n10', 'kind': 'move', 'span': {'start': 198, 'end': 214, 'line': 1, 'col': 199, 'end_line': 1, 'end_col': 214, 'location': '1:199'}, 'text': 'move meetup east', 'token': 'meetup', 'value': 'east', 'value_raw': 'east'}, 'else': None}, {'id': 'n9', 'kind': 'ref', 'span': {'start': 180, 'end': 192, 'line': 1, 'col': 181, 'end_line': 1, 'end_col': 192, 'location': '1:181'}, 'text': 'lead.crosses', 'ref': 'lead.crosses'}, {'id': 'n10', 'kind': 'move', 'span': {'start': 198, 'end': 214, 'line': 1, 'col': 199, 'end_line': 1, 'end_col': 214, 'location': '1:199'}, 'text': 'move meetup east', 'token': 'meetup', 'value': 'east', 'value_raw': 'east'}, {'id': 'n12', 'kind': 'wait', 'span': {'start': 216, 'end': 236, 'line': 1, 'col': 217, 'end_line': 1, 'end_col': 236, 'location': '1:217'}, 'text': 'wait group at meetup', 'actor': 'group', 'token': 'meetup'}, {'id': 'n13', 'kind': 'check', 'span': {'start': 238, 'end': 261, 'line': 1, 'col': 239, 'end_line': 1, 'end_col': 261, 'location': '1:239'}, 'text': 'check transfer within 8', 'metric': 'transfer', 'bound': 8.0, 'op': 'le'}, {'id': 'n15', 'kind': 'probe_decl', 'span': {'start': 264, 'end': 298, 'line': 2, 'col': 1, 'end_line': 2, 'end_col': 34, 'location': '2:1'}, 'text': 'probe transfer, wait_time, ambient', 'names': ['transfer', 'wait_time', 'ambient']}], 'receipt_corroboration': [{'token': 'meetup', 'receipt_value': 'east', 'replay_value': 'east', 'match': True, 'origin': 'scenario.json#/runs/0/meetup'}]}]}, 'b_rev': {'run_id': 'b_rev', 'ordering': {'status': 'confirmed', 'basis': '按 times 时间戳升序确认动作先后', 'events': [{'seq': 0, 'op': 'move', 't': 2, 'raw': ['move', 2]}, {'seq': 1, 'op': 'wait', 't': 4, 'raw': ['wait', 4]}], 'worlds': []}, 'traces': [{'pkg_fingerprints': {'source.txt': '02d48ed08506afd521dda1942bba7487b65b0b385c1a46d4c7e73c3c272fc40f', 'scenario.json': '4421899a3ac682a29801de51b43608e3d79aaf76a9d60604b3392a9bcfdae3e0'}, 'run_id': 'b_rev', 'world_id': 'confirmed', 'ordering_status': 'confirmed', 'ordering_basis': '按 times 时间戳升序确认动作先后', 'path_node_ids': ['n1', 'n2', 'n3', 'n4', 'n9', 'n11', 'n10', 'n12', 'n5', 'n7', 'n13'], 'events': [{'seq': 1, 'kind': 'setup_assign', 'node_id': 'n1', 'node_kind': 'assign', 'span': {'start': 13, 'end': 39, 'line': 1, 'col': 14, 'end_line': 1, 'end_col': 39, 'location': '1:14'}, 'text': 'assign lead, group to west', 'actor': None, 'detail': {'targets': ['lead', 'group'], 'value': 'west', 'refs': [{'ref': 'lead.place', 'kind': 'actor_state', 'origin': 'source.txt#1:14', 'value': 'west'}, {'ref': 'group.place', 'kind': 'actor_state', 'origin': 'source.txt#1:14', 'value': 'west'}]}, 'refs': []}, {'seq': 2, 'kind': 'setup_assign', 'node_id': 'n2', 'node_kind': 'assign', 'span': {'start': 41, 'end': 72, 'line': 1, 'col': 42, 'end_line': 1, 'end_col': 72, 'location': '1:42'}, 'text': 'assign staff, visitors to lobby', 'actor': None, 'detail': {'targets': ['staff', 'visitors'], 'value': 'lobby', 'refs': [{'ref': 'staff.place', 'kind': 'actor_state', 'origin': 'source.txt#1:42', 'value': 'lobby'}, {'ref': 'visitors.place', 'kind': 'actor_state', 'origin': 'source.txt#1:42', 'value': 'lobby'}]}, 'refs': []}, {'seq': 3, 'kind': 'share_token', 'node_id': 'n3', 'node_kind': 'share_token', 'span': {'start': 74, 'end': 92, 'line': 1, 'col': 75, 'end_line': 1, 'end_col': 92, 'location': '1:75'}, 'text': 'share token meetup', 'actor': None, 'detail': {'token': 'meetup', 'initial': 'west', 'initial_source': 'assign_wait_actor:group'}, 'refs': []}, {'seq': 4, 'kind': 'share_token', 'node_id': 'n4', 'node_kind': 'share_token', 'span': {'start': 94, 'end': 111, 'line': 1, 'col': 95, 'end_line': 1, 'end_col': 111, 'location': '1:95'}, 'text': 'share token audio', 'actor': None, 'detail': {'token': 'audio', 'initial': 'lobby', 'initial_source': 'assign_last_base_place'}, 'refs': []}, {'seq': 5, 'kind': 'condition_eval', 'node_id': 'n9', 'node_kind': 'ref', 'span': {'start': 180, 'end': 192, 'line': 1, 'col': 181, 'end_line': 1, 'end_col': 192, 'location': '1:181'}, 'text': 'lead.crosses', 'actor': None, 'detail': {'condition': 'lead.crosses', 'value': True, 'taken': True, 'refs': [{'ref': 'lead.crosses', 'kind': 'input_field', 'origin': '/runs/1/lead/crosses', 'value': True, 'span': {'start': 180, 'end': 192, 'line': 1, 'col': 181, 'end_line': 1, 'end_col': 192, 'location': '1:181'}, 'model_validated': True}]}, 'refs': []}, {'seq': 6, 'kind': 'branch', 'node_id': 'n11', 'node_kind': 'if', 'span': {'start': 177, 'end': 214, 'line': 1, 'col': 178, 'end_line': 1, 'end_col': 214, 'location': '1:178'}, 'text': 'if lead.crosses then move meetup east', 'actor': None, 'detail': {'taken': True, 'condition_value': True, 'then_node_id': 'n10', 'at_time': 2}, 'refs': []}, {'seq': 7, 'kind': 'action_move', 'node_id': 'n10', 'node_kind': 'move', 'span': {'start': 198, 'end': 214, 'line': 1, 'col': 199, 'end_line': 1, 'end_col': 214, 'location': '1:199'}, 'text': 'move meetup east', 'actor': None, 'detail': {'token': 'meetup', 'actor': 'lead', 'at_time': 2, 'timeline_seq': 0, 'before': 'west', 'after': 'east', 'version': 1, 'caused_by_condition': True, 'refs': [{'ref': 'meetup', 'kind': 'shared_token_write', 'origin': 'source.txt#1:199', 'value': 'east', 'version': 1, 'writer_actor': 'lead'}, {'ref': 'times[0]', 'kind': 'simulator_timeline', 'origin': 'scenario.json#/runs/1/times/0', 'value': ['move', 2]}]}, 'refs': []}, {'seq': 8, 'kind': 'wait_bind', 'node_id': 'n12', 'node_kind': 'wait', 'span': {'start': 216, 'end': 236, 'line': 1, 'col': 217, 'end_line': 1, 'end_col': 236, 'location': '1:217'}, 'text': 'wait group at meetup', 'actor': None, 'detail': {'actor': 'group', 'token': 'meetup', 'at_time': 4, 'timeline_seq': 1, 'bound_place': 'east', 'read_version': 1, 'read_version_writer': 'lead', 'read_version_node': 'n10', 'refs': [{'ref': 'meetup', 'kind': 'shared_token_read', 'origin': 'source.txt#1:217', 'value': 'east', 'version': 1}]}, 'refs': []}, {'seq': 9, 'kind': 'node_not_observed', 'node_id': 'n5', 'node_kind': 'switch', 'span': {'start': 113, 'end': 131, 'line': 1, 'col': 114, 'end_line': 1, 'end_col': 131, 'location': '1:114'}, 'text': 'switch light lobby', 'actor': None, 'detail': {'op': 'switch', 'note': '该动作未出现在本运行的设备时间线中，不在实际路径上'}, 'refs': []}, {'seq': 10, 'kind': 'node_not_observed', 'node_id': 'n7', 'node_kind': 'play', 'span': {'start': 153, 'end': 175, 'line': 1, 'col': 154, 'end_line': 1, 'end_col': 175, 'location': '1:154'}, 'text': 'play announcement hall', 'actor': None, 'detail': {'op': 'play', 'note': '该动作未出现在本运行的设备时间线中，不在实际路径上'}, 'refs': []}, {'seq': 11, 'kind': 'check', 'node_id': 'n13', 'node_kind': 'check', 'span': {'start': 238, 'end': 261, 'line': 1, 'col': 239, 'end_line': 1, 'end_col': 261, 'location': '1:239'}, 'text': 'check transfer within 8', 'actor': None, 'detail': {'node_id': 'n13', 'metric': 'transfer', 'value': 4, 'op': 'le', 'bound': 8.0, 'passed': True, 'span': {'start': 238, 'end': 261, 'line': 1, 'col': 239, 'end_line': 1, 'end_col': 261, 'location': '1:239'}}, 'refs': []}], 'branch_decisions': [{'if_node_id': 'n11', 'condition_node_id': 'n9', 'condition_text': 'lead.crosses', 'value': True, 'taken': True, 'span': {'start': 177, 'end': 214, 'line': 1, 'col': 178, 'end_line': 1, 'end_col': 214, 'location': '1:178'}, 'refs': [{'ref': 'lead.crosses', 'kind': 'input_field', 'origin': '/runs/1/lead/crosses', 'value': True, 'span': {'start': 180, 'end': 192, 'line': 1, 'col': 181, 'end_line': 1, 'end_col': 192, 'location': '1:181'}, 'model_validated': True}], 'run_id': 'b_rev', 'world_id': 'confirmed'}], 'token_objects': [{'name': 'meetup', 'declared_node_id': 'n3', 'initial_value': 'west', 'initial_source': 'assign_wait_actor:group', 'versions': [{'version': 0, 'value': 'west', 'kind': 'initial', 'node_id': 'n3', 'at_time': None, 'writer_actor': 'setup', 'condition_node_id': None, 'source_span': {'start': 74, 'end': 92, 'line': 1, 'col': 75, 'end_line': 1, 'end_col': 92, 'location': '1:75'}}, {'version': 1, 'value': 'east', 'kind': 'rewrite', 'node_id': 'n10', 'at_time': 2, 'writer_actor': 'lead', 'condition_node_id': 'n11', 'timeline_seq': 0, 'source_span': {'start': 198, 'end': 214, 'line': 1, 'col': 199, 'end_line': 1, 'end_col': 214, 'location': '1:199'}}], 'read_events': [{'event_seq': 9, 'node_id': 'n12', 'at_time': 4, 'version': 1, 'bound_place': 'east'}]}, {'name': 'audio', 'declared_node_id': 'n4', 'initial_value': 'lobby', 'initial_source': 'assign_last_base_place', 'versions': [{'version': 0, 'value': 'lobby', 'kind': 'initial', 'node_id': 'n4', 'at_time': None, 'writer_actor': 'setup', 'condition_node_id': None, 'source_span': {'start': 94, 'end': 111, 'line': 1, 'col': 95, 'end_line': 1, 'end_col': 111, 'location': '1:95'}}], 'read_events': []}], 'constraint_findings': [], 'observations': [{'seq': 1, 'channel': 'timeline', 'target': 'runs[1].times', 'allowed': True, 'detail': {'events': [{'seq': 0, 'op': 'move', 't': 2, 'raw': ['move', 2]}, {'seq': 1, 'op': 'wait', 't': 4, 'raw': ['wait', 4]}]}}, {'seq': 2, 'channel': 'input', 'target': 'lead.crosses', 'allowed': True, 'detail': {'value': True, 'origin': '/runs/1/lead/crosses'}}, {'seq': 3, 'channel': 'probe:transfer', 'target': 'transfer', 'allowed': True, 'detail': {'value': 4}}, {'seq': 4, 'channel': 'probe:transfer', 'target': 'transfer', 'allowed': True, 'detail': {'value': 4}}, {'seq': 5, 'channel': 'probe:wait_time', 'target': 'wait_time', 'allowed': True, 'detail': {'value': 4}}, {'seq': 6, 'channel': 'probe:ambient', 'target': 'ambient', 'allowed': True, 'detail': {'value': None}}, {'seq': 7, 'channel': 'token_receipt', 'target': 'meetup', 'allowed': True, 'detail': {'value': 'east', 'origin': '/runs/1/meetup'}}, {'seq': 8, 'channel': 'token_receipt', 'target': 'audio', 'allowed': False, 'detail': {'reason': '运行记录未提供该共享对象回执'}}], 'probes': {'transfer': 4, 'wait_time': 4, 'ambient': None}, 'checks': [{'node_id': 'n13', 'metric': 'transfer', 'value': 4, 'op': 'le', 'bound': 8.0, 'passed': True, 'span': {'start': 238, 'end': 261, 'line': 1, 'col': 239, 'end_line': 1, 'end_col': 261, 'location': '1:239'}}], 'nodes': [{'id': 'scene14', 'kind': 'scene', 'span': {'start': 0, 'end': 263, 'line': 1, 'col': 1, 'end_line': 1, 'end_col': 263, 'location': '1:1'}, 'text': 'scene gala { assign lead, group to west; assign staff, visitors to lobby; share token meetup; share token audio; switch light lobby; if staff.night then play announcement hall; if lead.crosses then move meetup east; wait group at meetup; check transfer within 8 }', 'name': 'gala', 'source_name': 'source.txt'}, {'id': 'n1', 'kind': 'assign', 'span': {'start': 13, 'end': 39, 'line': 1, 'col': 14, 'end_line': 1, 'end_col': 39, 'location': '1:14'}, 'text': 'assign lead, group to west', 'targets': ['lead', 'group'], 'value': 'west', 'value_raw': 'west'}, {'id': 'n2', 'kind': 'assign', 'span': {'start': 41, 'end': 72, 'line': 1, 'col': 42, 'end_line': 1, 'end_col': 72, 'location': '1:42'}, 'text': 'assign staff, visitors to lobby', 'targets': ['staff', 'visitors'], 'value': 'lobby', 'value_raw': 'lobby'}, {'id': 'n3', 'kind': 'share_token', 'span': {'start': 74, 'end': 92, 'line': 1, 'col': 75, 'end_line': 1, 'end_col': 92, 'location': '1:75'}, 'text': 'share token meetup', 'name': 'meetup', 'initial': None, 'initial_raw': None}, {'id': 'n4', 'kind': 'share_token', 'span': {'start': 94, 'end': 111, 'line': 1, 'col': 95, 'end_line': 1, 'end_col': 111, 'location': '1:95'}, 'text': 'share token audio', 'name': 'audio', 'initial': None, 'initial_raw': None}, {'id': 'n5', 'kind': 'switch', 'span': {'start': 113, 'end': 131, 'line': 1, 'col': 114, 'end_line': 1, 'end_col': 131, 'location': '1:114'}, 'text': 'switch light lobby', 'object': 'light', 'value': 'lobby', 'value_raw': 'lobby'}, {'id': 'n8', 'kind': 'if', 'span': {'start': 133, 'end': 175, 'line': 1, 'col': 134, 'end_line': 1, 'end_col': 175, 'location': '1:134'}, 'text': 'if staff.night then play announcement hall', 'condition': {'id': 'n6', 'kind': 'ref', 'span': {'start': 136, 'end': 147, 'line': 1, 'col': 137, 'end_line': 1, 'end_col': 147, 'location': '1:137'}, 'text': 'staff.night', 'ref': 'staff.night'}, 'then': {'id': 'n7', 'kind': 'play', 'span': {'start': 153, 'end': 175, 'line': 1, 'col': 154, 'end_line': 1, 'end_col': 175, 'location': '1:154'}, 'text': 'play announcement hall', 'object': 'announcement', 'value': 'hall', 'value_raw': 'hall'}, 'else': None}, {'id': 'n6', 'kind': 'ref', 'span': {'start': 136, 'end': 147, 'line': 1, 'col': 137, 'end_line': 1, 'end_col': 147, 'location': '1:137'}, 'text': 'staff.night', 'ref': 'staff.night'}, {'id': 'n7', 'kind': 'play', 'span': {'start': 153, 'end': 175, 'line': 1, 'col': 154, 'end_line': 1, 'end_col': 175, 'location': '1:154'}, 'text': 'play announcement hall', 'object': 'announcement', 'value': 'hall', 'value_raw': 'hall'}, {'id': 'n11', 'kind': 'if', 'span': {'start': 177, 'end': 214, 'line': 1, 'col': 178, 'end_line': 1, 'end_col': 214, 'location': '1:178'}, 'text': 'if lead.crosses then move meetup east', 'condition': {'id': 'n9', 'kind': 'ref', 'span': {'start': 180, 'end': 192, 'line': 1, 'col': 181, 'end_line': 1, 'end_col': 192, 'location': '1:181'}, 'text': 'lead.crosses', 'ref': 'lead.crosses'}, 'then': {'id': 'n10', 'kind': 'move', 'span': {'start': 198, 'end': 214, 'line': 1, 'col': 199, 'end_line': 1, 'end_col': 214, 'location': '1:199'}, 'text': 'move meetup east', 'token': 'meetup', 'value': 'east', 'value_raw': 'east'}, 'else': None}, {'id': 'n9', 'kind': 'ref', 'span': {'start': 180, 'end': 192, 'line': 1, 'col': 181, 'end_line': 1, 'end_col': 192, 'location': '1:181'}, 'text': 'lead.crosses', 'ref': 'lead.crosses'}, {'id': 'n10', 'kind': 'move', 'span': {'start': 198, 'end': 214, 'line': 1, 'col': 199, 'end_line': 1, 'end_col': 214, 'location': '1:199'}, 'text': 'move meetup east', 'token': 'meetup', 'value': 'east', 'value_raw': 'east'}, {'id': 'n12', 'kind': 'wait', 'span': {'start': 216, 'end': 236, 'line': 1, 'col': 217, 'end_line': 1, 'end_col': 236, 'location': '1:217'}, 'text': 'wait group at meetup', 'actor': 'group', 'token': 'meetup'}, {'id': 'n13', 'kind': 'check', 'span': {'start': 238, 'end': 261, 'line': 1, 'col': 239, 'end_line': 1, 'end_col': 261, 'location': '1:239'}, 'text': 'check transfer within 8', 'metric': 'transfer', 'bound': 8.0, 'op': 'le'}, {'id': 'n15', 'kind': 'probe_decl', 'span': {'start': 264, 'end': 298, 'line': 2, 'col': 1, 'end_line': 2, 'end_col': 34, 'location': '2:1'}, 'text': 'probe transfer, wait_time, ambient', 'names': ['transfer', 'wait_time', 'ambient']}], 'receipt_corroboration': [{'token': 'meetup', 'receipt_value': 'east', 'replay_value': 'east', 'match': True, 'origin': 'scenario.json#/runs/1/meetup'}]}]}}, 'run_verdicts': {'b_old': {'missed_meetup': {'target': 'missed_meetup', 'status': 'confirmed', 'value': True, 'title': '确认错过约定集合点', 'summary': "group 的 wait 实际绑定 'east'，不同于约定集合点 'west'；差异由 lead 在此前改写同一共享对象造成。", 'chain': [{'seq': 3, 'node_id': 'n3', 'kind': 'share', 'summary': "声明共享集结对象 meetup，约定初始地点 'west'", 'refs': []}, {'seq': 6, 'node_id': 'n11', 'kind': 'condition_choice', 'summary': '选择条件 lead.crosses 求值为 True，then 分支被采用', 'refs': [{'ref': 'lead.crosses', 'kind': 'input_field', 'origin': '/runs/0/lead/crosses', 'value': True, 'span': {'start': 180, 'end': 192, 'line': 1, 'col': 181, 'end_line': 1, 'end_col': 192, 'location': '1:181'}, 'model_validated': True}]}, {'seq': 7, 'node_id': 'n10', 'kind': 'shared_rewrite', 'summary': "演员 lead 在 t=3 把共享对象 meetup 从 'west' 改写为 'east'（版本 v1，来源 0 号时间线记录）", 'refs': []}, {'seq': 8, 'node_id': 'n12', 'kind': 'wait_bind', 'summary': "演员 group 在 t=5 执行 wait at meetup，动态读到当前值 'east'（读取版本 v1，写入者 lead）", 'refs': []}], 'preconditions': [{'kind': 'input_choice', 'condition': 'lead.crosses', 'required_value': True, 'observed_value': True, 'ref': 'lead.crosses', 'origin': '/runs/0/lead/crosses', 'reason': '只有条件为真，lead 的 move 改写才在本路径可达'}, {'kind': 'ordering_relation', 'relation': 'rewrite_before_wait', 'rewrite_at': 3, 'wait_at': 5, 'rewrite_node': 'n10', 'wait_node': 'n12', 'origin': 'scenario.json#/runs/b_old/times', 'reason': '共享对象的改写必须先于 group 的 wait 动态绑定，才会改变等待地点'}, {'kind': 'shared_object_identity', 'token': 'meetup', 'agreed_value': 'west', 'reason': 'assign 建立的约定地点与 share 的是同一个引用对象'}], 'metrics': {'agreed_place': 'west', 'waited_place': 'east', 'rewrite_before_wait': True, 'order': ['action_move', 'wait_bind'], 'path_order': ["move@t=3 lead 改写 meetup: 'west'→'east'", "wait@t=5 group at meetup 绑定 'east'"], 'receipt': {'token': 'meetup', 'receipt_value': 'east', 'replay_value': 'east', 'match': True, 'origin': 'scenario.json#/runs/0/meetup'}}, 'world_id': 'confirmed', 'run_id': 'b_old', 'ordering': {'status': 'confirmed', 'basis': '按 times 时间戳升序确认动作先后', 'events': [{'seq': 0, 'op': 'move', 't': 3, 'raw': ['move', 3]}, {'seq': 1, 'op': 'wait', 't': 5, 'raw': ['wait', 5]}], 'worlds': []}}, 'shorter_wait': {'target': 'shorter_wait', 'run_id': 'b_old', 'status': 'recorded', 'title': '目标 shorter_wait 的单运行观测事实', 'summary': '该目标为对照型结论，需在 comparison 中跨运行核定。', 'metrics': {'probes': {'transfer': 5, 'wait_time': 5, 'ambient': None}, 'checks': [{'node_id': 'n13', 'metric': 'transfer', 'value': 5, 'op': 'le', 'bound': 8.0, 'passed': True, 'span': {'start': 238, 'end': 261, 'line': 1, 'col': 239, 'end_line': 1, 'end_col': 261, 'location': '1:239'}}], 'events': [{'kind': 'action_move', 'node_id': 'n10', 'at_time': 3, 'op': None}, {'kind': 'wait_bind', 'node_id': 'n12', 'at_time': 5, 'op': None}, {'kind': 'check', 'node_id': 'n13', 'at_time': None, 'op': 'le'}]}, 'ordering': {'status': 'confirmed', 'basis': '按 times 时间戳升序确认动作先后', 'events': [{'seq': 0, 'op': 'move', 't': 3, 'raw': ['move', 3]}, {'seq': 1, 'op': 'wait', 't': 5, 'raw': ['wait', 5]}], 'worlds': []}}}, 'b_rev': {'missed_meetup': {'target': 'missed_meetup', 'status': 'confirmed', 'value': True, 'title': '确认错过约定集合点', 'summary': "group 的 wait 实际绑定 'east'，不同于约定集合点 'west'；差异由 lead 在此前改写同一共享对象造成。", 'chain': [{'seq': 3, 'node_id': 'n3', 'kind': 'share', 'summary': "声明共享集结对象 meetup，约定初始地点 'west'", 'refs': []}, {'seq': 6, 'node_id': 'n11', 'kind': 'condition_choice', 'summary': '选择条件 lead.crosses 求值为 True，then 分支被采用', 'refs': [{'ref': 'lead.crosses', 'kind': 'input_field', 'origin': '/runs/1/lead/crosses', 'value': True, 'span': {'start': 180, 'end': 192, 'line': 1, 'col': 181, 'end_line': 1, 'end_col': 192, 'location': '1:181'}, 'model_validated': True}]}, {'seq': 7, 'node_id': 'n10', 'kind': 'shared_rewrite', 'summary': "演员 lead 在 t=2 把共享对象 meetup 从 'west' 改写为 'east'（版本 v1，来源 0 号时间线记录）", 'refs': []}, {'seq': 8, 'node_id': 'n12', 'kind': 'wait_bind', 'summary': "演员 group 在 t=4 执行 wait at meetup，动态读到当前值 'east'（读取版本 v1，写入者 lead）", 'refs': []}], 'preconditions': [{'kind': 'input_choice', 'condition': 'lead.crosses', 'required_value': True, 'observed_value': True, 'ref': 'lead.crosses', 'origin': '/runs/1/lead/crosses', 'reason': '只有条件为真，lead 的 move 改写才在本路径可达'}, {'kind': 'ordering_relation', 'relation': 'rewrite_before_wait', 'rewrite_at': 2, 'wait_at': 4, 'rewrite_node': 'n10', 'wait_node': 'n12', 'origin': 'scenario.json#/runs/b_rev/times', 'reason': '共享对象的改写必须先于 group 的 wait 动态绑定，才会改变等待地点'}, {'kind': 'shared_object_identity', 'token': 'meetup', 'agreed_value': 'west', 'reason': 'assign 建立的约定地点与 share 的是同一个引用对象'}], 'metrics': {'agreed_place': 'west', 'waited_place': 'east', 'rewrite_before_wait': True, 'order': ['action_move', 'wait_bind'], 'path_order': ["move@t=2 lead 改写 meetup: 'west'→'east'", "wait@t=4 group at meetup 绑定 'east'"], 'receipt': {'token': 'meetup', 'receipt_value': 'east', 'replay_value': 'east', 'match': True, 'origin': 'scenario.json#/runs/1/meetup'}}, 'world_id': 'confirmed', 'run_id': 'b_rev', 'ordering': {'status': 'confirmed', 'basis': '按 times 时间戳升序确认动作先后', 'events': [{'seq': 0, 'op': 'move', 't': 2, 'raw': ['move', 2]}, {'seq': 1, 'op': 'wait', 't': 4, 'raw': ['wait', 4]}], 'worlds': []}}, 'shorter_wait': {'target': 'shorter_wait', 'run_id': 'b_rev', 'status': 'recorded', 'title': '目标 shorter_wait 的单运行观测事实', 'summary': '该目标为对照型结论，需在 comparison 中跨运行核定。', 'metrics': {'probes': {'transfer': 4, 'wait_time': 4, 'ambient': None}, 'checks': [{'node_id': 'n13', 'metric': 'transfer', 'value': 4, 'op': 'le', 'bound': 8.0, 'passed': True, 'span': {'start': 238, 'end': 261, 'line': 1, 'col': 239, 'end_line': 1, 'end_col': 261, 'location': '1:239'}}], 'events': [{'kind': 'action_move', 'node_id': 'n10', 'at_time': 2, 'op': None}, {'kind': 'wait_bind', 'node_id': 'n12', 'at_time': 4, 'op': None}, {'kind': 'check', 'node_id': 'n13', 'at_time': None, 'op': 'le'}]}, 'ordering': {'status': 'confirmed', 'basis': '按 times 时间戳升序确认动作先后', 'events': [{'seq': 0, 'op': 'move', 't': 2, 'raw': ['move', 2]}, {'seq': 1, 'op': 'wait', 't': 4, 'raw': ['wait', 4]}], 'worlds': []}}}}, 'assessments': [{'classification': 'reproduced', 'label': '结论在缩减场景复现，且关键因果前提未变', 'old_signature': {'status': 'confirmed', 'value': True, 'agreed_place': 'west', 'waited_place': 'east', 'rewrite_before_wait': True, 'order': ['action_move', 'wait_bind'], 'receipt_match': True}, 'candidate_signature': {'status': 'confirmed', 'value': True, 'agreed_place': 'west', 'waited_place': 'east', 'rewrite_before_wait': True, 'order': ['action_move', 'wait_bind'], 'receipt_match': True}, 'premise_changes': [], 'question': 'missed_meetup', 'old_verdict': {'target': 'missed_meetup', 'status': 'confirmed', 'value': True, 'title': '确认错过约定集合点', 'summary': "group 的 wait 实际绑定 'east'，不同于约定集合点 'west'；差异由 lead 在此前改写同一共享对象造成。", 'chain': [{'seq': 3, 'node_id': 'n3', 'kind': 'share', 'summary': "声明共享集结对象 meetup，约定初始地点 'west'", 'refs': []}, {'seq': 6, 'node_id': 'n11', 'kind': 'condition_choice', 'summary': '选择条件 lead.crosses 求值为 True，then 分支被采用', 'refs': [{'ref': 'lead.crosses', 'kind': 'input_field', 'origin': '/runs/0/lead/crosses', 'value': True, 'span': {'start': 180, 'end': 192, 'line': 1, 'col': 181, 'end_line': 1, 'end_col': 192, 'location': '1:181'}, 'model_validated': True}]}, {'seq': 7, 'node_id': 'n10', 'kind': 'shared_rewrite', 'summary': "演员 lead 在 t=3 把共享对象 meetup 从 'west' 改写为 'east'（版本 v1，来源 0 号时间线记录）", 'refs': []}, {'seq': 8, 'node_id': 'n12', 'kind': 'wait_bind', 'summary': "演员 group 在 t=5 执行 wait at meetup，动态读到当前值 'east'（读取版本 v1，写入者 lead）", 'refs': []}], 'preconditions': [{'kind': 'input_choice', 'condition': 'lead.crosses', 'required_value': True, 'observed_value': True, 'ref': 'lead.crosses', 'origin': '/runs/0/lead/crosses', 'reason': '只有条件为真，lead 的 move 改写才在本路径可达'}, {'kind': 'ordering_relation', 'relation': 'rewrite_before_wait', 'rewrite_at': 3, 'wait_at': 5, 'rewrite_node': 'n10', 'wait_node': 'n12', 'origin': 'scenario.json#/runs/b_old/times', 'reason': '共享对象的改写必须先于 group 的 wait 动态绑定，才会改变等待地点'}, {'kind': 'shared_object_identity', 'token': 'meetup', 'agreed_value': 'west', 'reason': 'assign 建立的约定地点与 share 的是同一个引用对象'}], 'metrics': {'agreed_place': 'west', 'waited_place': 'east', 'rewrite_before_wait': True, 'order': ['action_move', 'wait_bind'], 'path_order': ["move@t=3 lead 改写 meetup: 'west'→'east'", "wait@t=5 group at meetup 绑定 'east'"], 'receipt': {'token': 'meetup', 'receipt_value': 'east', 'replay_value': 'east', 'match': True, 'origin': 'scenario.json#/runs/0/meetup'}}, 'world_id': 'confirmed', 'run_id': 'b_old', 'ordering': {'status': 'confirmed', 'basis': '按 times 时间戳升序确认动作先后', 'events': [{'seq': 0, 'op': 'move', 't': 3, 'raw': ['move', 3]}, {'seq': 1, 'op': 'wait', 't': 5, 'raw': ['wait', 5]}], 'worlds': []}}, 'candidate_verdict': {'target': 'missed_meetup', 'status': 'confirmed', 'value': True, 'title': '确认错过约定集合点', 'summary': "group 的 wait 实际绑定 'east'，不同于约定集合点 'west'；差异由 lead 在此前改写同一共享对象造成。", 'chain': [{'seq': 3, 'node_id': 'n3', 'kind': 'share', 'summary': "声明共享集结对象 meetup，约定初始地点 'west'", 'refs': []}, {'seq': 6, 'node_id': 'n11', 'kind': 'condition_choice', 'summary': '选择条件 lead.crosses 求值为 True，then 分支被采用', 'refs': [{'ref': 'lead.crosses', 'kind': 'input_field', 'origin': '/runs/1/lead/crosses', 'value': True, 'span': {'start': 180, 'end': 192, 'line': 1, 'col': 181, 'end_line': 1, 'end_col': 192, 'location': '1:181'}, 'model_validated': True}]}, {'seq': 7, 'node_id': 'n10', 'kind': 'shared_rewrite', 'summary': "演员 lead 在 t=2 把共享对象 meetup 从 'west' 改写为 'east'（版本 v1，来源 0 号时间线记录）", 'refs': []}, {'seq': 8, 'node_id': 'n12', 'kind': 'wait_bind', 'summary': "演员 group 在 t=4 执行 wait at meetup，动态读到当前值 'east'（读取版本 v1，写入者 lead）", 'refs': []}], 'preconditions': [{'kind': 'input_choice', 'condition': 'lead.crosses', 'required_value': True, 'observed_value': True, 'ref': 'lead.crosses', 'origin': '/runs/1/lead/crosses', 'reason': '只有条件为真，lead 的 move 改写才在本路径可达'}, {'kind': 'ordering_relation', 'relation': 'rewrite_before_wait', 'rewrite_at': 2, 'wait_at': 4, 'rewrite_node': 'n10', 'wait_node': 'n12', 'origin': 'scenario.json#/runs/b_rev/times', 'reason': '共享对象的改写必须先于 group 的 wait 动态绑定，才会改变等待地点'}, {'kind': 'shared_object_identity', 'token': 'meetup', 'agreed_value': 'west', 'reason': 'assign 建立的约定地点与 share 的是同一个引用对象'}], 'metrics': {'agreed_place': 'west', 'waited_place': 'east', 'rewrite_before_wait': True, 'order': ['action_move', 'wait_bind'], 'path_order': ["move@t=2 lead 改写 meetup: 'west'→'east'", "wait@t=4 group at meetup 绑定 'east'"], 'receipt': {'token': 'meetup', 'receipt_value': 'east', 'replay_value': 'east', 'match': True, 'origin': 'scenario.json#/runs/1/meetup'}}, 'world_id': 'confirmed', 'run_id': 'b_rev', 'ordering': {'status': 'confirmed', 'basis': '按 times 时间戳升序确认动作先后', 'events': [{'seq': 0, 'op': 'move', 't': 2, 'raw': ['move', 2]}, {'seq': 1, 'op': 'wait', 't': 4, 'raw': ['wait', 4]}], 'worlds': []}}}, {'question': 'shorter_wait', 'classification': 'reproduced', 'label': '时序收益在对照运行的实际差异中复现，且不依赖集合点顺序前提', 'verdict': {'target': 'shorter_wait', 'status': 'confirmed', 'value': True, 'title': '转场等待确实缩短', 'summary': '转场完成时刻 transfer：b_old=5 分钟 → b_rev=4 分钟，实际缩短 1 分钟；wait_time 观测点 5 → 4（差 1）。', 'chain': [{'seq': 7, 'node_id': 'n10', 'kind': 'action_move', 'summary': "b_old / action_move：token='meetup', at_time=3, before='west', after='east'", 'refs': []}, {'seq': 8, 'node_id': 'n12', 'kind': 'wait_bind', 'summary': "b_old / wait_bind：token='meetup', at_time=5, bound_place='east'", 'refs': []}, {'seq': 11, 'node_id': 'n13', 'kind': 'check', 'summary': "b_old / check：metric='transfer', value=5, op='le', bound=8.0, passed=True", 'refs': []}, {'seq': 7, 'node_id': 'n10', 'kind': 'action_move', 'summary': "b_rev / action_move：token='meetup', at_time=2, before='west', after='east'", 'refs': []}, {'seq': 8, 'node_id': 'n12', 'kind': 'wait_bind', 'summary': "b_rev / wait_bind：token='meetup', at_time=4, bound_place='east'", 'refs': []}, {'seq': 11, 'node_id': 'n13', 'kind': 'check', 'summary': "b_rev / check：metric='transfer', value=4, op='le', bound=8.0, passed=True", 'refs': []}], 'preconditions': [{'kind': 'timeline_observations', 'reason': '差异完全由 times 时间戳观测决定，不依赖集合点先后前提', 'old_run': 'b_old', 'candidate_run': 'b_rev'}], 'metrics': {'transfer_old': 5, 'transfer_candidate': 4, 'delta_minutes': 1, 'wait_time_old': 5, 'wait_time_candidate': 4, 'wait_time_delta': 1, 'checks_old': [{'node_id': 'n13', 'metric': 'transfer', 'value': 5, 'op': 'le', 'bound': 8.0, 'passed': True, 'span': {'start': 238, 'end': 261, 'line': 1, 'col': 239, 'end_line': 1, 'end_col': 261, 'location': '1:239'}}], 'checks_candidate': [{'node_id': 'n13', 'metric': 'transfer', 'value': 4, 'op': 'le', 'bound': 8.0, 'passed': True, 'span': {'start': 238, 'end': 261, 'line': 1, 'col': 239, 'end_line': 1, 'end_col': 261, 'location': '1:239'}}]}}}], 'prior_review': [{'ref': 'RE2', 'run': 'b_old', 'scope': ['missed_meetup'], 'linked_contract': 'mapB-v1', 'checks': [{'target': 'missed_meetup', 'status': 'confirmed', 'value': True, 'title': '确认错过约定集合点', 'summary': "group 的 wait 实际绑定 'east'，不同于约定集合点 'west'；差异由 lead 在此前改写同一共享对象造成。", 'chain_length': 4}], 'verified': True}], 'blocking_decision': {'decision': 'block_formal_trial', 'conclusion': '旧反例的因果前提在修订候选运行中仍然成立，旧反例可以阻止该建议进入正式试行。', 'items': [{'prior_ref': 'RE2', 'prior_run': 'b_old', 'target': 'missed_meetup', 'prior_verified_on_its_run': True, 'chain_on_candidate': {'replayable': True, 'basis': '候选运行仍满足 move 先于 wait 的改写链', 'signature': {'status': 'confirmed', 'value': True, 'agreed_place': 'west', 'waited_place': 'east', 'rewrite_before_wait': True, 'order': ['action_move', 'wait_bind'], 'receipt_match': True}}}], 'separate_approvals': [{'target': 'missed_meetup', 'decision': 'do_not_approve', 'basis': '旧反例链在修订版仍复现，该建议不能进入正式试行'}, {'target': 'shorter_wait', 'decision': 'approve_separately', 'basis': '时序收益在对照运行的实际差异中复现，且不依赖集合点顺序前提', 'actual_delta_minutes': 1, 'boundary': '仅核准计时收益部分；不覆盖集合点安全前提'}], 'replay_boundary': {'package_folder': '/workspace/fixtures/script_b', 'source_sha256': '02d48ed08506afd521dda1942bba7487b65b0b385c1a46d4c7e73c3c272fc40f', 'scenario_sha256': '4421899a3ac682a29801de51b43608e3d79aaf76a9d60604b3392a9bcfdae3e0', 'comparison_old': 'b_old', 'comparison_candidate': 'b_rev', 'replay_runs': ['b_old', 'b_rev'], 'tool': 'scenelang 1.0.0', 'rule': '结论仅在上述字节指纹与运行记录构成的重放边界内有效；换脚本/换对照运行必须重新编译与核定。'}, 'note': '本核定只处理‘旧反例能否阻止当前修订建议’；不替代正式试行的安全审查。'}, 'residual_uncertainty': []}, 'expected': {'runs': {'b_old': {'ordering_status': 'confirmed', 'aggregate': {'status': 'confirmed', 'value': True}, 'worlds': [{'status': 'confirmed', 'value': True}]}, 'b_rev': {'ordering_status': 'confirmed', 'aggregate': {'status': 'confirmed', 'value': True}, 'worlds': [{'status': 'confirmed', 'value': True}]}}, 'assessments': [{'question': 'missed_meetup', 'classification': 'reproduced', 'old': {'status': 'confirmed', 'value': True}, 'candidate': {'status': 'confirmed', 'value': True}, 'premise_changes': []}, {'question': 'shorter_wait', 'classification': 'reproduced', 'delta_minutes': 1, 'transfer_old': 5, 'transfer_candidate': 4}], 'blocking_decision': 'block_formal_trial', 'blocking_items': [{'prior_ref': 'RE2', 'target': 'missed_meetup', 'chain_on_candidate': True}], 'separate_approvals': [{'target': 'missed_meetup', 'decision': 'do_not_approve'}, {'target': 'shorter_wait', 'decision': 'approve_separately'}]}}


# ---------------- 表达式求值（与 scenelang.runtime 同语义） ----------------

def eval_expr(expr, inputs):
    kind = expr.get("kind")
    if kind == "literal":
        return expr.get("value")
    if kind == "ref":
        actor, field = expr["ref"].split(".", 1)
        return inputs[actor][field]
    if kind == "unary":
        return not bool(eval_expr(expr.get("operand"), inputs))
    if kind == "binary":
        op = expr.get("op")
        if op == "and":
            return bool(eval_expr(expr["left"], inputs)) and bool(eval_expr(expr["right"], inputs))
        if op == "or":
            return bool(eval_expr(expr["left"], inputs)) or bool(eval_expr(expr["right"], inputs))
        left = eval_expr(expr["left"], inputs)
        right = eval_expr(expr["right"], inputs)
        return {
            "eq": lambda a, b: a == b, "ne": lambda a, b: a != b,
            "lt": lambda a, b: a < b, "le": lambda a, b: a <= b,
            "gt": lambda a, b: a > b, "ge": lambda a, b: a >= b,
        }[op](left, right)
    raise RuntimeError("未知表达式节点: %r" % (kind,))


# ---------------- 时间线与顺序世界 ----------------

def timeline_events(run):
    out = []
    for seq, entry in enumerate(run.get("times", [])):
        out.append({"seq": seq, "op": str(entry[0]), "t": int(entry[1])})
    return out


def tie_worlds(events):
    groups = []
    for e in sorted(events, key=lambda x: (x["t"], x["seq"])):
        if groups and groups[-1][0]["t"] == e["t"]:
            groups[-1].append(e)
        else:
            groups.append([e])
    perms = []

    def rec(gi, acc):
        if gi == len(groups):
            perms.append(list(acc))
            return
        g = groups[gi]
        if len(g) == 1:
            rec(gi + 1, acc + g)
        else:
            for p in itertools.permutations(g):
                rec(gi + 1, acc + list(p))

    rec(0, [])
    worlds = []
    seen = set()
    for order in perms:
        ops = tuple(e["op"] for e in order)
        if ops in seen:
            continue
        seen.add(ops)
        pre = []
        for a, b in zip(order, order[1:]):
            if a["t"] == b["t"]:
                pre.append({"kind": "ordering_tie_break",
                            "relation": "%s_before_%s" % (a["op"], b["op"]),
                            "at_timestamp": a["t"]})
        worlds.append({"world_id": "w_" + "_".join(ops), "events": order,
                       "preconditions": pre})
    return worlds


def resolve_order(run, plan_ops):
    evs = timeline_events(run)
    rel = [e for e in evs if e["op"] in plan_ops]
    if run.get("time_order") == "unknown":
        return "unknown", tie_worlds(rel)
    ordered = sorted(rel, key=lambda e: (e["t"], e["seq"]))
    tie = any(i + 1 < len(ordered) and ordered[i + 1]["t"] == ordered[i]["t"]
              for i in range(len(ordered) - 1))
    if tie:
        return "unknown", tie_worlds(rel)
    return "confirmed", [{"world_id": "confirmed", "events": ordered, "preconditions": []}]


# ---------------- 计划节点索引 ----------------

def iter_statements(stmts):
    for s in stmts:
        yield s
        if s.get("kind") == "if":
            if s.get("then"):
                yield from iter_statements([s["then"]])
            if s.get("else"):
                yield from iter_statements([s["else"]])


def index_actions(plan):
    idx = {}
    for s in iter_statements(plan.get("statements", [])):
        k = s.get("kind")
        op = {"wait": "wait", "move": "move", "switch": "switch", "play": "play"}.get(k)
        if op:
            idx.setdefault(op, []).append(s)
    return idx


def find_enclosing_if(plan, target_id):
    for s in iter_statements(plan.get("statements", [])):
        if s.get("kind") == "if":
            then_ids = [n.get("id") for n in iter_statements([s["then"]])] if s.get("then") else []
            else_ids = [n.get("id") for n in iter_statements([s["else"]])] if s.get("else") else []
            if target_id in then_ids or target_id in else_ids:
                return s
    return None


# ---------------- 模型约束 ----------------

def check_constraints(model, run):
    findings = []
    if not model:
        return findings
    valid = set(model.get("valid_vars", []))
    checks = {c.get("var"): c.get("type") for c in model.get("checks", [])}
    for actor, fields in (run.get("inputs") or {}).items():
        for field, value in fields.items():
            dotted = actor + "." + field
            if dotted not in checks and field not in valid:
                findings.append({"constraint": "valid_vars", "var": dotted, "status": "violation"})
            t = checks.get(dotted) or checks.get(field)
            if t == "bool" and not isinstance(value, bool):
                findings.append({"constraint": "type", "var": dotted, "status": "violation", "expected": t})
            if t == "int" and (not isinstance(value, int) or isinstance(value, bool)):
                findings.append({"constraint": "type", "var": dotted, "status": "violation", "expected": t})
            if model.get("max_delay") is not None and field.endswith("delay") and isinstance(value, (int, float)):
                if value > model["max_delay"]:
                    findings.append({"constraint": "max_delay", "var": dotted,
                                      "value": value, "bound": model["max_delay"], "status": "violation"})
    return findings


# ---------------- 单世界重放 ----------------

def replay_world(plan, run, world):
    actions = index_actions(plan)
    events = []
    tokens = {}
    actors = {}
    base_place = None
    seq = 0

    def add(kind, node, **detail):
        nonlocal seq
        seq += 1
        events.append({"seq": seq, "kind": kind, "node_id": (node or {}).get("id"),
                       "node_kind": (node or {}).get("kind"), "detail": detail})

    for s in plan.get("statements", []):
        k = s.get("kind")
        if k == "assign":
            for t in s.get("targets", []):
                actors[t] = {"place": s.get("value")}
            base_place = s.get("value")
            add("setup_assign", s, value=s.get("value"), targets=s.get("targets"))
        elif k == "share_token":
            init = s.get("initial")
            if init is None:
                init = base_place
            tokens[s["name"]] = {"current": init, "versions": [
                {"version": 0, "value": init, "writer_actor": "setup", "node_id": s.get("id")}]}
            add("share_token", s, token=s["name"], initial=init)

    used = {}
    for ev in world["events"]:
        op = ev["op"]
        nodes = actions.get(op, [])
        if not nodes:
            add("unmatched_observation", None, op=op, t=ev["t"])
            continue
        i = used.get(op, 0)
        node = nodes[i] if i < len(nodes) else nodes[-1]
        used[op] = i + 1
        if op == "wait":
            cell = tokens.get(node["token"]) or {"current": None, "versions": []}
            tokens[node["token"]] = cell
            ver = cell["versions"][-1] if cell["versions"] else {"writer_actor": None, "node_id": None}
            add("wait_bind", node, actor=node.get("actor"), token=node["token"],
                at_time=ev["t"], bound_place=cell["current"],
                read_version=len(cell["versions"]) - 1,
                read_version_writer=ver.get("writer_actor"))
        elif op == "move":
            parent = find_enclosing_if(plan, node.get("id"))
            taken = True
            cond_value = None
            writer = "scene"
            if parent is not None:
                cond_value = eval_expr(parent["condition"], run.get("inputs") or {})
                taken = bool(cond_value)
                cref = parent["condition"].get("ref") if parent.get("condition") else None
                if cref and "." in cref:
                    writer = cref.split(".", 1)[0]
                add("condition_eval", parent.get("condition"), value=cond_value, taken=taken)
                add("branch", parent, taken=taken, at_time=ev["t"])
                if not taken:
                    add("branch_skipped", node, at_time=ev["t"])
                    continue
            cell = tokens.get(node["token"]) or {"current": None, "versions": []}
            tokens[node["token"]] = cell
            before = cell["current"]
            version_no = len(cell["versions"])
            cell["versions"].append({"version": version_no, "value": node.get("value"),
                                     "writer_actor": writer, "node_id": node.get("id"),
                                     "at_time": ev["t"]})
            cell["current"] = node.get("value")
            add("action_move", node, token=node["token"], actor=writer, at_time=ev["t"],
                before=before, after=node.get("value"), version=version_no)
        else:
            add("device_action", node, object=node.get("object"), value=node.get("value"), at_time=ev["t"])

    timeline = timeline_events(run)
    probe_values = {}
    wait_ts = [e["t"] for e in timeline if e["op"] == "wait"]
    action_ts = [e["t"] for e in timeline if e["op"] in ("move", "wait", "switch", "play")]
    if "wait_time" in plan.get("probes", []):
        probe_values["wait_time"] = wait_ts[-1] if wait_ts else None
    if "transfer" in plan.get("probes", []):
        probe_values["transfer"] = max(action_ts) if action_ts else None

    checks = []
    for s in plan.get("statements", []):
        if s.get("kind") == "check":
            value = probe_values.get(s["metric"])
            bound = s.get("bound")
            passed = value is not None and value <= bound
            checks.append({"node_id": s.get("id"), "metric": s["metric"], "value": value,
                           "bound": bound, "passed": passed})
            add("check", s, metric=s["metric"], value=value, bound=bound, passed=passed)

    return {"world_id": world["world_id"], "events": events, "tokens": tokens,
            "probes": probe_values, "checks": checks,
            "preconditions": world.get("preconditions", [])}


# ---------------- 结论判定（与 conclusions.py 同口径） ----------------

def rendezvous(trace, run):
    waits = [e for e in trace["events"] if e["kind"] == "wait_bind"]
    if not waits:
        return {"status": "indeterminate", "value": None, "summary": "无 wait_bind"}
    w = waits[0]
    d = w["detail"]
    token = d["token"]
    bound = d["bound_place"]
    cell = trace["tokens"].get(token, {})
    versions = cell.get("versions", [])
    agreed = versions[0]["value"] if versions else None
    prior = [e for e in trace["events"] if e["kind"] == "action_move"
             and e["detail"].get("token") == token and e["seq"] < w["seq"]]
    rewrite = prior[-1] if prior else None
    causal = bound != agreed and rewrite is not None and rewrite["detail"].get("after") == bound
    receipt = run.get(token)
    receipt_match = (receipt == bound) if receipt is not None else None
    if causal:
        return {"status": "confirmed", "value": True,
                "summary": "wait 绑定 %r 不同于约定 %r，且由前置跨演员改写造成" % (bound, agreed),
                "agreed": agreed, "waited": bound, "rewrite_before_wait": True,
                "receipt_match": receipt_match, "world_id": trace["world_id"],
                "order_preconditions": trace.get("preconditions", [])}
    return {"status": "refuted", "value": False,
            "summary": "wait 绑定时共享对象仍为约定地点 %r（或改写在其后）" % agreed,
            "agreed": agreed, "waited": bound,
            "rewrite_before_wait": bool(rewrite), "receipt_match": receipt_match,
            "world_id": trace["world_id"],
            "order_preconditions": trace.get("preconditions", [])}


def replay_all():
    plan = EVIDENCE["plan"]
    model = EVIDENCE.get("model")
    plan_ops = set(index_actions(plan).keys())
    runs_out = {}
    for run in EVIDENCE["runs"]:
        constraints = check_constraints(model, run)
        status, worlds = resolve_order(run, plan_ops)
        traces = [replay_world(plan, run, w) for w in worlds]
        world_verdicts = [rendezvous(t, run) for t in traces]
        if status == "unknown" or len(traces) > 1:
            vals = {v["value"] for v in world_verdicts}
            agg = {"status": "indeterminate", "value": None} if len(vals) > 1 else (
                {"status": "confirmed", "value": True} if vals == {True}
                else {"status": "refuted", "value": False})
        else:
            v = world_verdicts[0]
            agg = {"status": v["status"], "value": v["value"]}
        runs_out[run["id"]] = {"ordering_status": status, "constraints": constraints,
                               "worlds": world_verdicts, "aggregate": agg,
                               "probes": traces[0]["probes"], "checks": traces[0]["checks"]}
    return runs_out


def build_summary(runs_out):
    comp = EVIDENCE.get("comparison") or {}
    old_id, cand_id = comp.get("old"), comp.get("candidate")
    assessments = []
    blocking_items = []
    separate = []
    decision = "old_counterexample_cannot_block_with_boundary"

    if old_id in runs_out and cand_id in runs_out:
        old_m = runs_out[old_id]["aggregate"]
        cand_m = runs_out[cand_id]["aggregate"]
        old_w = runs_out[old_id]["worlds"][0]
        cand_w = runs_out[cand_id]["worlds"][0]
        # missed_meetup 分类
        changes = []
        if cand_m["status"] == "indeterminate":
            miss_cls = "indeterminate_order"
        elif old_w.get("rewrite_before_wait") is not cand_w.get("rewrite_before_wait"):
            miss_cls = "premise_changed"
            changes.append({"premise": "shared_rewrite_order",
                            "old_rewrite_before_wait": old_w.get("rewrite_before_wait"),
                            "candidate_rewrite_before_wait": cand_w.get("rewrite_before_wait"),
                            "old_waited": old_w.get("waited"),
                            "candidate_waited": cand_w.get("waited")})
            if old_w.get("waited") != cand_w.get("waited"):
                changes.append({"premise": "wait_bound_place",
                               "old": old_w.get("waited"),
                               "candidate": cand_w.get("waited")})
        elif old_m["value"] is True and cand_m["value"] is True:
            miss_cls = "reproduced"
        else:
            miss_cls = "mixed"
        assessments.append({"question": "missed_meetup", "classification": miss_cls,
                           "old": {"status": old_m["status"], "value": old_m["value"]},
                           "candidate": {"status": cand_m["status"], "value": cand_m["value"]},
                           "premise_changes": changes})
        if miss_cls == "reproduced" and cand_m["value"] is True:
            separate.append({"target": "missed_meetup", "decision": "do_not_approve"})
        # shorter_wait 实际差异
        ot = runs_out[old_id]["probes"].get("transfer")
        nt = runs_out[cand_id]["probes"].get("transfer")
        delta = (ot - nt) if isinstance(ot, (int, float)) and isinstance(nt, (int, float)) else None
        shorter_ok = bool(delta is not None and delta > 0)
        assessments.append({"question": "shorter_wait",
                            "classification": "reproduced" if shorter_ok else "not_reproduced",
                            "delta_minutes": delta,
                            "transfer_old": ot, "transfer_candidate": nt})
        if shorter_ok:
            separate.append({"target": "shorter_wait", "decision": "approve_separately",
                             "delta_minutes": delta})
        # prior 与阻断核定
        can_block = False
        uncertain = False
        for prior in EVIDENCE.get("prior", []):
            for q in prior.get("scope", []):
                if q != "missed_meetup":
                    continue
                on_cand = runs_out[cand_id]["aggregate"]
                if on_cand["status"] == "confirmed" and on_cand["value"] is True:
                    replayable = True
                    can_block = True
                elif on_cand["status"] == "indeterminate":
                    replayable = "uncertain"
                    uncertain = True
                else:
                    replayable = False
                blocking_items.append({"prior_ref": prior.get("ref"), "target": q,
                                       "chain_on_candidate": replayable})
        if can_block:
            decision = "block_formal_trial"
        elif uncertain:
            decision = "indeterminate_needs_ordering_evidence"
        else:
            decision = "old_counterexample_cannot_block_with_boundary"

    return {"runs": runs_out, "assessments": assessments,
            "blocking_decision": decision, "blocking_items": blocking_items,
            "separate_approvals": separate,
            "boundary": EVIDENCE.get("boundary", {})}


def check_against_expected(summary):
    expected = EVIDENCE.get("expected") or {}
    problems = []

    def walk(actual, exp, path=""):
        if isinstance(exp, dict):
            for k, v in exp.items():
                if k not in actual:
                    problems.append("缺少字段 %s" % (path + "/" + k))
                else:
                    walk(actual[k], v, path + "/" + k)
        elif isinstance(exp, list):
            if not isinstance(actual, list) or len(actual) != len(exp):
                problems.append("列表长度不符 %s: 期望 %r 实际 %r" % (path, exp, actual))
            else:
                for i, (a, e) in enumerate(zip(actual, exp)):
                    walk(a, e, "%s[%d]" % (path, i))
        else:
            if actual != exp:
                problems.append("值不符 %s: 期望 %r 实际 %r" % (path, exp, actual))

    walk(summary, expected)
    return problems


def render_human(summary):
    out = []
    out.append("缩减场景重放结果（自包含程序，重放边界：%s）"
               % EVIDENCE.get("boundary", {}).get("source_sha256", "")[:12])
    for rid, r in summary["runs"].items():
        out.append("")
        out.append("● 运行 %s（顺序：%s，约束问题 %d 项）"
                    % (rid, r["ordering_status"], len(r["constraints"])))
        for w in r["worlds"]:
            tag = w.get("world_id") or "confirmed"
            out.append("  - 世界 %s：missed_meetup=%s (%s)"
                       % (tag, w["value"], w["status"]))
            out.append("    %s" % w["summary"])
            if w.get("receipt_match") is not None:
                out.append("    设备回执交叉核对：%s" % ("一致" if w["receipt_match"] else "不一致"))
        out.append("  探针: %s；约束检查: %s"
                   % (json.dumps(r["probes"], ensure_ascii=False),
                      ", ".join("%s=%s/%s %s" % (c["metric"], c["value"], c["bound"],
                                                "PASS" if c["passed"] else "FAIL")
                                for c in r["checks"])))
    out.append("")
    out.append("修订对照分类：")
    for a in summary["assessments"]:
        out.append("  - %s: %s" % (a["question"], a["classification"]))
        if "delta_minutes" in a and a["delta_minutes"] is not None:
            out.append("    transfer %s → %s，差异 %s 分钟"
                       % (a["transfer_old"], a["transfer_candidate"], a["delta_minutes"]))
        for ch in a.get("premise_changes", []):
            if ch.get("premise") == "shared_rewrite_order":
                out.append("    前提变化 shared_rewrite_order：旧 rewrite_before_wait=%s（等待绑定 %r）"
                           " → 候选 %s（等待绑定 %r）"
                           % (ch.get("old_rewrite_before_wait"), ch.get("old_waited"),
                              ch.get("candidate_rewrite_before_wait"), ch.get("candidate_waited")))
            else:
                out.append("    前提变化 %s：%r → %r"
                           % (ch.get("premise"), ch.get("old"), ch.get("candidate")))
    out.append("")
    out.append("阻断核定：%s" % summary["blocking_decision"])
    for it in summary["blocking_items"]:
        out.append("  - 旧反例 %s / %s 在候选运行上的因果链：%s"
                   % (it["prior_ref"], it["target"], it["chain_on_candidate"]))
    for s in summary["separate_approvals"]:
        out.append("  - 单独核准：%s → %s (%s)" % (s["target"], s["decision"],
                                                    s.get("delta_minutes", "")))
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description="scenelang 生成的缩减场景重放程序")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    parser.add_argument("--check", action="store_true", help="与编译时期望结论比对")
    args = parser.parse_args(argv)
    summary = build_summary(replay_all())
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=False))
    else:
        print(render_human(summary))
    if args.check:
        problems = check_against_expected(summary)
        if problems:
            print("\n[CHECK] 与编译时期望不一致：", file=sys.stderr)
            for p in problems:
                print("  - " + p, file=sys.stderr)
            return 1
        print("\n[CHECK] 缩减程序重放结论与编译核定一致。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
