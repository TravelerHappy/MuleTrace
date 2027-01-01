import duckdb
import pandas as pd

FEATURE_FILE = "feature_matrix_v3.parquet"
TEXT_COLUMNS = ["payment_format", "currency_paid"]


def make_features(df, bundle):
    X = pd.get_dummies(df, columns=TEXT_COLUMNS, dtype=int)
    missing = [col for col in bundle["features"]
               if col not in X.columns and not col.startswith(tuple(TEXT_COLUMNS))]
    if missing:
        raise ValueError(f"ไฟล์ข้อมูลไม่มีคอลัมน์ที่โมเดลต้องใช้: {missing}")
    return X.reindex(columns=bundle["features"], fill_value=0)


def predict_risk(df, bundle):
    X = make_features(df, bundle)
    return bundle["model"].predict_proba(X)[:, 1] * 100


def score_accounts(data_dir, bundle, start, end):
    df = duckdb.execute(f"""
        SELECT c.from_id, m.*
        FROM '{data_dir}/{FEATURE_FILE}' m
        JOIN '{data_dir}/clean.parquet' c ON m.tx_id = c.tx_id
        WHERE m.ts >= CAST(? AS TIMESTAMP) AND m.ts < CAST(? AS TIMESTAMP)
    """, [start, end]).df()
    df["risk_score"] = predict_risk(df, bundle)
    accounts = df.groupby("from_id").agg(
        risk_score=("risk_score", "max"),
        tx_count=("tx_id", "count"),
    ).reset_index()
    accounts = accounts.rename(columns={"from_id": "account_id"})
    accounts["risk_score"] = accounts["risk_score"].astype(float).round(2)
    return accounts.sort_values("risk_score", ascending=False)
