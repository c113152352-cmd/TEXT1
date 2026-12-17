"""依據市府提供的座標尋找鄰近停車場。"""
from math import asin, cos, radians, sin, sqrt


def distance_m(first, second):
    """用球面距離估算兩個座標的直線距離，單位為公尺。"""
    lat1, lat2 = radians(first["lat"]), radians(second["lat"])
    delta_lon = radians(second["lon"] - first["lon"])
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin(delta_lon / 2) ** 2
    return 12_742_000 * asin(sqrt(min(1, h)))


def alternatives(origin, lots):
    candidates = []
    for lot in lots:
        if lot["id"] == origin["id"] or not lot["free"]:
            continue
        distance = distance_m(origin, lot)
        if distance <= 2000:
            candidates.append((distance, lot))
    return sorted(candidates, key=lambda pair: (pair[0], -pair[1]["free"]))[:3]


def map_url(lot):
    return f"https://www.google.com/maps/search/?api=1&query={lot['lat']},{lot['lon']}"


def filter_lots(lots, area, keyword, available, favorites=None):
    text = keyword.strip().casefold()
    return [
        lot for lot in lots
        if (area == "全市" or lot["area"] == area)
        and text in (lot["name"] + lot["address"]).casefold()
        and (not available or lot["free"])
        and (favorites is None or lot["id"] in favorites)
    ]
