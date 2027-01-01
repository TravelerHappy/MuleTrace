import pandas as pd

SENTENCES = {
    "payment_format": "โอนผ่านช่องทาง {value}",
    "currency_paid": "โอนด้วยสกุลเงิน {value}",
    "log_amount": "ยอดที่โอนคือ {amount} {paid}",
    "hour": "โอนช่วงเวลา {value} นาฬิกา",
    "is_cross_bank": "โอนข้ามธนาคาร",
    "is_cross_currency": "สกุลเงินที่จ่ายกับที่รับไม่ตรงกัน",
    "pair_count": "บัญชีนี้เคยโอนให้ปลายทางนี้มาก่อน {value} ครั้ง",
    "min_since_pair": "บัญชีนี้โอนให้ปลายทางนี้ครั้งล่าสุดเมื่อ {time}ก่อน",
    "fan_out_24h": "บัญชีนี้โอนไปหา {value} บัญชี ใน 24 ชม. ก่อนหน้า",
    "fan_out_72h": "บัญชีนี้โอนไปหา {value} บัญชี ใน 72 ชม. ก่อนหน้า",
    "out_sum_24h": "บัญชีนี้โอนออกรวม {money} {paid} ใน 24 ชม. ก่อนหน้า",
    "out_sum_72h": "บัญชีนี้โอนออกรวม {money} {paid} ใน 72 ชม. ก่อนหน้า",
    "min_since_in": "บัญชีนี้ได้รับเงินครั้งล่าสุดเมื่อ {time}ก่อน",
    "has_in_before": "บัญชีนี้เคยได้รับเงินมาก่อน",
    "has_in_24h": "บัญชีนี้ได้รับเงินสกุลเดียวกันใน 24 ชม. ก่อนหน้า",
    "out_in_ratio": "ใน 24 ชม. บัญชีนี้โอนออกรวมรายการนี้เป็น {value} เท่าของเงินที่รับเข้า",
    "s_out_24h": "บัญชีนี้มีรายการออก {value} ครั้ง ใน 24 ชม. ก่อนหน้า",
    "s_in_24h": "บัญชีนี้มีรายการเข้า {value} ครั้ง ใน 24 ชม. ก่อนหน้า",
    "s_out_all": "บัญชีนี้มีรายการออกก่อนหน้านี้ {value} ครั้ง",
    "s_in_all": "บัญชีนี้มีรายการเข้าก่อนหน้านี้ {value} ครั้ง",
    "s_gap": "บัญชีนี้มีรายการล่าสุดเมื่อ {time}ก่อน",
    "s_ach_to_people": "บัญชีนี้โอน ACH ไปหา {value} บัญชี ใน 72 ชม. ก่อนหน้า",
    "s_ach_from_people": "บัญชีนี้รับ ACH จาก {value} บัญชี ใน 72 ชม. ก่อนหน้า",
    "s_ach_out_times": "บัญชีนี้โอน ACH ออก {value} ครั้ง ใน 72 ชม. ก่อนหน้า",
    "s_ach_in_times": "บัญชีนี้รับ ACH เข้า {value} ครั้ง ใน 72 ชม. ก่อนหน้า",
    "fan_in_24h": "ปลายทางรับเงินจาก {value} บัญชี ใน 24 ชม. ก่อนหน้า",
    "fan_in_72h": "ปลายทางรับเงินจาก {value} บัญชี ใน 72 ชม. ก่อนหน้า",
    "in_sum_24h": "ปลายทางรับเงินรวม {money} {paid} ใน 24 ชม. ก่อนหน้า",
    "in_sum_72h": "ปลายทางรับเงินรวม {money} {paid} ใน 72 ชม. ก่อนหน้า",
    "r_out_24h": "ปลายทางมีรายการออก {value} ครั้ง ใน 24 ชม. ก่อนหน้า",
    "r_in_24h": "ปลายทางมีรายการเข้า {value} ครั้ง ใน 24 ชม. ก่อนหน้า",
    "r_out_all": "ปลายทางมีรายการออกก่อนหน้านี้ {value} ครั้ง",
    "r_in_all": "ปลายทางมีรายการเข้าก่อนหน้านี้ {value} ครั้ง",
    "r_gap": "ปลายทางมีรายการล่าสุดเมื่อ {time}ก่อน",
    "r_ach_to_people": "ปลายทางโอน ACH ไปหา {value} บัญชี ใน 72 ชม. ก่อนหน้า",
    "r_ach_from_people": "ปลายทางรับ ACH จาก {value} บัญชี ใน 72 ชม. ก่อนหน้า",
    "r_ach_out_times": "ปลายทางโอน ACH ออก {value} ครั้ง ใน 72 ชม. ก่อนหน้า",
    "r_ach_in_times": "ปลายทางรับ ACH เข้า {value} ครั้ง ใน 72 ชม. ก่อนหน้า",
}

SPECIAL = {
    ("payment_format", "ACH"): "โอนผ่านช่องทาง ACH (ระบบโอนเงินระหว่างธนาคารของสหรัฐฯ)",
    ("pair_count", "0"): "บัญชีนี้ไม่เคยโอนให้ปลายทางนี้มาก่อน",
    ("min_since_pair", None): "บัญชีนี้ไม่เคยโอนให้ปลายทางนี้มาก่อน",
    ("min_since_in", None): "บัญชีนี้ไม่เคยได้รับเงินจากบัญชีอื่นมาก่อน",
    ("s_gap", None): "บัญชีนี้ไม่เคยมีรายการมาก่อน",
    ("r_gap", None): "ปลายทางไม่เคยมีรายการมาก่อน",
    ("out_in_ratio", None): "บัญชีนี้ไม่ได้รับเงินสกุลเดียวกันเลยใน 24 ชม. ก่อนหน้า",
    ("has_in_24h", "0"): "บัญชีนี้ไม่ได้รับเงินสกุลเดียวกันเลยใน 24 ชม. ก่อนหน้า",
    ("has_in_before", "0"): "บัญชีนี้ไม่เคยได้รับเงินจากบัญชีอื่นมาก่อน",
    ("is_cross_bank", "0"): "โอนภายในธนาคารเดียวกัน",
    ("is_cross_currency", "0"): "สกุลเงินที่จ่ายกับที่รับตรงกัน",
}


def time_text(minutes):
    if minutes < 60:
        return f"{minutes:.0f} นาที"
    if minutes < 1440:
        return f"{minutes / 60:.1f} ชั่วโมง"
    return f"{minutes / 1440:.1f} วัน"


def to_sentence(feature, value, tx):
    if pd.isna(value):
        value = None
    if (feature, value) in SPECIAL:
        return SPECIAL[(feature, value)]
    if feature not in SENTENCES:
        return f"{feature} = {value}"

    is_text = feature in ("payment_format", "currency_paid")
    number = 0 if is_text or value is None else float(value)
    return SENTENCES[feature].format(
        value=value,
        money=f"{number:,.2f}",
        time=time_text(number),
        amount=f"{tx['amount_paid']:,.2f}",
        paid=tx["currency_paid"],
    )


def top_reasons(reasons, tx, limit=3):
    up = reasons[reasons["shap"] > 0]
    sentences = []
    for row in up.sort_values("shap", ascending=False).itertuples():
        sentence = to_sentence(row.feature, row.value, tx)
        if sentence not in sentences:
            sentences.append(sentence)
    return sentences[:limit]
