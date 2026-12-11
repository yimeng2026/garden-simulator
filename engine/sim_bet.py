# -*- coding: utf-8 -*-
"""预算=2 下注问题：穷举所有仓对，算两个目标各自的最优。
目标A：点亮项目数最多。 目标B：离收益节点 H2/H10 的结构距离最近。"""
import copy
import json
import os

import sim_engine as E

OUT = r"D:\Synthesis\garden_data"
nodes, _ = E.load(os.path.join(OUT, "sim", "graph.json"))
g = json.load(open(os.path.join(OUT, "sim", "graph.json"), encoding="utf-8"))
edges = E._expand(nodes, g["edges"])
eff0 = E.effectively_blocked(nodes, edges)
total = len(nodes)
rrev = E._rev(edges, E.REQUIRED)
fwd = E._adj(edges, E.REQUIRED)

PAY = {"H2", "H10"}          # 高价值收益节点
H2_UPS = rrev.get("H2", set())   # H2 的必需上游（5 数据线 + 基础设施）


def lit_count(sim):
    return total - len(E.effectively_blocked(sim, edges))


def dist_to_pay(sim):
    """到 H2/H10 的「还差几个必需上游没亮」的最小值；越小越近。全亮=0。"""
    best = 99
    eff = E.effectively_blocked(sim, edges)
    for p in PAY:
        # 该收益节点自身要变 ready，需其全部必需上游 ready
        ups = rrev.get(p, set())
        need = sum(1 for u in ups if u in eff)   # 仍被阻塞的上游数
        # 且它自身若 waiting 也要 1（这里 H2/H10 是 open，不计）
        best = min(best, need + (1 if p in eff else 0))
    return best


def unblocks_others(sim, a, b):
    """投 a,b 后，除 a,b 外还有多少节点由阻塞转可点亮。"""
    sim2 = copy.deepcopy(nodes)
    for x in (a, b):
        sim2[x]["state"] = "complete"
    after = E.effectively_blocked(sim2, edges)
    return sorted((eff0 - after) - {a, b})


# 下注候选：可注入的阻塞源（等待数据/外部）
SOURCES = sorted(E.blocked_nodes(nodes))
print("可下注的阻塞源:", SOURCES)

from itertools import combinations
results = []
for a, b in combinations(SOURCES, 2):
    sim = copy.deepcopy(nodes)
    sim[a]["state"] = "complete"
    sim[b]["state"] = "complete"
    results.append({
        "pair": (a, b),
        "lit": lit_count(sim),
        "new_lit_others": unblocks_others(sim, a, b),
        "h2_ups_done": sorted(set([a, b] + unblocks_others(sim, a, b)) & H2_UPS),
        "dist_pay": dist_to_pay(sim),
        "reaches_payoff": dist_to_pay(sim) == 0,
    })

base_lit = total - len(eff0)
results.sort(key=lambda r: (-r["lit"], r["dist_pay"]))

# 补算：要点亮收益节点 H2，至少需要投几个数据线？（贪心/穷举最小集合）
def min_slots_for(target):
    ups = [u for u in rrev.get(target, set()) if nodes[u]["state"] in ("waiting_data", "waiting_external")]
    # H2 的全部数据线上游都需点亮；且它们的前置(如 G3/G4→G1)也需满足
    need = set(ups)
    extra = set()
    for u in ups:
        for p in rrev.get(u, set()):
            if nodes[p]["state"] in ("waiting_data", "waiting_external"):
                extra.add(p)
    return sorted(need | extra)


need_H2 = min_slots_for("H2")

L = ["# 预算=2 下注优化（模拟器穷举）", ""]
L.append("可下注的阻塞源：%s（共 %d，其余节点已在运转）" % (", ".join(SOURCES), len(SOURCES)))
L.append("当前已点亮 %d 仓；H2 的必需上游 = %s。" % (base_lit, ", ".join(sorted(H2_UPS))))
L.append("")
L.append("| 下注对 | 净点亮 | 点亮后总数 | 补齐H2上游 | 到达H2/H10? | 备注 |")
L.append("|---|---|---|---|---|---|")
for r in results:
    a, b = r["pair"]
    net = r["lit"] - base_lit
    note = ""
    if net < 2:
        wasted = [x for x in (a, b) if x in ("G3", "G4") and "G1" not in (a, b)]
        note = "⚠ 浪费名额：%s 需前置 G1" % ",".join(wasted) if wasted else "⚠ 未达满点亮"
    L.append("| %s+%s | **+%d** | %d | %d/5 | %s | %s |" % (
        a, b, net, r["lit"], len(r["h2_ups_done"]),
        "是" if r["reaches_payoff"] else "否", note))
L.append("")
maxlit = max(r["lit"] for r in results)
bestA = [r["pair"] for r in results if r["lit"] == maxlit]
L.append("## 结论A：点亮项目数最多 = 净+%d，但需避坑" % (maxlit - base_lit))
L.append("- 满点亮（净+2）的组合：**%s**" % "; ".join("%s+%s" % p for p in bestA))
L.append("- **陷阱**：含 G3/G4 却不带 G1 的对 → 只净+1；`G3+G4`（都不带 G1）→ **净+0，两个名额全废**。")
L.append("")
L.append("## 结论B：2 名额够不到收益节点")
L.append("- 点亮 `H2` 需先满足数据线上游 %s → **最少 %d 个名额**（且 G3/G4 还各需前置 G1）。" % (
    ", ".join(x for x in need_H2 if x in SOURCES), len(need_H2)))
L.append("- 所以预算=2 时，任何组合到 H2 的结构距离都 >0 → **拿不到 H2→H10 的高价值级联**。")
L.append("")
report = "\n".join(L) + "\n"
open(os.path.join(OUT, "sim", "bet2.md"), "w", encoding="utf-8", newline="\n").write(report)
print("\n" + report)
print("目标A最大点亮:", maxlit, "need_H2:", need_H2, "len:", len(need_H2))
