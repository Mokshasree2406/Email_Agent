import os
import requests
import json

class GoogleLLM:
    def __init__(self, model="gemini-2.5-flash", api_key=None):
        self.api_key = api_key if api_key else "AIzaSyDa8ynsZgDWmE4jiaAl16K1qGJNIBp5qhw"

        if not self.api_key:
            raise RuntimeError("GOOGLE_API_KEY not set")

        self.model = model
        self.endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"

    def generate(self, prompt: str, max_tokens: int = 512) -> str:
        headers = {"Content-Type": "application/json", "x-goog-api-key": self.api_key}
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"maxOutputTokens": int(max_tokens), "temperature": 0.3},
        }

        try:
            r = requests.post(self.endpoint, headers=headers, json=payload, timeout=60)
            r.raise_for_status()
            data = r.json()
            parts = data["candidates"][0]["content"]["parts"]
            return "".join(p.get("text", "") for p in parts).strip()
        except Exception as e:
            # Fallback error handling
            if 'r' in locals() and r.status_code != 200:
                return f"Error {r.status_code}: {r.text}"
            return f"Error calling Google API: {str(e)}"


CURRENT_API_KEY = "AIzaSyDa8ynsZgDWmE4jiaAl16K1qGJNIBp5qhw"


def configure_genai(api_key):
    global CURRENT_API_KEY
    if api_key and len(api_key.strip()) > 0:
        CURRENT_API_KEY = api_key

def get_gemini_response(prompt_type, user_instruction, email_content):

    hidden_template = ""

    if prompt_type == "Summary":
        hidden_template = f"""
        System Role: You are an executive email assistant.
        Task: {user_instruction}
        Context:
        {email_content}

        Output Requirements:
        1. Provide a concise summary in exactly 2-3 lines.
        2. Leave one empty line.
        3. Extract action keywords/entities into a strict JSON format at the bottom.

        Expected Output Format:
        [Summary text here]

        {{ "critical": [], "important": [], "normal": [] }}
        """

    elif prompt_type == "Categorize":
        hidden_template = f"""
        System Role: You are an email classifier.
        Task: {user_instruction}
        Context:
        {email_content}

        Strictly analyze the urgency and sentiment.
        Output ONLY one word from this list: [Critical, Important, Normal].
        Do not add punctuation or explanation.
        """

    elif prompt_type == "Reply":
        hidden_template = f"""
        System Role: You are a professional communication assistant.
        Task: {user_instruction}
        Context (Email being replied to):
        {email_content}

        Draft a polite, professional response. 
        Do not include subject lines or placeholders like [Your Name], just the body text.
        """

    else:
        hidden_template = f"""
        System Role: Helpful Email Assistant.
        User Instruction: {user_instruction}
        Context:
        {email_content}

        Provide a helpful response based on the instruction.
        """

    try:
        llm = GoogleLLM(api_key=CURRENT_API_KEY)
        response_text = llm.generate(hidden_template, max_tokens=2048)
        return response_text

    except Exception as e:
        return f"System Error: {str(e)}"