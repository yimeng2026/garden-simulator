# -*- coding: utf-8 -*-
"""从真实收割数据 + 已推送的 C1-C5 契约/依赖图，构建 graph.json。"""
import json
import os

OUT = r"D:\Synthesis\garden_data"
data = json.load(open(os.path.join(OUT, "repos.json"), encoding="utf-8"))

# 状态：直接取真实分析（complete/open/waiting_data/waiting_external），
# 与 registry 一致；缺仓按 open。
STATE = {
    "G0": "complete", "G1": "waiting_external", "G2": "waiting_data", "G3": "waiting_data",
    "G4": "waiting_data", "H1": "complete", "H2": "open", "H9": "open", "H10": "open",
    "H11": "complete", "I1": "open", "I2": "open", "I3": "complete", "I6": "open",
    "J1": "open", "J2": "open", "J3": "open", "J4": "open", "J5": "complete",
    "K1": "open", "K2": "open", "K3": "open", "K4": "open", "M1": "complete",
    "M2": "open", "M3": "open", "N1": "complete", "N2": "waiting_data", "N3": "open",
    "P1": "complete", "P2": "open", "P3": "complete", "OPS": "complete",
    # 外部审计目标（供失效传播分析，external 不阻塞下游）
    "EXT-SYLVA": "external", "EXT-SW": "external",
}
NAME = {
    "G0": "stage-gate", "G1": "enclosure", "G2": "vo2", "G3": "memristor", "G4": "nv-char",
    "H1": "entropy-protocol", "H2": "benchmark", "H9": "null-registry", "H10": "gatekeeper",
    "H11": "archive-decision", "I1": "matfalsify", "I2": "claimcheck", "I3": "qsafe-edge",
    "I6": "sindy-null", "J1": "medfalsify", "J2": "forecast-null", "J3": "leakcheck",
    "J4": "baserate", "J5": "fcf", "K1": "opt-baseline", "K2": "contamination",
    "K3": "sim2real", "K4": "meta-audit", "M1": "pipeline", "M2": "cases", "M3": "xai-falsify",
    "N1": "feasibility", "N2": "opendata-test", "N3": "audit-live", "P1": "crosswalk",
    "P2": "templates", "P3": "demo", "OPS": "registry",
    "EXT-SYLVA": "TOE-SYLVA(外部)", "EXT-SW": "seiberg-witten(外部)",
}
# 未修复失效模式（open_vuln）——仅标真实仍未闭环的
OPEN_VULN = {
    "N1": "SID-F8",          # 自评偏差，外部评审未发生（issue #1 open）
    "EXT-SYLVA": "SID-F6",   # 260 无归属公理（未证前持续有效）
    "EXT-SW": "SID-F2",      # 8 公理 + 未进 CI 构建（绿灯缺失）
    "P1": None,              # A8 已关闭 → 无 open vuln
}

nodes = {}
for code, st in STATE.items():
    nodes[code] = {
        "name": NAME[code], "state": st, "open_vuln": OPEN_VULN.get(code),
    }

# 边：type in {prereq, data, acceptance, sink, schema, audit, external}
edges = [
    # C1 预注册：G0 是全部研究线前置
    {"from": "G0", "to": "ALL", "type": "prereq"},
    # 硬件数据流
    {"from": "G1", "to": "G3", "type": "prereq"},     # 封装 → 忆阻器封装态
    {"from": "G1", "to": "G4", "type": "prereq"},     # 封装 → NV 表征
    {"from": "G2", "to": "H2", "type": "data"},       # VO2 数据 → 基准集
    {"from": "G3", "to": "H2", "type": "data"},       # 忆阻器数据 → 基准集
    {"from": "G4", "to": "H2", "type": "data"},       # NV 数据 → 基准集
    {"from": "G1", "to": "H2", "type": "data"},
    {"from": "N2", "to": "H2", "type": "data"},       # 公开数据实测 → 基准
    {"from": "H2", "to": "H10", "type": "acceptance"},   # C3：基准喂门禁
    {"from": "K3", "to": "H10", "type": "acceptance"},   # sim2real 喂门禁
    # 熵源链
    {"from": "H1", "to": "I3", "type": "data"},
    # 基率/泄露链
    {"from": "J4", "to": "J1", "type": "data"},
    {"from": "J4", "to": "J2", "type": "data"},
    {"from": "J3", "to": "J2", "type": "data"},
    {"from": "J3", "to": "K2", "type": "data"},
    {"from": "I2", "to": "N3", "type": "data"},       # C4：引文核对喂文献审计
    {"from": "J1", "to": "N3", "type": "data"},
    # sink / schema / audit 横向
    {"from": "ALL", "to": "H9", "type": "sink"},      # C2：null 入库
    {"from": "ALL", "to": "J5", "type": "schema"},    # FCF 底座
    {"from": "K4", "to": "ALL", "type": "audit"},     # 元审计全覆盖
    {"from": "M1", "to": "ALL", "type": "prereq"},    # 流水线编排（工具级，external 视为非必需）
    # 外部目标供给：compile-baseline 审计对象
    {"from": "EXT-SYLVA", "to": "EXT-SW", "type": "external"},  # 不传导（type 不在传播集）
]
# 说明：M1 pipeline 的 prereq 若标为 REQUIRED 会全局阻塞——但 pipeline=complete，
# 不引入阻塞；仅为编排关系。audit/schema/sink 不进 REQUIRED，避免误判全盘阻塞。

graph = {"nodes": nodes, "edges": edges}
os.makedirs(os.path.join(OUT, "sim"), exist_ok=True)
with open(os.path.join(OUT, "sim", "graph.json"), "w", encoding="utf-8") as f:
    json.dump(graph, f, ensure_ascii=False, indent=1)
print("nodes:", len(nodes), "edges(raw):", len(edges), "waiting:", len(E_wait := [k for k, v in nodes.items() if v["state"] in ("waiting_data", "waiting_external")]))
print("blocked:", sorted(E_wait))
# 附带真实结构同构（从 summary.json）供 merge_clusters
summ = json.load(open(os.path.join(OUT, "summary.json"), encoding="utf-8"))
pairs = summ["redundant_pairs"]
# 把 code 名字映射回：summary 用仓全名，这里用 code。建 name->code
n2c = {NAME[c]: c for c in NAME}
repo2code = {"garden-" + NAME[c]: c for c in NAME if c not in ("EXT-SYLVA", "EXT-SW")}
for c, st in STATE.items():
    if c.startswith("EXT"):
        continue
    repo2code["garden-" + NAME[c]] = c
sp = []
for s, a, b in pairs:
    ca, cb = repo2code.get(a), repo2code.get(b)
    if ca and cb and ca != cb:
        sp.append([s, ca, cb])
with open(os.path.join(OUT, "sim", "struct_pairs.json"), "w", encoding="utf-8") as f:
    json.dump(sp, f, ensure_ascii=False)
print("struct pairs (code-mapped):", len(sp))
