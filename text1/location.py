from html import escape
from pathlib import Path
from urllib.parse import quote_plus

TEMPLATE = Path(__file__).with_name("place.html").read_text(encoding="utf-8")


def place_card(area, name, address, spots):
    query = quote_plus(f"高雄市{area}{address} {name}")
    return TEMPLATE.format(
        area=escape(area), name=escape(name), address=escape(address),
        spots=int(spots), url="https://www.google.com/maps/search/?api=1&amp;query=" + query,
    )
