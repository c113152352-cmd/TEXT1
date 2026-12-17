"""停車場搜尋、篩選與統計邏輯。"""

import pandas as pd
from text1.domain import CapacityRange


DISTRICT_COLUMN = "行政區"
NAME_COLUMN = "臨時停車處所"
SPOTS_COLUMN = "可提供小型車停車位"
ADDRESS_COLUMN = "地址"
DISPLAY_COLUMNS = [DISTRICT_COLUMN, NAME_COLUMN, SPOTS_COLUMN, ADDRESS_COLUMN]


def filter_parking_data(
    data: pd.DataFrame,
    keyword: str = "",
    districts: list[str] | None = None,
    capacity: CapacityRange | None = None,
    order: str = "原始順序",
) -> pd.DataFrame:
    """依行政區、車位範圍及處所/地址關鍵字篩選。"""
    filtered = data.copy()
    if districts is not None:
        filtered = filtered[filtered[DISTRICT_COLUMN].isin(districts)]

    if capacity:
        filtered = filtered[filtered[SPOTS_COLUMN].map(capacity.includes)]
    if order != "原始順序":
        filtered = filtered.sort_values(SPOTS_COLUMN, ascending=order == "由少到多", kind="stable")
    search_text = keyword.strip()
    if search_text:
        matches_name = filtered[NAME_COLUMN].fillna("").str.contains(
            search_text, case=False, regex=False
        )
        matches_address = filtered[ADDRESS_COLUMN].fillna("").str.contains(
            search_text, case=False, regex=False
        )
        filtered = filtered[matches_name | matches_address]

    return filtered


def get_district_capacity(data: pd.DataFrame) -> pd.Series:
    """計算每個行政區符合條件的車位總數，並由多至少排序。"""
    return data.groupby(DISTRICT_COLUMN)[SPOTS_COLUMN].sum().sort_values(ascending=False)


def district_report(data: pd.DataFrame) -> pd.DataFrame:
    """分母只計入本次查詢的車位。"""
    report = data.groupby(DISTRICT_COLUMN)[SPOTS_COLUMN].agg(["size", "sum", "mean"])
    report.columns = ["處所數", "車位總數", "平均每處車位"]
    total = report["車位總數"].sum()
    report["車位占比 (%)"] = report["車位總數"] * 100 / total if total else 0
    return report.round(2).sort_values("車位總數", ascending=False).reset_index()
