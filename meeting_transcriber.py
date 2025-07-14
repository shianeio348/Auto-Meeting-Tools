import sys
import asyncio
import time
import os
from playwright.async_api import async_playwright, Page

GOOGLE_MEET_URL = "https://meet.google.com/"  # Replace with your actual meeting link
SESSION_FILE = "google_login.json"

async def wait_for_stable_page(page: Page, timeout=30):
    # Wait for the page to be stable after navigation
    for _ in range(timeout):
        try:
            await page.wait_for_load_state('networkidle', timeout=1000)
            return True
        except Exception:
            await asyncio.sleep(1)
    return False

async def save_google_session(context):
    print("[DEBUG] Saving Google login session to google_login.json...")
    await context.storage_state(path=SESSION_FILE)
    print("[DEBUG] Session saved.")

async def join_meet(meet_url):
    max_retries = 5
    retries = 0
    session_exists = os.path.exists(SESSION_FILE)
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, args=[
            '--use-fake-ui-for-media-stream',
            '--disable-infobars',
            '--disable-extensions',
            '--disable-notifications',
            '--no-sandbox',
            '--disable-blink-features=AutomationControlled',
            '--disable-web-security',
            '--allow-running-insecure-content',
            '--disable-features=VizDisplayCompositor',
            '--disable-dev-shm-usage',
            '--no-first-run',
            '--no-default-browser-check',
            '--disable-default-apps',
            '--disable-popup-blocking',
            '--disable-translate',
            '--disable-background-timer-throttling',
            '--disable-backgrounding-occluded-windows',
            '--disable-renderer-backgrounding',
            '--disable-features=TranslateUI',
            '--disable-ipc-flooding-protection'
        ])
        if session_exists:
            print("[DEBUG] Loading saved Google session from google_login.json...")
            context = await browser.new_context(
                storage_state=SESSION_FILE,
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                viewport={'width': 1280, 'height': 720},
                locale='en-US',
                timezone_id='America/New_York'
            )
        else:
            print("[DEBUG] No saved session found. Please log in to Google manually in the opened browser window.")
            context = await browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                viewport={'width': 1280, 'height': 720},
                locale='en-US',
                timezone_id='America/New_York'
            )
            page = await context.new_page()
            await page.goto('https://accounts.google.com/')
            try:
                print("[DEBUG] Waiting for Google login to complete in the browser window...")
                # Wait for the Google account avatar or main page to appear (user is logged in)
                # This selector targets the Google Account avatar in the top right
                await page.wait_for_selector('a[href^="https://myaccount.google.com"] img', timeout=300000)  # Wait up to 5 minutes
                print("[DEBUG] Google login detected. Saving session...")
                await save_google_session(context)
                print("[DEBUG] Session saved. You may now close the browser window.")
            except Exception as e:
                print(f"[ERROR] Something went wrong during login/session save: {e}")
                await browser.close()
                return False
        page = await context.new_page()
        await page.set_extra_http_headers({
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })
        # Go directly to the meeting link
        blocked_selector = 'text="You can\'t join this video call"'
        while retries < max_retries:
            print(f"Navigating to meeting: {meet_url} (Attempt {retries+1}/{max_retries})")
            await page.goto(meet_url, wait_until='networkidle')
            await page.wait_for_timeout(2000)
            # Check for block page immediately after navigation
            if await page.query_selector(blocked_selector):
                print("Blocked: You can't join this video call. Rejoining...")
                retries += 1
                await page.wait_for_timeout(2000)
                continue
            # Close mic muted tooltip if present
            try:
                mic_tooltip_close = await page.query_selector('div[role="tooltip"] button[aria-label="Dismiss"]')
                if mic_tooltip_close:
                    print("Mic muted tooltip detected. Closing...")
                    await mic_tooltip_close.click()
                    await page.wait_for_timeout(500)
            except Exception as e:
                print(f"Error closing mic muted tooltip: {e}")
            # Automatically click 'Got it' if present
            try:
                got_it_button = await page.query_selector('button:has-text("Got it")')
                if got_it_button:
                    print("'Got it' button detected. Clicking...")
                    await got_it_button.click()
                    await page.wait_for_timeout(500)
            except Exception as e:
                print(f"Error clicking 'Got it': {e}")
            # Wait for the name input field and fill it as soon as it appears (up to 30 seconds)
            try:
                name_input = await page.wait_for_selector('input[type="text"][aria-label][name]', timeout=30000)
                if name_input:
                    print("Name input detected. Filling with 'Muhammad'...")
                    await name_input.fill("Muhammad")
                    await page.wait_for_timeout(500)
            except Exception:
                pass  # Input field did not appear in 30 seconds, continue as normal
            # Try to click 'Ask to join' as soon as it is enabled
            try:
                ask_to_join_button = await page.wait_for_selector('button:has-text("Ask to join"):not([disabled])', timeout=30000)
                if ask_to_join_button:
                    print("'Ask to join' button detected and enabled. Clicking...")
                    await ask_to_join_button.click()
                    print("✓ Successfully clicked 'Ask to join'. Waiting to be admitted...")
                    # Wait for host to admit, only rejoin if explicitly rejected or after timeout
                    admitted = False
                    admit_timeout = 600  # seconds (10 minutes)
                    admit_start = time.time()
                    while time.time() - admit_start < admit_timeout:
                        # If admitted, break
                        if await page.query_selector('button[aria-label*="Show everyone"]'):
                            print("✓ Admitted to the meeting!")
                            admitted = True
                            break
                        # If explicitly rejected, break and rejoin
                        if await page.query_selector(blocked_selector):
                            print("Not admitted. Will rejoin.")
                            retries += 1
                            await page.wait_for_timeout(2000)
                            break
                        print("Still waiting to be admitted...")
                        await asyncio.sleep(5)
                    if admitted:
                        break
                    if retries >= max_retries:
                        print("Max retries reached. Exiting.")
                        await browser.close()
                        return False
                    continue  # Only rejoin if not admitted or explicitly rejected
            except Exception as e:
                print(f"Error clicking 'Ask to join': {e}")
            # In the waiting loop after 'Ask to join', add block detection
            admitted = False
            admit_timeout = 600  # seconds (10 minutes)
            admit_start = time.time()
            while time.time() - admit_start < admit_timeout:
                # Check for block page in waiting loop
                if await page.query_selector(blocked_selector):
                    print("Blocked: You can't join this video call. Rejoining...")
                    retries += 1
                    await page.wait_for_timeout(2000)
                    break  # break out of waiting loop and rejoin
                # Check for admitted UI
                if await page.query_selector('button[aria-label*="Show everyone"]'):
                    print("✓ Admitted to the meeting!")
                    admitted = True
                    break
                # Check for rejection or error
                if await page.query_selector('text="You can\'t join this meeting"'):
                    print("❌ Not admitted: You can't join this meeting.")
                    break
                if await page.query_selector('text="No one else is here"'):
                    print("❌ Not admitted: No one else is here.")
                    break
                # Still waiting
                print("Still waiting to be admitted...")
                await asyncio.sleep(5)
            if admitted:
                break
            if retries >= max_retries:
                print("Max retries reached. Exiting.")
                await browser.close()
                return False
        if retries >= max_retries:
            print("Max retries reached. Exiting.")
            await browser.close()
            return False
        await page.wait_for_timeout(3000)
        print("Successfully initiated join process!")
        print("Bot is now active with mic/camera off.")
        print("Starting continuous audio recording and transcription...")
        
        # Continuous audio recording and transcription
        start_time = time.time()
        meeting_duration = 3600  # 1 hour
        
        try:
            from audio_record import record_vbcable_audio
            from audio_transcribe import transcribe_audio_numpy, append_transcript
            
            while time.time() - start_time < meeting_duration:
                try:
                    print("Recording 5 seconds of audio...")
                    audio = record_vbcable_audio(duration=5)
                    print("Transcribing audio segment...")
                    text = transcribe_audio_numpy(audio)
                    if text.strip():  # Only append if there's actual text
                        print(f"Transcription: {text}")
                        append_transcript(text)
                    else:
                        print("No speech detected in this segment.")
                except Exception as e:
                    print(f"Error during audio recording/transcription: {e}")
                
                # Wait a bit before next recording
                await asyncio.sleep(1)
                
        except Exception as e:
            print(f"Error during continuous transcription: {e}")
        
        print("Meeting recording completed. Transcript saved to transcript.txt")
        await browser.close()
        return True

if __name__ == "__main__":
    if len(sys.argv) > 1:
        meet_url = sys.argv[1]
        print(f"[DEBUG] Joining meeting as real user with persistent session: {meet_url}")
        asyncio.run(join_meet(meet_url))
    else:
        meet_url = GOOGLE_MEET_URL
        print(f"[DEBUG] No meeting URL provided. Using default.")
        asyncio.run(join_meet(meet_url)) 