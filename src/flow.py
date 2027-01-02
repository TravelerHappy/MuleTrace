from html import escape
from math import atan2, degrees

import networkx as nx

RISK_COLORS = {"high": "#D9604A", "mid": "#E5A545", "low": "#7C52BD", "none": "#A5A1AD"}
GRADIENT = (
    '<linearGradient id="{name}" gradientUnits="userSpaceOnUse" x1="{x1}" x2="{x2}" y1="0" y2="0">'
    '<stop offset="0" stop-color="{start}"/><stop offset="1" stop-color="{end}"/></linearGradient>'
)


def risk_color(score):
    if score is None:
        return RISK_COLORS["none"]
    if score >= 80:
        return RISK_COLORS["high"]
    if score >= 50:
        return RISK_COLORS["mid"]
    return RISK_COLORS["low"]


def partners(tx, side):
    """รวมยอดของแต่ละบัญชีที่โอนถึงกัน แยกตามสกุลเงิน"""
    sums = tx.groupby([side, "currency_paid"])["amount_paid"].agg(["sum", "size"]).reset_index()
    sums["share"] = sums["sum"] / sums.groupby("currency_paid")["sum"].transform("max")
    rows = []
    for name, part in sums.groupby(side):
        part = part.sort_values("share", ascending=False)
        rows.append({
            "account": name,
            "share": part["share"].iloc[0],
            "times": int(part["size"].sum()),
            "money": [(row["sum"], row["currency_paid"]) for _, row in part.iterrows()],
        })
    return sorted(rows, key=lambda row: (row["share"], row["times"]), reverse=True)


def money_text(row, one_currency):
    if len(row["money"]) > 1:
        return f"{len(row['money'])} สกุลเงิน • {row['times']} ครั้ง"
    amount, currency = row["money"][0]
    unit = "" if one_currency else f" {currency}"
    return f"{amount:,.0f}{unit} • {row['times']} ครั้ง"


def draw_flow(money_in, money_out, risk, limit=6):
    """วาดเงินเข้าทางซ้าย บัญชีที่เลือกตรงกลาง เงินออกทางขวา"""
    left, right = partners(money_in, "from_id"), partners(money_out, "to_id")
    currencies = set(money_in["currency_paid"]) | set(money_out["currency_paid"])
    one_currency = len(currencies) == 1
    size = max(min(len(left), limit), min(len(right), limit), 3)
    height = size * 84 + 30
    cx, cy = 425, height / 2
    lines, boxes = [], []

    for rows, is_in in [(left, True), (right, False)]:
        shown = rows[:limit]
        box_x = 4 if is_in else 626
        dot_x = 192 if is_in else 650
        if not shown:
            words, x = ("ไม่มีเงินเข้าจากบัญชีอื่น", 112) if is_in else ("ไม่มีเงินออกไปบัญชีอื่น", 738)
            boxes.append(f'<text x="{x}" y="{cy}" text-anchor="middle" class="money">{words}</text>')
        for number, row in enumerate(shown):
            y = cy + (number - (len(shown) - 1) / 2) * 84
            color = risk_color(risk.get(row["account"]))
            width = 2 + 8 * row["share"] ** 0.5
            x1, x2 = (dot_x + 12, cx - 45) if is_in else (cx + 42, dot_x - 13)
            y1, y2 = (y, cy) if is_in else (cy, y)
            middle = (x1 + x2) / 2
            angle = degrees(atan2(1.5 * (y2 - y1), 0.75 * (x2 - x1)))
            arrow = f'd="M-6 -7L3 0L-6 7" transform="translate({middle} {(y1 + y2) / 2}) rotate({angle:.0f})" fill="none"'
            lines.append(
                f'<path d="M{x1} {y1}C{middle} {y1} {middle} {y2} {x2} {y2}" fill="none" '
                f'stroke="url(#{"flow_in" if is_in else "flow_out"})" stroke-width="{width:.1f}" stroke-linecap="round"/>'
                f'<path {arrow} stroke="#FFFFFF" stroke-width="5"/><path {arrow} stroke="#A8785F" stroke-width="2.2"/>'
            )
            score = risk.get(row["account"])
            detail = "ไม่มีคะแนน" if score is None else f"คะแนน {score:.2f}"
            amounts = "\n".join(f"{amount:,.2f} {currency}" for amount, currency in row["money"])
            text_x, anchor = (172, "end") if is_in else (670, "start")
            boxes.append(
                f'<g><title>{escape(row["account"])}\n{detail}\n{escape(amounts)}</title>'
                f'<rect x="{box_x}" y="{y - 32}" width="220" height="64" rx="12" class="box"/>'
                f'<circle cx="{dot_x}" cy="{y}" r="15" fill="{color}" opacity=".18"/>'
                f'<circle cx="{dot_x}" cy="{y}" r="9" fill="{color}" stroke="#FFFFFF" stroke-width="2"/>'
                f'<text x="{text_x}" y="{y - 4}" text-anchor="{anchor}" class="name">{escape(row["account"])}</text>'
                f'<text x="{text_x}" y="{y + 16}" text-anchor="{anchor}" class="money">'
                f'{escape(money_text(row, one_currency))}</text></g>'
            )

    rings = "".join(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#E5A545" stroke-opacity="{o}"/>'
                    for r, o in [(52, .55), (66, .35), (82, .2)])
    center = (
        f'{rings}<circle cx="{cx}" cy="{cy}" r="40" fill="url(#flow_mid)" stroke="#F0C46E" stroke-width="3"/>'
        f'<path d="M{cx} {cy - 17}L{cx + 19} {cy + 15}H{cx - 19}Z" fill="#F6CD7C" stroke="#F6CD7C" '
        f'stroke-width="5" stroke-linejoin="round"/>'
        f'<path d="M{cx} {cy - 7}V{cy + 4}M{cx} {cy + 10}V{cy + 11}" stroke="#4B2A8C" stroke-width="4" stroke-linecap="round"/>'
        f'<text x="{cx}" y="{cy + 62}" text-anchor="middle" class="here">บัญชีนี้</text>'
    )
    defs = (
        GRADIENT.format(name="flow_in", x1=200, x2=cx, start="#E5A545", end="#7B45B5")
        + GRADIENT.format(name="flow_out", x1=cx, x2=640, start="#6B36B0", end="#E5A545")
        + GRADIENT.format(name="flow_mid", x1=cx - 40, x2=cx + 40, start="#5B2BA6", end="#8E5BB8")
    )
    hidden = [f"{name}อีก {len(rows) - limit} บัญชี" for name, rows in [("เงินเข้า", left), ("เงินออก", right)]
              if len(rows) > limit]
    svg = (f'<div class="flow"><svg viewBox="0 0 850 {height}" role="img" aria-label="กราฟเส้นทางเงินเข้าและออก">'
           f'<defs>{defs}</defs>{"".join(lines)}{center}{"".join(boxes)}</svg></div>')
    return svg, hidden, currencies


def draw_rings(cycles, risk, width=560, height=300):
    """วาดทุกบัญชีที่อยู่ในวงเงินวนกลับ เส้นทองคือวงที่เร็วที่สุด"""
    G = nx.DiGraph()
    for path in cycles["accounts"]:
        path = list(path)
        G.add_edges_from(zip(path, path[1:] + path[:1]))
    U = G.to_undirected()
    groups = sorted(nx.connected_components(U), key=len, reverse=True)
    place = {n: tuple(p) for n, p in nx.kamada_kawai_layout(U.subgraph(groups[0])).items()}
    for number, group in enumerate(groups[1:]):
        for n, (x, y) in nx.circular_layout(sorted(group), scale=0.3).items():
            place[n] = (x + 1.5, y - 0.5 + number)

    xs, ys = [p[0] for p in place.values()], [p[1] for p in place.values()]
    at = {n: (20 + (x - min(xs)) / (max(xs) - min(xs)) * (width - 40),
              20 + (y - min(ys)) / (max(ys) - min(ys)) * (height - 40)) for n, (x, y) in place.items()}
    fast = list(cycles["accounts"].iloc[0])
    gold = set(zip(fast, fast[1:] + fast[:1]))

    shapes = []
    for a, b in sorted(G.edges, key=lambda edge: edge in gold):
        (x1, y1), (x2, y2) = at[a], at[b]
        mx, my = (x1 + x2) / 2 - (y2 - y1) * 0.13, (y1 + y2) / 2 + (x2 - x1) * 0.13
        color, line = ("#EBB04F", 4.5) if (a, b) in gold else ("#A98BCB", 1.5)
        shapes.append(f'<path d="M{x1:.0f} {y1:.0f}Q{mx:.0f} {my:.0f} {x2:.0f} {y2:.0f}" fill="none" '
                      f'stroke="{color}" stroke-width="{line}"/>')
    for n, (x, y) in at.items():
        color = risk_color(risk.get(n))
        shapes.append(f'<g><title>{escape(n)}</title><circle cx="{x:.0f}" cy="{y:.0f}" r="14" fill="{color}" opacity=".18"/>'
                      f'<circle cx="{x:.0f}" cy="{y:.0f}" r="8" fill="{color}"/></g>')
    return (f'<svg class="rings" viewBox="0 0 {width} {height}" role="img" '
            f'aria-label="เครือข่ายบัญชีที่พบเงินวนกลับ">{"".join(shapes)}</svg>', len(G))
