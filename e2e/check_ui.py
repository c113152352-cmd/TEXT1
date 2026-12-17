"""對已啟動的本機 TEXT1 進行可重複的瀏覽器測試。"""
import os
from playwright.sync_api import expect, sync_playwright


def check_ui(page):
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto(os.environ.get("TEXT1_URL", "http://127.0.0.1:8501"))
    switch = page.get_by_role("switch", name="深色模式")
    expect(switch).to_be_visible(timeout=30000)
    heading = page.get_by_role("heading", name="高雄市停車場查詢")
    expect(heading).to_have_css("color", "rgb(20, 41, 56)")
    search = page.get_by_role("textbox", name="處所或地址")
    search.fill("岡山國中")
    search.press("Enter")
    result = page.get_by_text("84 個", exact=True)
    expect(result).to_be_visible()
    switch.click()
    expect(heading).to_have_css("color", "rgb(240, 245, 250)")
    expect(switch).to_be_checked()
    expect(page.locator("html.text1-switching")).to_have_count(0)
    expect(page.get_by_role("menu", include_hidden=True)).to_have_count(0)
    expect(result).to_be_visible()
    switch.press("Space")
    expect(heading).to_have_css("color", "rgb(20, 41, 56)")
    expect(switch).not_to_be_checked()
    expect(page.locator("html.text1-switching")).to_have_count(0)
    expect(page.get_by_role("menu", include_hidden=True)).to_have_count(0)
    switch.dblclick()
    expect(heading).to_have_css("color", "rgb(240, 245, 250)")
    expect(switch).to_be_checked()
    expect(page.locator("html.text1-switching")).to_have_count(0)
    expect(page.get_by_role("menu", include_hidden=True)).to_have_count(0)
    page.get_by_role("button", name="重設查詢").click()
    expect(page.get_by_text("121 處", exact=True)).to_be_visible()
    expect(page.get_by_role("list", name="各行政區小型車位數，由多到少")
           .get_by_role("listitem")).to_have_count(22)
    expect(page.locator("#text1-appearance [role=status]")).to_be_empty()
    expect(page.get_by_test_id("stException")).to_have_count(0)
    assert not errors, errors


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            check_ui(browser.new_page(color_scheme="light", viewport={"width": 1280, "height": 800}))
            print("Theme, keyboard, rapid clicks, search and reset passed.")
        finally:
            browser.close()
