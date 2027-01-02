import sys
from pathlib import Path

import duckdb
import joblib
import pandas as pd
import xgboost as xgb

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
from src.predict import FEATURE_FILE, TEXT_COLUMNS, make_features, predict_risk

START, END = "2022-09-09", "2022-09-11"


def to_text(value):
    if pd.isna(value):
        return None
    if isinstance(value, str):
        return value
    return f"{value:.2f}".rstrip("0").rstrip(".")


bundle = joblib.load(ROOT / "models" / "model.joblib")
accounts = pd.read_parquet(ROOT / "demo" / "accounts.parquet")
chosen = accounts[accounts["in_demo"]]

df = duckdb.execute(f"""
    SELECT c.from_id AS account_id, m.* EXCLUDE (is_laundering)
    FROM '{ROOT}/data/{FEATURE_FILE}' m
    JOIN '{ROOT}/data/clean.parquet' c ON m.tx_id = c.tx_id
    WHERE m.ts >= CAST(? AS TIMESTAMP) AND m.ts < CAST(? AS TIMESTAMP)
      AND c.from_id IN (SELECT account_id FROM chosen)
""", [START, END]).df()

df["risk_score"] = predict_risk(df, bundle)
top = df.sort_values(["risk_score", "tx_id"], ascending=[False, True])
top = top.drop_duplicates("account_id").reset_index(drop=True)

model = bundle["model"]
X = make_features(top, bundle)
parts = model.get_booster().predict(
    xgb.DMatrix(X), pred_contribs=True, iteration_range=(0, model.best_iteration + 1)
)
shap = pd.DataFrame(parts[:, :-1], columns=bundle["features"])
for name in TEXT_COLUMNS:
    cols = [col for col in shap.columns if col.startswith(name + "_")]
    shap[name] = shap[cols].sum(axis=1)
    shap = shap.drop(columns=cols)

tables = []
for feature in shap.columns:
    tables.append(pd.DataFrame({
        "account_id": top["account_id"],
        "tx_id": top["tx_id"],
        "feature": feature,
        "value": top[feature].map(to_text),
        "shap": shap[feature],
        "base": parts[:, -1],
    }))

reasons = pd.concat(tables).sort_values(["account_id", "shap"], ascending=[True, False])
reasons.to_parquet(ROOT / "demo" / "reasons.parquet", index=False)
print(f"บัญชี {len(top):,} | ฟีเจอร์ {len(shap.columns)} | แถว {len(reasons):,}")
