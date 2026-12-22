# themes#13 — H1 说明性 CSV 与它的判据（illustrative, not scored）

这份目录回应 Nelson 在 [FG-TIDA/themes#13](https://github.com/FG-TIDA/themes/issues/13) 2026-12-21 的请求：
要一份 illustrative CSV，包含 V1 到达而接收方仍读 V0，两个时刻都要，并带 decision reference。

给表的同时给判据，理由很直接：一张表本身不能说明"这张表不能被读成延迟 4 ticks"。
判据 `check_h1_csv.py` 只编码一条规则，其余都是它的推论：

> 只有当两条记录说的是同一个 `(subject, version, decision_ref)` 时，才允许计算偏移。

## 三档判词

| 判词 | 含义 | 退出码 |
|---|---|---|
| `JOINED` | 同 `(subject, version, decision_ref)` 两侧都有记录，给出偏移 | 0 |
| `SPLIT_VERSION` | 决策时读到的版本不是源侧签发过的版本 —— 偏移不存在 | 1 |
| `NOT_EVALUABLE` | 缺列、缺行，或同版本只有一侧 —— 不猜 | 2 |

## 一条偏移数字必须带基线

首次运行这份判据时，本表在负对照下给出的是两个都不算错的数：

- 从**签发**（tick 4）算到决策（tick 8）是 **4**
- 从**到达**（tick 6）算到决策（tick 8）是 **2**

我在 themes#13 的 2026-12-22 评论里写了"offset 4"，指的是签发基线，但**句子里没写基线**。
同一批 tick 能读出两个数，这句就是有歧义的。判据现在把两个基线同时报出，并要求记录自己声明
`baseline`；不声明就标 `baseline_declared: false`，读数保留但不当作主张。

这是这张表存在的第二个理由：它把一句口头上的"偏移 4"变成了一个能指出自己歧义的件。

## 怎么跑

```bash
python check_h1_csv.py            # 本表 → SPLIT_VERSION, rc=1
python check_h1_csv.py --negctl   # 决策行改成 V1 → JOINED, 签发基线 4 / 到达基线 2, rc=0
```

## 这张表不证明什么

- tick 是说明性的，不来自任何部署或实跑；四个 H1 case 仍未评分。
- 判据只检查记录内部是否自洽，不检查记录是否真实发生过。
- 这里没有第三方复跑；它是本人的自跑，不构成对任何一方实现的见证。
