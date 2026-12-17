"""停車查詢的領域規則，不依賴畫面或資料庫。"""
from dataclasses import dataclass


@dataclass(frozen=True)
class CapacityRange:
    minimum: int
    maximum: int

    def __post_init__(self):
        if self.minimum < 0 or self.maximum < self.minimum:
            raise ValueError("請確認車位範圍")

    def includes(self, spots: int) -> bool:
        return self.minimum <= spots <= self.maximum
