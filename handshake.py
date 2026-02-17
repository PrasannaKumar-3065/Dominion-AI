from playwright.sync_api import sync_playwright
import time

def save_linkedin_session():
    with sync_playwright() as p:
        # 1. Launch Browser (Headless=False so you can see it)
        print("🚀 Launching Browser...")
        browser = p.chromium.launch(headless=False) 
        context = browser.new_context()
        page = context.new_page()

        # 2. Go to LinkedIn
        print("🌐 Navigating to LinkedIn Login...")
        page.goto("https://www.linkedin.com/login")

        # 3. THE MANUAL PAUSE
        print("\n" + "="*50)
        print("⚡ ACTION REQUIRED: ")
        print("1. Go to the browser window.")
        print("2. Log in manually (enter email, password, do the puzzle/2FA).")
        print("3. Wait until you see your LinkedIn Feed.")
        print("4. COME BACK HERE AND PRESS 'ENTER' TO SAVE.")
        print("="*50 + "\n")
        
        input("👉 Press ENTER when you are successfully logged in: ")

        # 4. Save the Cookies
        context.storage_state(path="linkedin_auth.json")
        print("\n✅ SUCCESS: Session saved to 'linkedin_auth.json'")
        print("   You can now run the main agent script.")
        
        browser.close()

if __name__ == "__main__":
    save_linkedin_session()