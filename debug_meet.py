import asyncio
from playwright.async_api import async_playwright

async def debug_meet(meet_url):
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
        
        print(f"Navigating to meeting: {meet_url}")
        await page.goto(meet_url, wait_until='networkidle')
        
        # Wait for the page to load
        await page.wait_for_timeout(5000)
        
        print("\n=== DEBUGGING GOOGLE MEET PAGE ===")
        
        # Get page title
        title = await page.title()
        print(f"Page title: {title}")
        
        # Get current URL
        current_url = page.url
        print(f"Current URL: {current_url}")
        
        # Look for all buttons on the page
        buttons = await page.query_selector_all('button')
        print(f"\nFound {len(buttons)} buttons on the page:")
        
        for i, button in enumerate(buttons):
            try:
                aria_label = await button.get_attribute('aria-label')
                text_content = await button.text_content()
                jsname = await button.get_attribute('jsname')
                class_name = await button.get_attribute('class')
                
                print(f"Button {i+1}:")
                print(f"  aria-label: {aria_label}")
                print(f"  text: {text_content}")
                print(f"  jsname: {jsname}")
                print(f"  class: {class_name}")
                print("---")
            except Exception as e:
                print(f"Button {i+1}: Error getting attributes - {e}")
        
        # Look for specific text patterns
        print("\n=== LOOKING FOR SPECIFIC TEXT ===")
        
        text_patterns = [
            "Join now",
            "join now", 
            "Ask to join",
            "ask to join",
            "Meeting hasn't started",
            "meeting hasn't started",
            "You can't join",
            "can't join"
        ]
        
        for pattern in text_patterns:
            try:
                elements = await page.query_selector_all(f'text="{pattern}"')
                if elements:
                    print(f"Found '{pattern}': {len(elements)} elements")
                else:
                    print(f"'{pattern}': Not found")
            except Exception as e:
                print(f"Error searching for '{pattern}': {e}")
        
        # Take a screenshot for visual debugging
        await page.screenshot(path="debug_screenshot.png")
        print("\nScreenshot saved as 'debug_screenshot.png'")
        
        # Wait for user input before closing
        input("\nPress Enter to close the browser...")
        await browser.close()

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        meet_url = sys.argv[1]
    else:
        meet_url = "https://meet.google.com/test-meeting-link"
    asyncio.run(debug_meet(meet_url)) 