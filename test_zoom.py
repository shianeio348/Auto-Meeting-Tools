import sys
import asyncio
from playwright.async_api import async_playwright

async def go_to_zoom_registration(meeting_url):
    print(f"Opening Zoom meeting: {meeting_url}")
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=False,
            args=[
                '--disable-infobars',
                '--disable-extensions',
                '--disable-notifications',
                '--no-sandbox',
                '--disable-web-security',
                '--allow-running-insecure-content',
            ]
        )
        context = await browser.new_context(
            viewport={'width': 1280, 'height': 720},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        page = await context.new_page()
        try:
            await page.goto(meeting_url, wait_until='domcontentloaded', timeout=30000)
            await page.wait_for_timeout(3000)

            # Try to click "Join from Your Browser"
            selectors = [
                'a:has-text("Join from Your Browser")',
                'button:has-text("Join from Your Browser")',
                '[data-testid="join-from-browser"]',
                '.join-from-browser',
                'a:has-text("launch meeting")',
                'a:has-text("Launch Meeting")'
            ]
            join_clicked = False
            for selector in selectors:
                try:
                    el = await page.wait_for_selector(selector, timeout=5000)
                    if el:
                        await el.click()
                        print(f"Clicked '{selector}'")
                        join_clicked = True
                        break
                except Exception:
                    continue

            if not join_clicked:
                print("❌ 'Join from Your Browser' link not found. This meeting may require the Zoom app or the host has disabled browser join.")
                await page.screenshot(path="zoom_no_browser_option.png")
                print("Screenshot saved as 'zoom_no_browser_option.png'")
                return

            # Wait for the registration/join page to load
            await page.wait_for_timeout(10000)
            print("You should now be at the Zoom meeting registration/join window.")
            # Keep the browser open for manual registration or further automation
            await asyncio.sleep(3600)
        finally:
            await browser.close()

if __name__ == "__main__":
    if len(sys.argv) > 1:
        meeting_url = sys.argv[1]
    else:
        meeting_url = input("Enter Zoom meeting URL: ")
    asyncio.run(go_to_zoom_registration(meeting_url)) 