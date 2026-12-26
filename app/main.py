import pandas as pd
import streamlit as st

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
    return tx


def load_accounts():
    return pd.DataFrame({
        "account_id": ["009_M", "010_X", "011_Y", "001_A", "004_D", "005_E"],
        "risk_score": [92, 74, 71, 35, 12, 8],
    })


tx = load_transactions()
accounts = load_accounts()

st.title("MuleTrace")
st.write("ระบบช่วยตรวจจับบัญชีม้าและการฟอกเงิน")
st.warning("ตอนนี้ใช้ข้อมูลปลอมเพื่อทดสอบหน้าเว็บ")

with st.sidebar:
    st.header("ตัวกรอง")
    min_score = st.slider("คะแนนความเสี่ยงขั้นต่ำ", 0, 100, 70)
    st.caption("ใช้กับแท็บบัญชีเสี่ยงสูง")

tab_check, tab_risk = st.tabs(["ตรวจธุรกรรม", "บัญชีเสี่ยงสูง"])

with tab_check:
    account = st.selectbox("เลือกบัญชี", accounts["account_id"])

    money_in = tx[tx["to_id"] == account]
    money_out = tx[tx["from_id"] == account]
    score = accounts.loc[accounts["account_id"] == account, "risk_score"].iloc[0]

    c1, c2, c3 = st.columns(3)
    c1.metric("คะแนนความเสี่ยง", f"{score}/100")
    c2.metric("รับจากกี่บัญชี", money_in["from_id"].nunique())
    c3.metric("โอนไปกี่บัญชี", money_out["to_id"].nunique())

    show = ["ts", "from_id", "to_id", "amount_paid", "currency_paid", "payment_format"]
    st.subheader("เงินเข้า")
    st.dataframe(money_in[show], hide_index=True)
    st.subheader("เงินออก")
    st.dataframe(money_out[show], hide_index=True)

with tab_risk:
    risky = accounts[accounts["risk_score"] >= min_score]
    risky = risky.sort_values("risk_score", ascending=False)

    st.metric("จำนวนบัญชีที่เข้าเกณฑ์", len(risky))
    if risky.empty:
        st.info("ไม่มีบัญชีที่ถึงเกณฑ์นี้ ลองลดคะแนนขั้นต่ำ")
    else:
        st.dataframe(risky, hide_index=True)

    st.caption("คะแนนสูงแปลว่าควรตรวจสอบก่อน ไม่ได้แปลว่าผิดจริง")