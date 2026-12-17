import unittest
from urllib.parse import unquote_plus
from text1.location import place_card


class LocationTest(unittest.TestCase):
    def test_link(self):
        card = place_card("岡山區", "<岡山國中>", "岡燕路238號", 84)
        self.assertIn("高雄市岡山區岡燕路238號 <岡山國中>", unquote_plus(card))
        self.assertIn("&lt;岡山國中&gt;", card)
        self.assertNotIn("<岡山國中>", card)
