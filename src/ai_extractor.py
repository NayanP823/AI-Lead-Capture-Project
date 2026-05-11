import re
import spacy
from typing import Dict
import pytesseract
from PIL import Image
import io
import os
import json

# Optional: Load SpaCy NLP model. Falls back to Regex if missing.
try:
    nlp = spacy.load("en_core_web_sm")
except Exception:
    nlp = None

def extract_from_image(image_bytes: bytes) -> str:
    """Uses PyTesseract OCR to extract text from image bytes."""
    try:
        image = Image.open(io.BytesIO(image_bytes))
        text = pytesseract.image_to_string(image)
        return text
    except Exception as e:
        print(f"Error in OCR Processing: {e}")
        return ""

def _llm_extract(text: str) -> Dict[str, str]:
    """Uses Gemini to extract fields perfectly if GEMINI_API_KEY is available."""
    try:
        from google import genai
        from google.genai import types
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            print("GEMINI_API_KEY not found in environment.")
            return None
        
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
        
        raw_text = response.text.strip()
        if raw_text.startswith("```json"):
            raw_text = raw_text.replace("```json", "").replace("```", "").strip()
            
        data = json.loads(raw_text)
        return {
            "name": str(data.get("name", "")).strip(),
            "phone": str(data.get("phone", "")).strip(),
            "email": str(data.get("email", "")).strip(),
            "company": str(data.get("company", "")).strip(),
            "requirement": str(data.get("requirement", "")).strip()
        }
    except ImportError:
        print("google-genai package not installed.")
        return None
    except Exception as e:
        print(f"LLM Extraction failed: {e}")
        return None

def parse_lead_info(text: str) -> Dict[str, str]:
    """
    Parses unstructured text and extracts [Name, Phone, Email, Company, Requirement].
    Attempts LLM extraction first for 100% accuracy, falls back to Regex/NLP.
    """
    llm_result = _llm_extract(text)
    if llm_result:
        print("Successfully extracted data using Gemini LLM.")
        return llm_result

    print("Falling back to Regex/NLP extraction...")
    # 1. Phone extraction
    phone_pattern = r'\+?\d{1,3}[-.\s]?\(?\d{1,4}?\)?[-.\s]?\d{1,4}[-.\s]?\d{1,9}'
    phones = re.findall(phone_pattern, text)
    phone = phones[0] if phones else ""
    
    # 2. Email extraction
    email_pattern = r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'
    emails = re.findall(email_pattern, text)
    email = emails[0] if emails else ""
    
    name = ""
    company = ""
    
    # 3. Name and Company via NLP
    if nlp is not None:
        doc = nlp(text)
        for ent in doc.ents:
            if ent.label_ == "PERSON" and not name:
                name = ent.text
            elif ent.label_ == "ORG" and not company:
                company = ent.text
                
    # If Spacy missed the company, try to find "at [Company]"
    if not company:
        company_match = re.search(r'work at\s+([A-Za-z0-9\s]+)[.,]', text, re.IGNORECASE)
        if company_match:
            company = company_match.group(1).strip()
            
    # If Spacy missed the name, try to find "name is [Name]"
    if not name:
        name_match = re.search(r'name is\s+([A-Za-z]+)', text, re.IGNORECASE)
        if name_match:
            name = name_match.group(1).strip()
                
    # 4. Fallback heuristics and requirement parsing
    # Instead of aggressively replacing strings and ruining the sentence,
    # let's just keep the original text as the "requirement" or a cleaned up version.
    requirement = text.replace('\n', ' ').strip()
    
    return {
        "name": name.strip(),
        "phone": phone.strip(),
        "email": email.strip(),
        "company": company.strip(),
        "requirement": requirement.strip()
    }
