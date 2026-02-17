import json
import requests
import re
from unsloth import FastVisionModel
from PIL import Image

class AegisBrain:
    def __init__(self, model_path, profile_path):
        print(f"🧠 Loading Aegis (Brain)...")
        self.model, self.tokenizer = FastVisionModel.from_pretrained(model_path, load_in_4bit=True)
        FastVisionModel.for_inference(self.model)
        
        # Load User Profile
        with open(profile_path, "r") as f:
            self.user_data = json.load(f)
        self.cheat_sheet = json.dumps(self.user_data, indent=2)

        self.system_prompt = f"""You are CareerFlow AI. Your goal is to apply for the job on screen.

[USER PROFILE - USE THIS DATA]
{self.cheat_sheet}

[INSTRUCTIONS]
1. If you see 'Easy Apply', click it.
2. Fill forms using the USER PROFILE data above.
3. If asked for a resume, use the 'upload_file' tool with the path in 'files.resume_path'.
4. If a field is not in the profile, answer 'No' or '0' or skip.
5. Click 'Next', 'Review', or 'Submit' to progress.

Tools: [
  {{"name": "click", "args": {{"selector": "string"}}}},
  {{"name": "type", "args": {{"selector": "string", "text": "string"}}}},
  {{"name": "upload_file", "args": {{"selector": "string", "file_path": "string"}}}}
]"""

    def think(self, image, dom, history):
        url = "https://xxxx.ngrok.io/predict"
        screenshot_bytes = await page.screenshot()
        files = {
            "file": image
        }
        data = {
            "query": "Click the login button",
            "relevant_dom": json.dumps(dom),
            "obs_text": history,
        }
        response = requests.post(url, files=files, data=data)
        print(response.json())

    def parse_action(self, thought):
        try:
            match = re.search(r"Action:\s*(\{.*?\})", thought, re.DOTALL)
            if match: return json.loads(match.group(1).replace("'", '"'))
        except: pass
        return None