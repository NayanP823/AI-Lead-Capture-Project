import unittest
from src.ai_extractor import parse_lead_info

class TestAIExtractor(unittest.TestCase):
    def test_parse_lead_info_text(self):
        sample_text = \"\"\"
        Hello, I am Nayan from Orbosis.
        My phone number is +919876543210 and my email is nayan@orbosis.com.
        I am looking for an AI Lead Capture System.
        \"\"\"
        
        result = parse_lead_info(sample_text)
        
        self.assertEqual(result["phone"], "+919876543210")
        self.assertEqual(result["email"], "nayan@orbosis.com")
        self.assertEqual(result["name"], "Nayan")  # Assuming Spacy detects this, otherwise it might be empty
        self.assertEqual(result["company"], "Orbosis") # Assuming Spacy detects this
        self.assertIn("AI Lead Capture System", result["requirement"])

if __name__ == '__main__':
    unittest.main()
