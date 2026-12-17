"""停車場資料的載入與基本整理。"""

from pathlib import Path

import pandas as pd


REQUIRED_COLUMNS = [
    "行政區",
    "臨時停車處所",
    "可提供小型車停車位",
    "地址",
]


def load_parking_data(file_path: Path) -> pd.DataFrame:
    """讀取 CSV，確認必要欄位存在並將車位數轉為整數。"""
    data = pd.read_csv(file_path, encoding="utf-8-sig")
    missing_columns = [column for column in REQUIRED_COLUMNS if column not in data.columns]
    if missing_columns:
        raise ValueError(f"資料檔缺少必要欄位：{', '.join(missing_columns)}")

    if data.empty:
        raise ValueError("資料檔沒有停車處所")
    for column in ("行政區", "臨時停車處所", "地址"):
        data[column] = data[column].fillna("").astype(str).str.strip()
        if data[column].eq("").any():
            raise ValueError(f"{column} 不可空白")

    capacity = pd.to_numeric(data["可提供小型車停車位"], errors="coerce")
    if not (capacity.between(0, 2**31 - 1) & (capacity % 1 == 0)).all():
        raise ValueError("小型車位數必須是非負整數")
    data["可提供小型車停車位"] = capacity.astype(int)
    return data
