#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
stats_check.py — 课题常见统计的最小校验（纯标准库，离线可跑）

用法：
  python3 stats_check.py --file data.csv --mode describe
  python3 stats_check.py --file data.csv --mode reliability --items q1,q2,q3,q4,q5
  python3 stats_check.py --file data.csv --mode ttest --group group --value score
  python3 stats_check.py --file data.csv --mode all --items q1,q2,q3,q4,q5 --group group --value score

输出：Cronbach α / CITC / 两组 t 检验（Welch）/ Cohen's d / 描述统计 / 缺失率
判定阈值来自 ../references/shared/thresholds.json
"""
import argparse, csv, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TH_PATH = os.path.join(HERE, "..", "references", "shared", "thresholds.json")


def load_thresholds():
    with open(TH_PATH, encoding="utf-8") as f:
        return json.load(f)


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def to_num(x):
    try:
        if x is None:
            return None
        x = str(x).strip()
        if x == "" or x.lower() in ("na", "nan", "null"):
            return None
        return float(x)
    except ValueError:
        return None


def mean(xs):
    return sum(xs) / len(xs) if xs else float("nan")


def sd(xs):
    if len(xs) < 2:
        return float("nan")
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def pearson(x, y):
    n = len(x)
    if n < 2:
        return float("nan")
    mx, my = mean(x), mean(y)
    num = sum((a - mx) * (b - my) for a, b in zip(x, y))
    den = math.sqrt(sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y))
    return num / den if den else float("nan")


def betacf(a, b, x):
    MAXIT, EPS, FPMIN = 200, 3e-14, 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    if abs(d) < FPMIN:
        d = FPMIN
    d = 1.0 / d
    h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = FPMIN if abs(d) < FPMIN else d
        c = 1.0 + aa / c
        c = FPMIN if abs(c) < FPMIN else c
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = FPMIN if abs(d) < FPMIN else d
        c = 1.0 + aa / c
        c = FPMIN if abs(c) < FPMIN else c
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < EPS:
            break
    return h


def betai(a, b, x):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return bt * betacf(a, b, x) / a
    return 1 - bt * betacf(b, a, 1 - x) / b


def t_p_two_tailed(t, df):
    x = df / (df + t * t)
    return betai(df / 2.0, 0.5, x)


def cronbach_alpha(matrix):
    """matrix: list of rows (each a list of item scores, complete cases)."""
    k = len(matrix[0])
    item_vars = []
    for j in range(k):
        col = [r[j] for r in matrix]
        item_vars.append(sd(col) ** 2)
    totals = [sum(r) for r in matrix]
    var_total = sd(totals) ** 2
    if var_total == 0:
        return float("nan")
    return k / (k - 1) * (1 - sum(item_vars) / var_total)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default=None)
    ap.add_argument("--mode", choices=["describe", "reliability", "ttest", "all"], default="describe")
    ap.add_argument("--items", default=None, help="量表题目列，逗号分隔")
    ap.add_argument("--group", default=None, help="分组列（两组）")
    ap.add_argument("--value", default=None, help="检验变量列")
    ap.add_argument("--list-columns", action="store_true")
    a = ap.parse_args()

    if not a.file:
        ap.print_help(); return 2
    rows = read_csv(a.file)
    cols = list(rows[0].keys()) if rows else []
    if a.list_columns:
        print("columns:", ", ".join(cols)); return 0
    T = load_thresholds()["stats"]
    ok = True

    if a.mode in ("describe", "all"):
        print(f"== 描述统计：N={len(rows)} ==")
        target = [c for c in cols if to_num(rows[0].get(c)) is not None] if not a.items else a.items.split(",")
        for c in target:
            xs = [to_num(r.get(c)) for r in rows]
            missing = sum(1 for v in xs if v is None)
            xs = [v for v in xs if v is not None]
            if xs:
                print(f"  {c}: n={len(xs)} mean={mean(xs):.2f} sd={sd(xs):.2f} 缺失率={missing/len(rows):.1%}")
            if missing / len(rows) > T["missing_rate_max"]:
                print(f"    [WARN] 缺失率 > {T['missing_rate_max']:.0%}，该列建议剔除或补采")
                ok = False

    if a.mode in ("reliability", "all"):
        if not a.items:
            print("[WARN] reliability 需要 --items"); return 1
        items = a.items.split(",")
        mat = []
        for r in rows:
            vals = [to_num(r.get(i)) for i in items]
            if all(v is not None for v in vals):
                mat.append(vals)
        if len(mat) < 5:
            print(f"[WARN] 完整样本过少（{len(mat)}），α 仅供参考")
        alpha = cronbach_alpha(mat)
        print(f"== 信度（Cronbach α）：N={len(mat)} k={len(items)} ==")
        print(f"  α = {alpha:.3f}", end="  ")
        if alpha >= T["cronbach_alpha"]["excellent"]:
            print("（优秀）")
        elif alpha >= T["cronbach_alpha"]["good"]:
            print("（良好）")
        elif alpha >= T["cronbach_alpha"]["pass"]:
            print("（合格）")
        else:
            print(f"（<{T['cronbach_alpha']['pass']} 不合格，考虑修题/删题）")
            ok = False
        print("  CITC（题总相关，<0.3 建议删题）：")
        for j, it in enumerate(items):
            rest = [sum(r[i] for i in range(len(items)) if i != j) for r in mat]
            citc = pearson([r[j] for r in mat], rest)
            flag = "  ← 建议删" if citc < T["citc_min"] else ""
            print(f"    {it}: {citc:.3f}{flag}")
            if citc < T["citc_min"]:
                ok = False

    if a.mode in ("ttest", "all"):
        if not (a.group and a.value):
            print("[WARN] ttest 需要 --group 与 --value"); return 1
        groups = {}
        for r in rows:
            g = (r.get(a.group) or "").strip()
            v = to_num(r.get(a.value))
            if g and v is not None:
                groups.setdefault(g, []).append(v)
        if len(groups) != 2:
            print(f"[WARN] 需要恰好两组，当前 {len(groups)} 组: {list(groups)}"); return 1
        (g1, x1), (g2, x2) = list(groups.items())
        n1, n2 = len(x1), len(x2)
        m1, m2 = mean(x1), mean(x2)
        s1, s2 = sd(x1), sd(x2)
        se = math.sqrt(s1 ** 2 / n1 + s2 ** 2 / n2)
        t = (m1 - m2) / se if se else float("nan")
        df = (s1 ** 2 / n1 + s2 ** 2 / n2) ** 2 / ((s1 ** 2 / n1) ** 2 / (n1 - 1) + (s2 ** 2 / n2) ** 2 / (n2 - 1))
        p = t_p_two_tailed(abs(t), df) if df == df else float("nan")
        sp = math.sqrt(((n1 - 1) * s1 ** 2 + (n2 - 1) * s2 ** 2) / (n1 + n2 - 2))
        d = (m1 - m2) / sp if sp else float("nan")
        print(f"== 独立样本 t 检验（Welch）==")
        print(f"  {g1}: n={n1} mean={m1:.2f} sd={s1:.2f}")
        print(f"  {g2}: n={n2} mean={m2:.2f} sd={s2:.2f}")
        print(f"  t({df:.1f}) = {t:.3f}, p = {p:.4f}")
        if p < T["t_p"]["highly"]:
            print("  → p<0.01 极显著")
        elif p < T["t_p"]["significant"]:
            print("  → p<0.05 显著")
        else:
            print("  → p≥0.05 不显著")
        print(f"  Cohen's d = {d:.2f}", end="  ")
        ad = abs(d)
        if ad >= 0.8:
            print("（大）")
        elif ad >= 0.3:
            print("（中）")
        else:
            print("（小）")
        if n1 < T["sample"]["group_min"] or n2 < T["sample"]["group_min"]:
            print(f"  [WARN] 每组应 ≥{T['sample']['group_min']} 人")
        print("  写法示例：t(%d)=%.3f, p=%.3f" % (round(df), t, p))

    print("结论：", "PASS" if ok else "有 WARN，见上")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
