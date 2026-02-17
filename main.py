import asyncio
from browser_env import BrowserEnv
from aegis_brain import AegisBrain
from job_scrapper import find_easy_apply_jobs

# CONFIG
MODEL_PATH = "aegis_grand_vision_v1"
PROFILE_PATH = "user_profile.json"

async def run_application_loop(env, brain, job_url):
    print(f"\n💼 Processing Job: {job_url}")
    await env.goto(job_url)
    
    history = []
    for step in range(8): # Max 8 steps per job to prevent loops
        image, dom = await env.get_state()
        
        thought = brain.think(image, dom, history)
        print(f"🤖 Thought: {thought}")
        
        action = brain.parse_action(thought)
        if not action:
            print("⚠️ No action. Checking next step...")
            continue
            
        tool = action.get("tool") or action.get("name")
        args = action.get("args", {})
        print(f"⚡ Action: {tool}({args})")
        
        if tool == "click":
            await env.click(args['selector'])
        elif tool == "type":
            await env.type_text(args['selector'], args['text'])
        elif tool == "upload_file":
            await env.upload_file(args['selector'], args['file_path'])
            
        history.append(f"Step {step}: {tool}")
        await asyncio.sleep(3) # Wait for UI animation
        
        if "Submit application" in thought or "Application sent" in thought:
            print("✅ APPLICATION SUBMITTED!")
            return True

    return False

async def main():
    # 1. Setup
    brain = AegisBrain(MODEL_PATH, PROFILE_PATH)
    env = BrowserEnv(headless=False) # Watch it work
    await env.start()
    
    # 2. Get Jobs
    jobs = find_easy_apply_jobs("Software Engineer", "Remote", limit=3)
    
    # 3. Apply Loop
    for job_url in jobs:
        try:
            await run_application_loop(env, brain, job_url)
        except Exception as e:
            print(f"❌ Failed job {job_url}: {e}")
            
    await env.stop()

if __name__ == "__main__":
    asyncio.run(main())