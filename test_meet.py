import asyncio
from playwright.async_api import async_playwright

async def test_meet_join(meet_url):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, args=[
            '--use-fake-ui-for-media-stream',
            '--disable-infobars',
            '--disable-extensions',
            '--disable-notifications',
            '--no-sandbox',
        ])
        context = await browser.new_context()
        page = await context.new_page()
        
        print(f"Testing meeting join: {meet_url}")
        await page.goto(meet_url, wait_until='networkidle')
        await page.wait_for_timeout(5000)
        
        # Look for the "Ask to join" button specifically
        ask_join_button = await page.query_selector('text="Ask to join"')
        if ask_join_button:
            print("✓ Found 'Ask to join' button!")
            print("✓ Meeting is active and ready to join")
            
            # Click the button
            await ask_join_button.click()
            print("✓ Clicked 'Ask to join' button")
            
            # Wait a bit to see what happens
            await page.wait_for_timeout(3000)
            print("✓ Test completed successfully!")
        else:
            print("✗ Could not find 'Ask to join' button")
            print("Meeting might not be active or accessible")
        
        await browser.close()

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        meet_url = sys.argv[1]
    else:
        print("Usage: python test_meet.py <meeting_url>")
        sys.exit(1)
    asyncio.run(test_meet_join(meet_url)) 