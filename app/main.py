import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.append(str(Path(__file__).resolve().parents[1]))
from src.graph import account_graph, draw_account, limit_nodes

st.set_page_config(page_title="MuleTrace", layout="wide")


def load_transactions():
    rows = [
        # ts, from_id, to_id, amount_paid, payment_format
        ("2022-09-01 09:00", "001_A", "009_M", 5000.0, "ACH"),
        ("2022-09-01 09:20", "002_B", "009_M", 4800.0, "ACH"),
        ("2022-09-01 10:05", "003_C", "009_M", 5200.0, "ACH"),
        ("2022-09-01 10:30", "009_M", "010_X", 7400.0, "ACH"),
        ("2022-09-01 10:45", "009_M", "011_Y", 7300.0, "ACH"),
        ("2022-09-02 13:00", "004_D", "005_E", 250.0, "Credit Card"),
        ("2022-09-03 08:15", "005_E", "004_D", 120.0, "Cheque"),
        ("2022-09-04 17:40", "001_A", "004_D", 900.0, "Cash"),
    ]
    tx = pd.DataFrame(rows, columns=["ts", "from_id", "to_id", "amount_paid", "payment_format"])
    tx["ts"] = pd.to_datetime(tx["ts"])
    tx["tx_id"] = tx.index
    tx["from_bank"] = tx["from_id"].str.split("_").str[0]
    tx["to_bank"] = tx["to_id"].str.split("_").str[0]
    tx["currency_paid"] = "US Dollar"
    tx["amount_received"] = tx["amount_paid"]
    tx["currency_received"] = "US Dollar"
    tx["score"] = tx.groupby("currency_paid")["amount_paid"].rank(pct=True)
    return tx


def load_accounts():
    return pd.DataFrame({
        "account_id": ["009_M", "010_X", "011_Y", "001_A", "004_D", "005_E"],
        "risk_score": [92, 74, 71, 35, 12, 8],
    })


def open_account():
    rows = st.session_state["risk_table"].selection.rows
    if rows:
        st.session_state["account"] = st.session_state["risk_ids"][rows[0]]
        st.session_state["tab"] = "ตรวจธุรกรรม"


tx = load_transactions()
accounts = load_accounts()

if "account" not in st.session_state:
    st.session_state["account"] = accounts["account_id"].iloc[0]

st.title("MuleTrace")
st.write("ระบบช่วยตรวจจับบัญชีม้าและการฟอกเงิน")
st.warning("ตอนนี้ใช้ข้อมูลปลอมเพื่อทดสอบหน้าเว็บ")

with st.sidebar:
    st.header("ตัวกรอง")
    min_score = st.slider("คะแนนความเสี่ยงขั้นต่ำ", 0, 100, 70)
    st.caption("ใช้กับแท็บบัญชีเสี่ยงสูง")

tab_check, tab_risk, tab_model = st.tabs(
    ["ตรวจธุรกรรม", "บัญชีเสี่ยงสูง", "เทียบโมเดล"], key="tab", on_change="rerun"
)

with tab_check:
    account = st.selectbox("เลือกบัญชี", accounts["account_id"], key="account")

    money_in = tx[tx["to_id"] == account]
    money_out = tx[tx["from_id"] == account]
    score = accounts.loc[accounts["account_id"] == account, "risk_score"].iloc[0]

    c1, c2, c3 = st.columns(3)
    c1.metric("คะแนนความเสี่ยง", f"{score}/100")
    c2.metric("รับจากกี่บัญชี", money_in["from_id"].nunique())
    c3.metric("โอนไปกี่บัญชี", money_out["to_id"].nunique())

    st.subheader("เส้นทางเงิน")
    G = account_graph(tx, account)
    small = limit_nodes(G, account)
    risk = dict(zip(accounts["account_id"], accounts["risk_score"]))
    st.iframe(draw_account(small, account, risk), height=520)
    st.caption(f"แสดง {len(small)} จาก {len(G)} บัญชี | น้ำเงิน = เงินเข้า ม่วง = เงินออก")

    show = ["ts", "from_id", "to_id", "amount_paid", "currency_paid", "payment_format"]
    st.subheader("เงินเข้า")
    st.dataframe(money_in[show], hide_index=True)
    st.subheader("เงินออก")
    st.dataframe(money_out[show], hide_index=True)

with tab_risk:
    c1, c2 = st.columns(2)
    word = c1.text_input("ค้นหาเลขบัญชี")
    order = c2.selectbox("เรียงคะแนน", ["มากไปน้อย", "น้อยไปมาก"])

    risky = accounts[accounts["risk_score"] >= min_score]
    risky = risky[risky["account_id"].str.contains(word.strip(), case=False, regex=False)]
    risky = risky.sort_values("risk_score", ascending=(order == "น้อยไปมาก"))
    st.session_state["risk_ids"] = risky["account_id"].tolist()

    st.metric("จำนวนบัญชีที่เข้าเกณฑ์", len(risky))
    if risky.empty:
        st.info("ไม่พบบัญชี ลองลดคะแนนขั้นต่ำหรือเปลี่ยนคำค้นหา")
    else:
        st.caption("กดช่องหน้าแถวเพื่อเปิดดูเส้นทางเงินของบัญชีนั้น")
        st.dataframe(
            risky,
            hide_index=True,
            key="risk_table",
            on_select=open_account,
            selection_mode="single-row",
        )

    st.caption("คะแนนสูงแปลว่าควรตรวจสอบก่อน ไม่ได้แปลว่าผิดจริง")

with tab_model:
    st.subheader("เทียบผลโมเดล")
    models = pd.read_csv(Path(__file__).resolve().parents[1] / "docs" / "model_compare.csv")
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
    st.caption("ผลจากชุด Validation | Precision, Recall และ F1 คิดจาก 10,000 รายการที่คะแนนสูงสุด")
    st.caption("ไม่ใช้ Accuracy เพราะรายการฟอกเงินมีแค่ประมาณ 0.09% ทายว่าปกติทั้งหมดก็ได้เกิน 99%")
