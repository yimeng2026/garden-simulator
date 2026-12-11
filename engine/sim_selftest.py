# -*- coding: utf-8 -*-
"""自检：小图上断言已知推导结果。体系对自己也生效——先证明引擎正确，再喂真实数据。"""
import sim_engine as E

# 合成图：A(waiting_data) --data--> B(open) --acceptance--> C(open)
nodes = {
    "A": {"state": "waiting_data", "open_vuln": None},
    "B": {"state": "open", "open_vuln": None},
    "C": {"state": "open", "open_vuln": None},
    "D": {"state": "complete", "open_vuln": "SID-F8"},
    "E": {"state": "open", "open_vuln": None},
}
edges = [
    {"from": "A", "to": "B", "type": "data"},
    {"from": "B", "to": "C", "type": "acceptance"},
    {"from": "D", "to": "E", "type": "data"},
]

fail = 0


def chk(name, got, exp):
    global fail
    ok = got == exp
    if not ok:
        fail += 1
    print("  [%s] %-28s got=%s exp=%s" % ("OK" if ok else "XX", name, got, exp))


# 1. 直接阻塞
chk("blocked_nodes", E.blocked_nodes(nodes), {"A"})

# 2. 有效阻塞：A 阻塞 → 经 data 传导给 B → 经 acceptance 传导给 C
eff = E.effectively_blocked(nodes, edges)
chk("effectively_blocked(transitive)", eff, {"A", "B", "C"})

# 3. 失效传播：D 有 open_vuln → 传给 E；但不传给 A/B/C（无路径）
uns = E.unsound_nodes(nodes, edges)
chk("unsound(vuln-propagation)", uns, {"D", "E"})

# 4. 杠杆：解除 A 一次解锁 {A,B,C}=3
lev = E.leverage(nodes, edges)
chk("leverage_top", lev[0], (3, "A"))

# 5. 预算协同：B=1 投 A → eff 从 3 降到 0（A 是唯一源头）
curve = E.simulate_budget(nodes, edges, max_b=2)
chk("budget0_eff", curve[0][1], 3)
chk("budget1_target", curve[1][2], "A")
chk("budget1_eff", curve[1][1], 0)

# 6. 合并判据：同因被卡算，结构相似但枢纽端不算
nodes2 = {
    "HUB": {"state": "complete", "open_vuln": None},
    "A": {"state": "waiting_data", "open_vuln": None},
    "B": {"state": "waiting_data", "open_vuln": None},
    "C": {"state": "open", "open_vuln": None},
}
edges2 = [
    {"from": "HUB", "to": "ALL", "type": "prereq"},  # HUB 喂全部 → 枢纽
    {"from": "A", "to": "C", "type": "data"},
    {"from": "B", "to": "C", "type": "data"},
]
ex2 = E._expand(nodes2, edges2)
# 结构相似对：A~B（同因）、A~HUB、B~HUB（枢纽端应否决）
sims2 = [(0.9, "A", "B"), (0.9, "A", "HUB"), (0.9, "B", "HUB")]
cl2 = E.merge_clusters(nodes2, sims2, ex2)
worthy2 = sorted(tuple(sorted(c["pair"])) for c in cl2 if c["merge_worthy"])
chk("merge_same_cause_only", worthy2, [("A", "B")])
chk("hub_excluded", all("HUB" not in w for w in worthy2), True)

# 7. 策略反事实：杠杆优先的累计阻塞残量 应 ≤ 反杠杆
nodes3 = {
    "S1": {"state": "waiting_data", "open_vuln": None},   # 解锁它恢复一大片
    "S2": {"state": "waiting_data", "open_vuln": None},
    "L1": {"state": "open", "open_vuln": None},
    "L2": {"state": "open", "open_vuln": None},
    "D1": {"state": "open", "open_vuln": None},
}
edges3 = [
    {"from": "S1", "to": "L1", "type": "data"},
    {"from": "S1", "to": "L2", "type": "data"},
    {"from": "S1", "to": "D1", "type": "data"},
    {"from": "S2", "to": "L1", "type": "data"},
]
ex3 = E._expand(nodes3, edges3)
cmp3 = E.compare_strategies(nodes3, ex3)
chk("greedy_area_le_worst", cmp3["greedy"]["area"] <= cmp3["worst"]["area"], True)
chk("greedy_clears_first_S1", cmp3["greedy"]["order"][0], "S1")

print("\nselftest:", "PASS" if fail == 0 else "FAIL=%d" % fail)
raise SystemExit(0 if fail == 0 else 1)
