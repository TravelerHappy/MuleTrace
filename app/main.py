import json
import sys
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
from src import web_parts as web
from src.flow import draw_flow, draw_rings
from src.thai_reasons import top_reasons
from src.waterfall import draw_waterfall

APP = ROOT / "app"
DEMO = ROOT / "demo"
DATES = "9-10 ก.ย. 2022"

st.set_page_config(page_title="MuleTrace", page_icon=str(APP / "logo.svg"), layout="wide")
st.html(APP / "style.css")
risk_table = st.components.v2.component(
    "risk_table", html='<div class="box"></div>', css=web.ROW_CSS, js=web.ROW_JS
)
picture = st.components.v2.component(
    "picture", html='<div class="picture"></div>', js=web.PICTURE_JS, isolate_styles=False
)


@st.cache_resource
def load_model():
    return joblib.load(ROOT / "models" / "model.joblib")


@st.cache_data
def load_accounts():
    return pd.read_parquet(DEMO / "accounts.parquet")


@st.cache_data
def load_transactions(account):
    tx = pd.read_parquet(DEMO / "transactions.parquet")
    return tx[(tx["from_id"] == account) | (tx["to_id"] == account)]


@st.cache_data
def load_reasons(account):
    reasons = pd.read_parquet(DEMO / "reasons.parquet")
    return reasons[reasons["account_id"] == account]


@st.cache_data
def load_cycles():
    return pd.read_parquet(DEMO / "cycles.parquet")


@st.cache_data
def load_rings():
    return draw_rings(load_cycles(), risk)


def explain(account):
    tx = load_transactions(account)
    reasons = load_reasons(account)
    top_tx = tx[tx["tx_id"] == reasons["tx_id"].iloc[0]].iloc[0]
    return tx, reasons, top_tx


def pick_row():
    st.session_state["picked"] = st.session_state["risk_table"].picked


def open_account(account):
    st.session_state["account"] = account
    st.session_state["tab"] = "ตรวจธุรกรรม"


bundle = load_model()
all_accounts = load_accounts()
risk = dict(zip(all_accounts["account_id"], all_accounts["risk_score"]))
accounts = all_accounts.loc[all_accounts["in_demo"], ["account_id", "risk_score", "tx_count"]]
accounts = accounts.sort_values(["risk_score", "account_id"], ascending=[False, True])
cut = int(bundle["threshold"] * 100)

picture(data=web.header((APP / "logo.svg").read_text(encoding="utf-8")), key="header")
with st.container(key="nav"):
    tab_risk, tab_check, tab_model = st.tabs(
        ["บัญชีเสี่ยงสูง", "ตรวจธุรกรรม", "เทียบโมเดล"], key="tab", on_change="rerun"
    )

with tab_risk:
    with st.container(key="hero"):
        left, right = st.columns([1, 1.1], vertical_alignment="center", gap="large")
        with left:
            st.html(f'<h2 class="title">ตามรอยเงิน<br>เริ่มจากบัญชีที่ควรตรวจก่อน</h2><p class="soft">โมเดลพบ '
                    f'{(accounts["risk_score"] >= cut).sum():,} บัญชีที่คะแนน {cut} ขึ้นไป พร้อมเหตุผลและเส้นทางเงินของแต่ละบัญชี</p>')
            with st.form("search", border=False):
                box, button = st.columns([3, 1], vertical_alignment="bottom")
                word = box.text_input("ค้นหาเลขบัญชี", placeholder="ค้นหาเลขบัญชี", icon=":material/search:",
                                      label_visibility="collapsed")
                button.form_submit_button("ค้นหา", width="stretch")
        with right:
            ring_map, ring_size = load_rings()
            picture(key="ring_map", data=f'{ring_map}<p class="soft small" style="text-align:center">{ring_size} บัญชีที่พบเงินวนกลับ | '
                    f'เส้นทองคือวงที่เร็วที่สุด {load_cycles()["hours"].iloc[0]:.0f} ชั่วโมง</p>')

    left, right = st.columns([1.75, 1], gap="medium")
    with left:
        count, slide, sort = st.columns([1, 1.3, 1], vertical_alignment="center", gap="medium")
        min_score = slide.slider("คะแนนขั้นต่ำ", 0, 100, cut)
        order = sort.selectbox("เรียงคะแนน", ["คะแนนมากไปน้อย", "คะแนนน้อยไปมาก"])

        risky = accounts[accounts["risk_score"] >= min_score]
        risky = risky[risky["account_id"].str.contains(word.strip(), case=False, regex=False)]
        if order == "คะแนนน้อยไปมาก":
            risky = risky.iloc[::-1]
        count.html(f'<h3 class="card-title">{len(risky):,} บัญชี</h3>')

        ids = risky["account_id"].tolist()
        picked = st.session_state.get("picked")
        if picked not in ids:
            picked = ids[0] if ids else None
        if picked is None:
            st.info("ไม่พบบัญชี ลองลดคะแนนขั้นต่ำหรือเปลี่ยนคำค้นหา")
        else:
            with st.container(key="risk_list"):
                risk_table(data=web.risk_rows(risky, picked), key="risk_table", on_picked_change=pick_row)
        st.html('<p class="soft small">เดโมมีบัญชีคะแนน 80 ขึ้นไปครบทุกบัญชี ส่วนคะแนนต่ำกว่านั้นเป็นตัวอย่างที่สุ่มมา</p>')
    if picked:
        with right, st.container(key="preview"):
            _, reasons, top_tx = explain(picked)
            st.html(f'<div>{picked}</div><div class="score-row"><span class="big mid-size">{risk[picked]:.2f}</span>'
                    f'{web.level_badge(risk[picked])}</div><h3 class="card-title" style="margin-top:.8rem">ทำไมได้คะแนนนี้</h3>'
                    f'{web.number_reasons(top_reasons(reasons, top_tx))}')
            st.button("ดูเส้นทางเงิน →", width="stretch", on_click=open_account, args=(picked,))

with tab_check:
    left, right = st.columns([1, 1.75], gap="medium")
    with left:
        account = st.selectbox("เลือกบัญชี", accounts["account_id"], key="account", label_visibility="collapsed")
        tx, reasons, top_tx = explain(account)
        others = tx[tx["from_id"] != tx["to_id"]]
        money_in = others[others["to_id"] == account]
        money_out = others[others["from_id"] == account]
        score = risk[account]
        sent = accounts.loc[accounts["account_id"] == account, "tx_count"].iloc[0]

        st.html(web.score_block(score, f"คะแนนสูงสุดจากรายการโอนออก {sent:,} รายการ เต็ม 100"))
        with st.container(key="why"):
            low_note = "เรื่องเหล่านี้ดันคะแนนขึ้นก็จริง แต่รวมทุกเรื่องแล้วคะแนนยังต่ำ | " if score < 50 else ""
            picture(key="reasons", data=f'<h3 class="card-title">ทำไมได้คะแนนนี้</h3>{web.icon_reasons(top_reasons(reasons, top_tx))}'
                    f'<p class="soft small" style="margin-top:.6rem">{low_note}ดูจากรายการที่คะแนนสูงสุด: '
                    f'{top_tx["amount_paid"]:,.2f} {top_tx["currency_paid"]} ไป {top_tx["to_id"]} '
                    f'เมื่อ {top_tx["ts"]:%d/%m/%Y %H:%M} | บอกว่าอะไรดันคะแนน ไม่ได้บอกสาเหตุของการฟอกเงิน</p>')
    with right, st.container(key="flow_card"):
        flow, hidden, currencies = draw_flow(money_in, money_out, risk)
        unit = f"หน่วย: {min(currencies)}" if len(currencies) == 1 else f"{len(currencies)} สกุลเงิน"
        unit = f"<em>{unit}</em>" if currencies else ""
        picture(key="flow", data=f'<div class="flow-head"><span>รับจาก {money_in["from_id"].nunique()} บัญชี</span>{unit}'
                f'<b>โอนไป {money_out["to_id"].nunique()} บัญชี</b></div>{flow}{web.legend()}')
        if hidden:
            st.html(f'<p class="soft small">กราฟแสดงฝั่งละไม่เกิน 6 บัญชีที่ยอดใหญ่สุด ยังมี{" และ".join(hidden)} ดูครบได้ในตาราง</p>')

    cycles = load_cycles()
    hit = cycles[cycles["accounts"].apply(lambda path: account in list(path))]
    if len(hit) > 0:
        picture(data=web.ring_banner(hit, risk), key="ring")

    with st.container(key="money"):
        tab_out, tab_in, tab_shap = st.tabs(
            [f"เงินออก {len(money_out)}", f"เงินเข้า {len(money_in)}", "กราฟเหตุผลแบบละเอียด"]
        )
        tab_out.html(web.money_table(money_out, "to_id", "ไปบัญชี", f"ไม่มีเงินออกไปบัญชีอื่นในวันที่ {DATES}"))
        tab_in.html(web.money_table(money_in, "from_id", "จากบัญชี", f"ไม่มีเงินเข้าจากบัญชีอื่นในวันที่ {DATES}"))
        with tab_shap:
            if tab_check.open:
                st.pyplot(draw_waterfall(reasons), width=820)
            st.caption("อ่านจากล่างขึ้นบน | แดง = ดันคะแนนขึ้น น้ำเงิน = ดึงคะแนนลง | ตัวเลขเป็นหน่วยของโมเดล ไม่ใช่คะแนน 0-100")
        if len(tx) > len(others):
            st.caption(f"ไม่รวมการโอนเข้าบัญชีตัวเอง {len(tx) - len(others)} รายการ")

with tab_model:
    test = json.loads((ROOT / "docs" / "test_result.json").read_text(encoding="utf-8"))
    models = pd.read_csv(ROOT / "docs" / "model_compare.csv").sort_values("pr_auc", ascending=False)
    real = round(test["hit"] / test["recall"])

    st.html(f'<h2 class="title">โมเดลจับได้แม่นแค่ไหน</h2><p class="soft">1 จุด = 1 รายการโอน | ผลสุดท้ายของ {test["model"]} '
            f'วัดครั้งเดียวที่จุดตัด {test["threshold"] * 100:.0f}</p>')
    left, right = st.columns(2, gap="medium")
    with left, st.container(key="precision", height="stretch"):
        picture(key="precision_dots", data=web.dot_card(test["precision"], "เตือนแล้วถูกกี่รายการ", f'Precision จาก {test["alert"]:,} รายการที่เตือน',
                             test["hit"], test["alert"], "ฟอกเงินจริง", "เตือนผิด"))
    with right, st.container(key="recall", height="stretch"):
        picture(key="recall_dots", data=web.dot_card(test["recall"], "เจอการฟอกเงินครบแค่ไหน", f"Recall จากการฟอกเงินจริง {real:,} รายการ",
                             test["hit"], real, "ตรวจเจอ", "หลุดไป"))
    left, right = st.columns([1.6, 1], gap="medium")
    with left, st.container(key="compare", height="stretch"):
        st.html('<h3 class="card-title">เทียบกับโมเดลอื่นที่ลอง</h3><p class="soft">PR-AUC จากชุด Validation ยิ่งสูงยิ่งดี</p>'
                + web.model_bars(models, test["model"]))
    with right, st.container(key="read", height="stretch"):
        st.html(f'<h3 class="card-title">อ่านผลยังไง</h3><p>PR-AUC ของผลสุดท้ายคือ <b>{test["pr_auc"]:.3f}</b> '
                'วัดจากข้อมูลที่ไม่เคยใช้เลือกโมเดล</p><p>ไม่ใช้ Accuracy เพราะรายการฟอกเงินมีประมาณ 0.09% '
                'ทายว่าปกติทั้งหมดก็ได้เกิน 99%</p>')
    with st.expander("ดู Precision, Recall และ F1 ทุกโมเดล"):
        st.html(web.model_table(models))
        st.caption("ผลจากชุด Validation | Precision, Recall และ F1 คิดจาก 10,000 รายการที่คะแนนสูงสุด จึงเทียบกับผล Test ด้านบนตรง ๆ ไม่ได้")

st.html(f'<div class="foot">ข้อมูลจำลองของ IBM วันที่ {DATES} | คะแนนใช้จัดลำดับการตรวจ ไม่ใช่ความน่าจะเป็น และไม่ได้แปลว่าผิดจริง</div>')
