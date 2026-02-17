import asyncio
import json
import os
from playwright.async_api import async_playwright
from io import BytesIO
from PIL import Image

class BrowserEnv:
    def __init__(self, headless=False, auth_file="linkedin_auth.json"):
        self.headless = headless
        self.auth_file = auth_file
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None

    async def start(self):
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=self.headless, 
            slow_mo=1000,
            args=["--start-maximized"]
        )
        
        # Load session if exists, otherwise fresh session
        if os.path.exists(self.auth_file):
            print(f"🍪 Loading session from {self.auth_file}")
            self.context = await self.browser.new_context(storage_state=self.auth_file, viewport={"width": 1280, "height": 720})
        else:
            print("⚠️ No session file found. Starting fresh.")
            self.context = await self.browser.new_context(viewport={"width": 1280, "height": 720})
            
        self.page = await self.context.new_page()

    async def stop(self):
        await self.context.close()
        await self.browser.close()
        await self.playwright.stop()

    async def goto(self, url):
        print(f"🚀 Navigating to job...")
        await self.page.goto(url)
        await self.page.wait_for_load_state("domcontentloaded")

    async def get_state(self):
        # 1. Screenshot
        screenshot_bytes = await self.page.screenshot(format="png")
        image = Image.open(BytesIO(screenshot_bytes))

        # 2. DOM Extraction (0-1000 coordinates)
        dom_js = """
        (() => {
            let elements = [];
            const items = document.querySelectorAll('button, a, input, select, textarea, [role="button"], label');
            items.forEach(el => {
                const rect = el.getBoundingClientRect();
                const style = window.getComputedStyle(el);
                if (rect.width > 0 && rect.height > 0 && style.visibility !== 'hidden' && style.display !== 'none') {
                    
                    let selector = el.tagName.toLowerCase();
                    if (el.id) selector += `#${el.id}`;
                    else if (el.getAttribute('aria-label')) selector += `[aria-label="${el.getAttribute('aria-label')}"]`;
                    else if (el.innerText.trim().length > 0 && el.innerText.trim().length < 30) selector = `text="${el.innerText.trim()}"`;
                    else if (el.className) selector += `.${el.className.split(' ')[0]}`;

                    elements.push({
                        tag: el.tagName.toLowerCase(),
                        text: el.innerText.slice(0, 50).trim() || el.getAttribute('placeholder') || "",
                        selector: selector,
                        bbox: [
                            Math.round((rect.top / window.innerHeight) * 1000),
                            Math.round((rect.left / window.innerWidth) * 1000),
                            Math.round((rect.bottom / window.innerHeight) * 1000),
                            Math.round((rect.right / window.innerWidth) * 1000)
                        ]
                    });
                }
            });
            return elements;
        })();
        """
        dom = await self.page.evaluate(dom_js)
        return image, dom

    # --- ACTIONS ---
    async def click(self, selector):
        try:
            await self.page.click(selector, timeout=3000)
            return True, "Clicked"
        except: return False, "Failed to click"

    async def type_text(self, selector, text):
        try:
            await self.page.fill(selector, text, timeout=3000)
            return True, f"Typed {text}"
        except: return False, "Failed to type"
    
    async def upload_file(self, selector, file_path):
        try:
            # LinkedIn specific: sometimes file inputs are hidden
            await self.page.set_input_files(selector, file_path)
            return True, f"Uploaded {file_path}"
        except Exception as e:
            return False, f"Upload error: {e}"