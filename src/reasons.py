from pathlib import Path

import joblib
import pandas as pd
import shap

ROOT = Path(__file__).resolve().parent.parent
b = joblib.load(ROOT / "models" / "model.joblib")
explainer = shap.TreeExplainer(b["model"])


def make_X(df):
    X = pd.get_dummies(df, columns=["payment_format", "currency_paid"])
    return X.reindex(columns=b["features"], fill_value=0)


def shap_table(df):
    X = make_X(df)
    values = pd.DataFrame(explainer(X).values, columns=X.columns)
    for name in ["payment_format", "currency_paid"]:
        cols = [c for c in X.columns if c.startswith(name + "_")]
        values[name] = values[cols].sum(axis=1)
        values = values.drop(columns=cols)
    return values


def top3(row):
    up = row[row > 0].sort_values(ascending=False)
    return list(up.head(3).index)


def ago(m):
    if m < 60:
        return f"{int(m)} นาที"
    if m < 1440:
        return f"{m / 60:.0f} ชั่วโมง"
    return f"{m / 1440:.1f} วัน"

def count_text(who, action, n):
    n = int(n)
    if n == 0:
        return f"{who}ไม่เคย{action}มาก่อน ตั้งแต่ 1 ก.ย."
    return f"{who}เคย{action}มาแล้ว {n:,} ครั้ง ตั้งแต่ 1 ก.ย."

def people_text(who, action, n):
    n = int(n)
    if n == 0:
        return f"ใน 72 ชม. ก่อนหน้า {who}ไม่ได้{action}ใครเลย"
    return f"ใน 72 ชม. ก่อนหน้า {who}ได้{action} {n:,} คน"

def gap_text(who, m):
    if pd.isna(m):
        return f"{who}เพิ่งมีรายการครั้งแรก ตั้งแต่ 1 ก.ย."
    return f"{who}ไม่มีรายการเลยมา {ago(m)} ก่อนรายการนี้"

def say_pair(r):
    n = int(r["pair_count"])
    if n == 0:
        return "ผู้โอนไม่เคยโอนให้ผู้รับรายนี้มาก่อน ตั้งแต่ 1 ก.ย."
    return f"ผู้โอนเคยโอนให้ผู้รับรายนี้มาแล้ว {n:,} ครั้ง ตั้งแต่ 1 ก.ย."

def say_since_pair(r):
    if pd.isna(r["min_since_pair"]):
        return "ผู้โอนไม่เคยโอนให้ผู้รับรายนี้มาก่อน ตั้งแต่ 1 ก.ย."
    return f"ผู้โอนโอนให้ผู้รับรายนี้ครั้งล่าสุดเมื่อ {ago(r['min_since_pair'])} ก่อนรายการนี้"

def say_since_in(r):
    if pd.isna(r["min_since_in"]):
        return "ผู้โอนไม่เคยรับเงินจากบัญชีอื่นมาก่อน ตั้งแต่ 1 ก.ย."
    return f"ผู้โอนรับเงินจากบัญชีอื่นครั้งล่าสุดเมื่อ {ago(r['min_since_in'])} ก่อนรายการนี้"

def say_format(r):
    if r["payment_format"] == "ACH":
        return "โอนผ่าน ACH ช่องทางที่พบการฟอกมากที่สุดในข้อมูลชุดนี้"
    return f"โอนผ่านช่องทาง {r['payment_format']}"

say = {
    # ตัวรายการ
    "payment_format": say_format,
    "log_amount": lambda r: f"ยอดโอน {r['amount_paid']:,.2f} {r['currency_paid']}",
    "currency_paid": lambda r: f"จ่ายด้วยสกุลเงิน {r['currency_paid']}",
    # คู่โอน
    "pair_count": say_pair,
    "min_since_pair": say_since_pair,
    # จำนวนครั้ง ตั้งแต่ 1 ก.ย.
    "s_in_all": lambda r: count_text("ผู้โอน", "รับเงิน", r["s_in_all"]),
    "r_in_all": lambda r: count_text("ผู้รับ", "รับเงิน", r["r_in_all"]),
    "r_out_all": lambda r: count_text("ผู้รับ", "โอนเงิน", r["r_out_all"]),
    # เวลาที่เงียบไป
    "s_gap": lambda r: gap_text("ผู้โอน", r["s_gap"]),
    "r_gap": lambda r: gap_text("ผู้รับ", r["r_gap"]),
    "min_since_in": say_since_in,
    # จำนวนคน ใน 72 ชม.
    "s_ach_to_people": lambda r: people_text("ผู้โอน", "ส่ง ACH ให้", r["s_ach_to_people"]),
    "s_ach_from_people": lambda r: people_text("ผู้โอน", "รับ ACH จาก", r["s_ach_from_people"]),
    "r_ach_from_people": lambda r: people_text("ผู้รับ", "รับ ACH จาก", r["r_ach_from_people"]),
    "fan_out_72h": lambda r: people_text("ผู้โอน", "ส่งเงินให้", r["fan_out_72h"]),
}

OTHER = "มีพฤติกรรมอื่นของบัญชีที่ทำให้คะแนนสูงขึ้น"


def reasons(r, names):
    out = []
    for name in names:
        text = say[name](r) if name in say else OTHER
        if text not in out:
            out.append(text)
    return out


def explain(df):
    df = df.reset_index(drop=True)
    values = shap_table(df)
    return [reasons(df.loc[i], top3(values.loc[i])) for i in df.index]