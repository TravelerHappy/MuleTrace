import sys
from pathlib import Path

import duckdb
import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
from src.predict import score_accounts

START, END = "2022-09-07", "2022-09-09"
SAMPLE = 300

bundle = joblib.load(ROOT / "models" / "model.joblib")
scores = score_accounts(ROOT / "data", bundle, START, END)

high = scores[scores["risk_score"] >= 80]
watch = scores[scores["risk_score"].between(50, 80, inclusive="left")].sample(SAMPLE, random_state=42)
normal = scores[scores["risk_score"] < 50].sample(SAMPLE, random_state=42)
chosen = pd.concat([high, watch, normal])

tx = duckdb.execute(f"""
    SELECT tx_id, ts, from_id, to_id, amount_paid, currency_paid, payment_format
    FROM '{ROOT}/data/clean.parquet'
    WHERE ts >= CAST(? AS TIMESTAMP) AND ts < CAST(? AS TIMESTAMP)
      AND (from_id IN (SELECT account_id FROM chosen)
           OR to_id IN (SELECT account_id FROM chosen))
    ORDER BY ts, tx_id
""", [START, END]).df()

in_tx = set(tx["from_id"]) | set(tx["to_id"])
accounts = scores[scores["account_id"].isin(in_tx)].copy()
accounts["in_demo"] = accounts["account_id"].isin(chosen["account_id"])

demo = ROOT / "demo"
demo.mkdir(exist_ok=True)
accounts.to_parquet(demo / "accounts.parquet", index=False)
tx.to_parquet(demo / "transactions.parquet", index=False)
print(f"บัญชีเดโม {len(chosen):,} | บัญชีทั้งหมดในกราฟ {len(in_tx):,} | รายการโอน {len(tx):,}")
