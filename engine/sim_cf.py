# -*- coding: utf-8 -*-
"""反事实实验：三种排期策略对比，验证「资源成簇投」是否真的更快清空阻塞。"""
import json
import os

import sim_engine as E

OUT = r"D:\Synthesis\garden_data"
nodes, _ = E.load(os.path.join(OUT, "sim", "graph.json"))
g = json.load(open(os.path.join(OUT, "sim", "graph.json"), encoding="utf-8"))
edges = E._expand(nodes, g["edges"])

res = E.compare_strategies(nodes, edges)
base = res["greedy"]
N = base["curve"][0]  # 初始有效阻塞
total = len(base["order"])


def lbl(n):
    return "%s(%s)" % (n, nodes[n]["name"])


L = ["# 反事实实验：排期敏感性", ""]
L.append("> 命题（结论3）：外部协作者边际 +1+1+1+1+**3**，数据线须成簇投。")
L.append("> 检验：用三种排期策略逐个注入协作者，比较「累计阻塞·步残量」(area，越低越好) 与「清空步数」。")
L.append("")
L.append("初始有效阻塞 = %d。全部阻塞源解锁最多需 %d 步。" % (N, total))
L.append("")
L.append("| 策略 | 投放顺序 | 每步剩余阻塞 | 累计残量 area | 清空步数 |")
L.append("|---|---|---|---|---|")
for m, zh in [("greedy", "杠杆优先"), ("fixed", "字母序(随手排期)"), ("worst", "反杠杆(最差)")]:
    r = res[m]
    order = "→".join(r["order"])
    L.append("| %s(%s) | %s | %s | **%d** | %s |" % (
        m, zh, order, "-".join(str(x) for x in r["curve"]), r["area"],
        r["steps_to_clear"] if r["steps_to_clear"] is not None else "未清空"))
L.append("")

ga, wa, fa = res["greedy"]["area"], res["worst"]["area"], res["fixed"]["area"]
save_w = (wa - ga) / wa * 100 if wa else 0
save_f = (fa - ga) / fa * 100 if fa else 0
# 关键扣：最优顺序第一个投的节点
linchpin = base["order"][0]


def wasted(curve):
    """开头连续「投放后残量没下降」的步数（浪费的协作者名额）。"""
    w = 0
    for i in range(1, len(curve) - 1):   # 末步是清 0，不算浪费
        if curve[i] >= curve[0]:
            w += 1
        else:
            break
    return w


L.append("## 涌现结论 6：投放顺序敏感，存在「关键扣」")
L.append("")
L.append("- **关键扣 = %s**：它是杠杆优先的第一步，也是延迟它最伤的结构点（G1→G3/G4→H2→H10 的根）。" % lbl(linchpin))
L.append("- 杠杆优先 area=%d；**反杠杆 area=%d（多耗 %.0f%%）**。" % (ga, wa, save_w))
L.append("- 反杠杆排期开头浪费 **%d 个协作者名额**（投放后有效阻塞仍是 %d，纹丝不动），"
         "因为前几步都在投下游、没投上游关键扣。" % (wasted(res["worst"]["curve"]), N))
if save_f == 0:
    L.append("- **重要（诚实）**：本图里字母序恰好与杠杆优先**同序**（G1 字母序也第一），"
             "故「按字母随手排」这次侥幸没被惩罚（area 同为 %d）。这说明——**顺序收益取决于运气还是结构**："
             "结构上只要关键扣不在前面就会被惩罚，本例字母序恰好对齐只是巧合，不可依赖。" % ga)
else:
    L.append("- 随手字母序 area=%d（比杠杆优先多耗 %.0f%%）。" % (fa, save_f))
L.append("")
L.append("**这是对结论3的可证伪验证 + 升级**：不是「投入总量」决定交付快慢，而是**是否先投上游关键扣**。"
         "把协作者花在下游（先 G2/G3/G4/N2）会在前若干步完全无法减少阻塞；先攻 G1 则每步都在推进。"
         "模拟器由此从「描述现状」升级为「给出可执行的排期建议」。")
L.append("")
L.append("## 方法学声明（诚实边界）")
L.append("")
L.append("- 每步成本恒定为 1（简化）；现实中不同数据线成本不同，需加权。")
L.append("- 「解锁」抽象为 state→complete；真实还需数据质量达标（可加 second gate）。")
L.append("- 贪心非最优解（NP 难的全局最优未求）；但它给出的下界已足以说明**顺序敏感**。")
report = "\n".join(L) + "\n"
open(os.path.join(OUT, "sim", "counterfactual.md"), "w", encoding="utf-8", newline="\n").write(report)
json.dump(res, open(os.path.join(OUT, "sim", "counterfactual.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("== 反事实 ==")
for m in ("greedy", "fixed", "worst"):
    r = res[m]
    print("  %-7s order=%s curve=%s area=%d clear=%s" % (
        m, "-".join(r["order"]), r["curve"], r["area"], r["steps_to_clear"]))
print("save_vs_worst=%.0f%% save_vs_fixed=%.0f%%" % (save_w, save_f))
print("report bytes:", len(report.encode()))
