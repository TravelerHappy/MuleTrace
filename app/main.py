import json
import sys
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
from src.graph import account_graph, draw_account, limit_nodes
from src.thai_reasons import top_reasons
from src.waterfall import draw_waterfall

DEMO = ROOT / "demo"
TABLE_NAMES = {
    "ts": st.column_config.DatetimeColumn("เวลา", format="DD/MM/YYYY HH:mm"),
    "from_id": "ผู้โอน",
    "to_id": "ผู้รับ",
    "amount_paid": st.column_config.NumberColumn("ยอดเงิน", format="localized"),
    "currency_paid": "สกุลเงิน",
    "payment_format": "ช่องทาง",
}

st.set_page_config(page_title="MuleTrace", layout="wide")


@st.cache_resource
def load_model():
    return joblib.load(ROOT / "models" / "model.joblib")


@st.cache_data
def load_accounts():
    return pd.read_parquet(DEMO / "accounts.parquet")


@st.cache_data
def load_transactions(account):
    tx = pd.read_parquet(DEMO / "transactions.parquet")
    tx = tx[(tx["from_id"] == account) | (tx["to_id"] == account)].copy()
    tx["score"] = tx.groupby("currency_paid")["amount_paid"].rank(pct=True)
    return tx


@st.cache_data
def load_reasons(account):
    reasons = pd.read_parquet(DEMO / "reasons.parquet")
    return reasons[reasons["account_id"] == account]


@st.cache_data
def load_cycles():
    return pd.read_parquet(DEMO / "cycles.parquet")


def open_account():
    table_key = f"risk_table_{st.session_state['risk_round']}"
    rows = st.session_state[table_key].selection.rows
    if rows:
        st.session_state["account"] = st.session_state["risk_ids"][rows[0]]
        st.session_state["tab"] = "ตรวจธุรกรรม"
        st.session_state["risk_round"] += 1


def show_table(rows, empty_text):
    if rows.empty:
        st.info(empty_text)
    else:
        show = ["ts", "from_id", "to_id", "amount_paid", "currency_paid", "payment_format"]
        st.dataframe(rows[show], hide_index=True, column_config=TABLE_NAMES)


def risk_level(score):
    if score >= 80:
        return "สูง", "red", "ควรตรวจสอบก่อน"
    if score >= 50:
        return "กลาง", "orange", "ควรติดตามเพิ่มเติม"
    return "ต่ำ", "blue", "ยังไม่พบสัญญาณเด่น"


bundle = load_model()
all_accounts = load_accounts()
accounts = all_accounts.loc[all_accounts["in_demo"], ["account_id", "risk_score", "tx_count"]]

if "account" not in st.session_state:
    st.session_state["account"] = accounts["account_id"].iloc[0]
if "risk_round" not in st.session_state:
    st.session_state["risk_round"] = 0

st.title("MuleTrace")
st.write("ระบบช่วยตรวจจับบัญชีม้าและการฟอกเงิน")
st.info("ใช้ชุดข้อมูลจำลองของ IBM ช่วงวันที่ 9-10 ก.ย. 2022 คะแนนมาจากโมเดล ไม่ใช่ความน่าจะเป็น")

with st.sidebar:
    st.header("ตัวกรอง")
    min_score = st.slider("คะแนนความเสี่ยงขั้นต่ำ", 0, 100, int(bundle["threshold"] * 100))
    st.caption("ใช้กับแท็บบัญชีเสี่ยงสูง")
    st.caption("เดโมมีบัญชีคะแนน 80 ขึ้นไปครบทุกบัญชี ส่วนคะแนนต่ำกว่านั้นเป็นตัวอย่างที่สุ่มมา")

tab_check, tab_risk, tab_model = st.tabs(
    ["ตรวจธุรกรรม", "บัญชีเสี่ยงสูง", "เทียบโมเดล"], key="tab", on_change="rerun"
)

with tab_check:
    account = st.selectbox("เลือกบัญชี", accounts["account_id"], key="account")

    tx = load_transactions(account)
    others = tx[tx["from_id"] != tx["to_id"]]
    money_in = others[others["to_id"] == account]
    money_out = others[others["from_id"] == account]
    info = accounts[accounts["account_id"] == account].iloc[0]
    score = info["risk_score"]
    reasons = load_reasons(account)
    top_tx = tx[tx["tx_id"] == reasons["tx_id"].iloc[0]].iloc[0]

    level, color, advice = risk_level(score)

    with st.container(border=True):
        st.metric("Risk Score", f"{score:.2f}/100")
        st.badge(f"ความเสี่ยง{level}", color=color)
        st.progress(score / 100)
        st.write(advice)
        st.caption(f"คะแนนบัญชี = คะแนนของรายการโอนออกที่สูงที่สุด จากทั้งหมด {info['tx_count']:,} รายการในวันที่ 9-10 ก.ย. 2022 "
                   f"(นับรวมโอนเข้าบัญชีตัวเอง) | คะแนนนี้มาจากรายการวันที่ {top_tx['ts']:%d/%m/%Y %H:%M}")
        st.caption("เป็นคะแนนจัดลำดับ ไม่ใช่ความน่าจะเป็น และไม่ได้แปลว่าผิดจริง")

    c1, c2 = st.columns(2)
    c1.metric("รับจากกี่บัญชี", money_in["from_id"].nunique())
    c2.metric("โอนไปกี่บัญชี", money_out["to_id"].nunique())

    st.subheader("ทำไมได้คะแนนนี้")
    st.write(f"ดูจากรายการที่คะแนนสูงสุดของบัญชีนี้: โอน {top_tx['amount_paid']:,.2f} {top_tx['currency_paid']} "
             f"ไป {top_tx['to_id']} เมื่อ {top_tx['ts']:%d/%m/%Y %H:%M}")
    st.write("**3 เรื่องที่ดันคะแนนขึ้นมากที่สุด**")
    for number, sentence in enumerate(top_reasons(reasons, top_tx), start=1):
        st.write(f"{number}. {sentence}")
    if score < 50:
        st.info("3 เรื่องนี้ดันคะแนนขึ้นก็จริง แต่เมื่อรวมทุกเรื่องแล้ว คะแนนของบัญชีนี้ยังต่ำ")
    st.caption("บอกว่าอะไรดันคะแนนของโมเดล ไม่ได้บอกสาเหตุของการฟอกเงิน | นับประวัติจากข้อมูลที่มีตั้งแต่ 1 ก.ย. 2022")

    with st.expander("ดูกราฟละเอียด (Waterfall)"):
        st.pyplot(draw_waterfall(reasons))
        st.caption("อ่านจากล่างขึ้นบน | แดง = ดันคะแนนขึ้น น้ำเงิน = ดึงคะแนนลง | ตัวเลขเป็นหน่วยของโมเดล ไม่ใช่คะแนน 0-100")

    cycles = load_cycles()
    hit = cycles[cycles["accounts"].apply(lambda a: account in list(a))]
    if len(hit) > 0:
        ring = hit.iloc[0]
        path = list(ring["accounts"])
        st.warning(f"พบเส้นทางวนกลับ {len(hit)} วง")
        st.write(" → ".join(path + [path[0]]))
        st.caption(f"วงที่เร็วที่สุดใช้เวลา {ring['hours']:.0f} ชั่วโมง "
                   f"({ring['start_ts']:%d/%m/%Y %H:%M} ถึง {ring['end_ts']:%d/%m/%Y %H:%M}) | "
                   "เป็นข้อมูลประกอบ ไม่ใช่หลักฐานว่าฟอกเงิน และไม่ได้ใช้คิดคะแนน")

    st.subheader("เส้นทางเงิน")
    G = account_graph(tx, account)
    small = limit_nodes(G, account)
    risk = dict(zip(all_accounts["account_id"], all_accounts["risk_score"]))
    st.iframe(draw_account(small, account, risk), height=520)
    st.caption("สีจุด: แดง = เสี่ยงสูง ส้ม = กลาง ฟ้า = ต่ำ เทา = ไม่มีคะแนน | จุดขอบดำ = บัญชีที่เลือก")
    st.caption("สีเส้น: น้ำเงิน = เงินเข้า ม่วง = เงินออก | เส้นหนา = ยอดใหญ่เมื่อเทียบในสกุลเงินเดียวกัน")
    st.caption(f"แสดง {len(small)} จาก {len(G)} บัญชี | ใต้จุดคือเลขบัญชี 5 ตัวท้าย ชี้ที่จุดหรือเส้นเพื่อดูรายละเอียด")

    st.subheader("เงินเข้า")
    show_table(money_in, "ไม่มีเงินเข้าจากบัญชีอื่นในวันที่ 9-10 ก.ย. 2022")
    st.subheader("เงินออก")
    show_table(money_out, "ไม่มีเงินออกไปบัญชีอื่นในวันที่ 9-10 ก.ย. 2022")
    st.caption(f"ไม่รวมการโอนเข้าบัญชีตัวเอง {len(tx) - len(others)} รายการ")

with tab_risk:
    c1, c2 = st.columns(2)
    word = c1.text_input("ค้นหาเลขบัญชี")
    order = c2.selectbox("เรียงคะแนน", ["มากไปน้อย", "น้อยไปมาก"])

    risky = accounts[accounts["risk_score"] >= min_score]
    risky = risky[risky["account_id"].str.contains(word.strip(), case=False, regex=False)]
    risky = risky.sort_values("risk_score", ascending=(order == "น้อยไปมาก"))
    st.session_state["risk_ids"] = risky["account_id"].tolist()

    st.metric("จำนวนบัญชีที่เข้าเกณฑ์", f"{len(risky):,}")
    if risky.empty:
        st.info("ไม่พบบัญชี ลองลดคะแนนขั้นต่ำหรือเปลี่ยนคำค้นหา")
    else:
        st.caption("กดช่องหน้าแถวเพื่อเปิดดูเส้นทางเงินของบัญชีนั้น")
        st.dataframe(
            risky,
            hide_index=True,
            column_config={
                "account_id": "บัญชี",
                "risk_score": st.column_config.NumberColumn("คะแนนความเสี่ยง", format="%.2f"),
                "tx_count": "จำนวนครั้งที่โอนออก",
            },
            key=f"risk_table_{st.session_state['risk_round']}",
            on_select=open_account,
            selection_mode="single-row",
        )

    st.caption("คะแนนสูงแปลว่าควรตรวจสอบก่อน ไม่ได้แปลว่าผิดจริง")

with tab_model:
    st.subheader("เทียบผลโมเดล")
    st.write(f"โมเดลที่ใช้: {bundle['name']} | ใช้ {len(bundle['features'])} คอลัมน์")

    test = json.loads((ROOT / "docs" / "test_result.json").read_text(encoding="utf-8"))
    st.subheader("ผลสุดท้ายจากชุด Test")
    c1, c2, c3 = st.columns(3)
    c1.metric("PR-AUC", f"{test['pr_auc']:.3f}")
    c2.metric("Precision", f"{test['precision']:.1%}")
    c3.metric("Recall", f"{test['recall']:.1%}")
    st.caption(f"{test['model']} ที่จุดตัด {test['threshold'] * 100:.0f} | เตือน {test['alert']:,} รายการ "
               f"เป็นการฟอกเงินจริง {test['hit']:,} รายการ | วัดครั้งเดียว ไม่ได้ใช้ปรับโมเดล")

    st.subheader("เทียบทุกโมเดลจากชุด Validation")
    models = pd.read_csv(ROOT / "docs" / "model_compare.csv")
    models = models.sort_values("pr_auc", ascending=False)
    st.dataframe(
        models,
        hide_index=True,
        column_config={
            "model": "โมเดล",
            "pr_auc": st.column_config.NumberColumn("PR-AUC", format="%.3f"),
            "precision": st.column_config.NumberColumn("Precision", format="percent"),
            "recall": st.column_config.NumberColumn("Recall", format="percent"),
            "f1": st.column_config.NumberColumn("F1", format="%.3f"),
        },
    )
    st.caption("ผลจากชุด Validation | Precision, Recall และ F1 คิดจาก 10,000 รายการที่คะแนนสูงสุด จึงเทียบกับผล Test ด้านบนตรง ๆ ไม่ได้")
    st.caption("ไม่ใช้ Accuracy เพราะรายการฟอกเงินมีแค่ประมาณ 0.09% ทายว่าปกติทั้งหมดก็ได้เกิน 99%")
