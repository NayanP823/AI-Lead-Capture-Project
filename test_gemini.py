import os
from dotenv import load_dotenv
import json

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
print(f"API Key present: {bool(api_key)}")

text = "Hello, my name is Abc and I work at xyz. My email is test@test.com and my phone number is +919021142684. I am looking for a custom AI CRM system website."

try:
    from google import genai
    from google.genai import types
    print("genai imported successfully")
    client = genai.Client(api_key=api_key)
    prompt = f"""
You are an expert lead data extraction AI. Extract the following information from the text below. 
Format the response as a valid JSON object with the exact keys: "name", "phone", "email", "company", "requirement".

- "name": The person's full name.
- "phone": The person's phone number.
- "email": The person's email address.
- "company": The company or organization they work for.
- "requirement": Extract ONLY the specific product, service, or solution they are looking for (e.g. "custom AI CRM system website"). DO NOT copy the entire message. Keep it short and concise.

If a field is not present, use an empty string "".
Text: {text}
"""
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
        ),
    )
    print("Raw response:", response.text)
    data = json.loads(response.text)
    print("Parsed data:", data)
except Exception as e:
    import traceback
    traceback.print_exc()
