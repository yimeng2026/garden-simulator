# 单点突破带动效应

初始有效阻塞 = 7：G1(enclosure), G2(vo2), G3(memristor), G4(nv-char), H10(gatekeeper), H2(benchmark), N2(opendata-test)

| 若它成功 | 解除阻塞数 | 被解阻塞的仓 | 其中「真正可产出」(无其它卡点) |
|---|---|---|---|
| G1(enclosure) | 1 | G1 | — |
| G2(vo2) | 1 | G2 | — |
| N2(opendata-test) | 1 | N2 | — |
| G3(memristor) | 0 | — | — |
| G4(nv-char) | 0 | — | — |
| H10(gatekeeper) | 0 | — | — |
| H2(benchmark) | 0 | — | — |

## AND 门诊断

- `H2` 的必需上游 = G0(stage-gate), G1(enclosure), G2(vo2), G3(memristor), G4(nv-char), M1(pipeline), N2(opendata-test)（**全部**供数才点亮）→ 单个硬件线成功 **无法**解锁 H2。
- `H10` 必需上游含 H2、K3 → 需 H2 先通。
- `G3/G4` 前置 G1 → G1 成功**只解除**G3/G4 的封装前置，但它们**各自仍需自己的数据**才算突破。

## 关键扣

- 带动最多的单点 = G1(enclosure)，解除 1 个下游阻塞。
- 但其中「真正可产出」= 0（全部仍需自身数据） → 多数只是**可以开工**，不是**已有成果**。
