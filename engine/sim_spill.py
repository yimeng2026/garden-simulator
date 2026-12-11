# -*- coding: utf-8 -*-
"""单点突破的带动效应：若某节点真正成功(complete且产出可用)，
下游有多少「解除阻塞」？有多少是「自动突破」vs「只是可以开工」？"""
import copy
import json
import os

import sim_engine as E

OUT = r"D:\Synthesis\garden_data"
nodes, _ = E.load(os.path.join(OUT, "sim", "graph.json"))
g = json.load(open(os.path.join(OUT, "sim", "graph.json"), encoding="utf-8"))
edges = E._expand(nodes, g["edges"])
base_eff = E.effectively_blocked(nodes, edges)


def rev_req():
    return E._rev(edges, E.REQUIRED)


rrev = rev_req()


def label(n):
    return "%s(%s)" % (n, nodes[n]["name"])


rows = []
for src in sorted(nodes):
    sim = copy.deepcopy(nodes)
    sim[src]["state"] = "complete"
    after = E.effectively_blocked(sim, edges)
    unblocked = sorted(base_eff - after)          # 该节点成功后「从阻塞变不阻塞」的仓
    # AND 门判定：某下游 d 是否仍有其它必需上游被卡
    def fully_open(d, simn):
        ups = rrev.get(d, set())
        for u in ups:
            st = simn[u]["state"]
            if st in ("waiting_data", "waiting_external") or u in (E.effectively_blocked(simn, edges)):
                # u 仍需外部/数据，则 d 非完全通
                if u != src and u in after:
                    return False
        return True
    real_break = [d for d in unblocked if d != src and fully_open(d, sim)]
    rows.append((src, len(unblocked), unblocked, real_break))

rows.sort(key=lambda r: -r[1])
L = ["# 单点突破带动效应", ""]
L.append("初始有效阻塞 = %d：%s" % (len(base_eff), ", ".join(label(x) for x in sorted(base_eff))))
L.append("")
L.append("| 若它成功 | 解除阻塞数 | 被解阻塞的仓 | 其中「真正可产出」(无其它卡点) |")
L.append("|---|---|---|---|")
for src, cnt, unb, rb in rows:
    if cnt == 0 and src not in base_eff:
        continue
    L.append("| %s | %d | %s | %s |" % (
        label(src), cnt, ", ".join(unb) or "—", ", ".join(rb) or "—"))
L.append("")
# 关键：H2 是 AND 门
h2_ups = sorted(rrev.get("H2", set()))
L.append("## AND 门诊断")
L.append("")
L.append("- `H2` 的必需上游 = %s（**全部**供数才点亮）→ 单个硬件线成功 **无法**解锁 H2。" % (
    ", ".join(label(x) for x in h2_ups)))
L.append("- `H10` 必需上游含 H2、K3 → 需 H2 先通。")
L.append("- `G3/G4` 前置 G1 → G1 成功**只解除**G3/G4 的封装前置，但它们**各自仍需自己的数据**才算突破。")
L.append("")
L.append("## 关键扣")
L.append("")
top = rows[0]
L.append("- 带动最多的单点 = %s，解除 %d 个下游阻塞。" % (label(top[0]), top[1]))
L.append("- 但其中「真正可产出」= %s → 多数只是**可以开工**，不是**已有成果**。" % (", ".join(top[3]) or "0（全部仍需自身数据）"))
report = "\n".join(L) + "\n"
open(os.path.join(OUT, "sim", "spillover.md"), "w", encoding="utf-8", newline="\n").write(report)
print("\n".join(L))
