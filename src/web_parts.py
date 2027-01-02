from html import escape

from src.flow import risk_color

ICONS = {
    "payment_format": '<path d="M4 8h14l-4-4M20 16H6l4 4"/>',
    "currency_paid": '<circle cx="12" cy="12" r="9"/><path d="M15 9c-1-2-6-2-6 .5s6 1.5 6 4-5 2.5-6 .5M12 6v12"/>',
    "other": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 3"/>',
}
WARNING = ('<svg class="warn" viewBox="0 0 24 24"><path d="M12 3L22 20H2Z" fill="#C98A2B" stroke="#C98A2B" '
           'stroke-width="2" stroke-linejoin="round"/><path d="M12 9v5M12 17v.5" stroke="#fff" stroke-width="2"/></svg>')

ROW_CSS = """
.box { max-height: 400px; overflow-y: auto; scrollbar-width: thin; }
table { width: 100%; border-collapse: collapse; font-family: var(--st-font); color: #2B1A4F; font-size: 15px; }
th { position: sticky; top: 0; background: #EFEAF6; font-weight: 500; text-align: left; padding: 10px 16px; z-index: 1; }
td { padding: 11px 16px; border-bottom: 1px solid #E6DFF0; white-space: nowrap; }
tbody tr { cursor: pointer; }
tbody tr:hover { background: #F4EFFA; }
tbody tr:focus-visible { outline: 2px solid #5B2BA6; outline-offset: -2px; }
tbody tr.on { background: #F1EAFA; box-shadow: inset 4px 0 #5B2BA6; }
.num { text-align: right; }
.score { display: flex; align-items: center; gap: 12px; font-weight: 600; }
.bar { width: 45%; min-width: 60px; height: 9px; border-radius: 5px; background: #E9E2F2; overflow: hidden; }
.bar i { display: block; height: 100%; background: linear-gradient(90deg, #5B2BA6, #F0B65A); }
"""
ROW_JS = """
export default function ({ data, parentElement, setTriggerValue }) {
  const box = parentElement.querySelector(".box");
  const top = box.scrollTop;
  box.innerHTML = data;
  box.scrollTop = top;
  box.querySelectorAll("tbody tr").forEach((row) => {
    const pick = () => setTriggerValue("picked", row.dataset.account);
    row.onclick = pick;
    row.onkeydown = (e) => { if (e.key === "Enter") pick(); };
  });
}
"""

# st.html ตัดรูป SVG ทิ้ง จึงใส่ HTML ที่มีรูปผ่าน component นี้แทน
PICTURE_JS = """
export default function ({ data, parentElement }) {
  parentElement.querySelector(".picture").innerHTML = data;
}
"""


def level_badge(score):
    if score >= 80:
        return '<span class="badge high">เสี่ยงสูง</span>'
    if score >= 50:
        return '<span class="badge mid">เสี่ยงกลาง</span>'
    return '<span class="badge low">เสี่ยงต่ำ</span>'


def header(logo):
    return f'<div class="brand">{logo}<b>MuleTrace</b><span>Fraud Tracking &amp; Analytics</span></div>'


def score_block(score, note):
    return (f'<div class="score-row"><span class="big">{score:.2f}</span>{level_badge(score)}</div>'
            f'<p class="soft">{escape(note)}</p>')


def icon_reasons(reasons):
    rows = []
    for text in reasons:
        kind = "payment_format" if "ช่องทาง" in text else "currency_paid" if "สกุลเงิน" in text else "other"
        rows.append(f'<li><svg viewBox="0 0 24 24">{ICONS[kind]}</svg><span>{escape(text)}</span></li>')
    return f'<ul class="reasons">{"".join(rows)}</ul>'


def number_reasons(reasons):
    return '<ol class="reasons">' + "".join(f"<li><span>{escape(text)}</span></li>" for text in reasons) + "</ol>"


def legend():
    dots = [("เสี่ยงสูง", 80), ("กลาง", 50), ("ต่ำ", 0), ("ไม่มีคะแนน", None)]
    marks = "".join(f'<span><i style="background:{risk_color(score)}"></i>{name}</span>' for name, score in dots)
    return f'<div class="legend">{marks}<span>เส้นหนา = ยอดใหญ่ในสกุลเงินเดียวกัน</span></div>'


def ring_banner(hit, risk):
    ring = hit.iloc[0]
    path = "".join(
        f'<span class="stop"><i style="background:{risk_color(risk.get(name))}"></i>{escape(name)}</span><b>→</b>'
        for name in ring["accounts"]
    )
    note = (f"วงที่เร็วที่สุดใช้ {ring['hours']:.0f} ชั่วโมง ({ring['start_ts']:%d/%m/%Y %H:%M} ถึง {ring['end_ts']:%d/%m/%Y %H:%M}) "
            "| เป็นข้อมูลประกอบ ไม่ใช่หลักฐานว่าฟอกเงิน และไม่ได้ใช้คิดคะแนน")
    return (f'<div class="ring"><h3>{WARNING}พบเส้นทางวนกลับ {len(hit)} วง<small>{note}</small></h3>'
            f'<div class="path">{path}<span class="stop end">กลับมาบัญชีแรก</span></div></div>')


def money_table(rows, other, title, empty_text):
    if rows.empty:
        return f'<p class="soft empty">{escape(empty_text)}</p>'
    body = "".join(
        f'<tr><td>{row.ts:%d/%m/%Y %H:%M}</td><td>{escape(getattr(row, other))}</td><td class="num">{row.amount_paid:,.2f}</td>'
        f'<td>{escape(row.currency_paid)}</td><td><span class="chip">{escape(row.payment_format)}</span></td></tr>'
        for row in rows.sort_values("ts").itertuples()
    )
    return (f'<div class="table"><table><thead><tr><th>เวลา</th><th>{title}</th><th class="num">จำนวนเงิน</th>'
            f'<th>สกุลเงิน</th><th>ช่องทาง</th></tr></thead><tbody>{body}</tbody></table></div>')


def risk_rows(rows, picked):
    body = "".join(
        f'<tr tabindex="0" data-account="{escape(row.account_id)}" class="{"on" if row.account_id == picked else ""}">'
        f'<td>{escape(row.account_id)}</td><td><div class="score"><span class="bar"><i style="width:{row.risk_score:.2f}%"></i>'
        f'</span>{row.risk_score:.2f}</div></td><td class="num">{row.tx_count:,}</td></tr>'
        for row in rows.itertuples()
    )
    return ('<table><thead><tr><th>เลขบัญชี</th><th>คะแนนความเสี่ยง</th><th class="num">โอนออก (ครั้ง)</th></tr></thead>'
            f"<tbody>{body}</tbody></table>")


def dot_card(percent, question, source, hit, total, hit_text, miss_text, columns=40):
    step = 12
    dots = "".join(
        f'<circle cx="{number % columns * step + 6}" cy="{number // columns * step + 6}" r="4" '
        f'fill="{"#EBB04F" if number < hit else "#A57FD0"}"/>' for number in range(total)
    )
    height = ((total - 1) // columns + 1) * step
    return (f'<div class="score-row"><span class="big mid-size">{percent:.1%}</span><span class="badge high">{question}</span></div>'
            f'<p class="soft">{source}</p><svg class="dots" viewBox="0 0 {columns * step} {height}" role="img" '
            f'aria-label="{hit} {hit_text} {total - hit} {miss_text}">{dots}</svg>'
            f'<div class="legend"><span><i style="background:#EBB04F"></i><b>{hit:,}</b> {hit_text}</span>'
            f'<span><i style="background:#A57FD0"></i><b>{total - hit:,}</b> {miss_text}</span></div>')


def model_bars(models, chosen):
    best = models["pr_auc"].max()
    rows = "".join(
        f'<div class="model {"on" if row.model == chosen else ""}"><span>{escape(row.model)}</span><div>'
        f'<i style="width:{max(row.pr_auc / best * 84, 0.4):.1f}%"></i><em>{row.pr_auc:.3f}</em></div></div>'
        for row in models.itertuples()
    )
    return f'<div class="models">{rows}</div>'


def model_table(models):
    body = "".join(
        f'<tr><td>{escape(row.model)}</td><td class="num">{row.pr_auc:.3f}</td><td class="num">{row.precision:.1%}</td>'
        f'<td class="num">{row.recall:.1%}</td><td class="num">{row.f1:.3f}</td></tr>' for row in models.itertuples()
    )
    return ('<div class="table"><table><thead><tr><th>โมเดล</th><th class="num">PR-AUC</th><th class="num">Precision</th>'
            f'<th class="num">Recall</th><th class="num">F1</th></tr></thead><tbody>{body}</tbody></table></div>')
