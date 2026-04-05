import groq
from groq import Groq

class Translator:
    def __init__(self, api_key):
        if not api_key:
            self.client = None
            print("⚠️ Groq API key not provided. Translation will be unavailable.")
        else:
            try:
                self.client = Groq(api_key=api_key)
                print("✅ Groq translator initialized")
            except Exception as e:
                print(f"❌ Failed to initialize Groq: {e}")
                self.client = None
    
    def detect_language(self, text):
        """Detect language of the text using Groq API"""
        if not self.client or not text or not text.strip():
            return "en"
        
        try:
            prompt = f"""Analyze the following text and determine its primary language.
Return ONLY the two-letter ISO 639-1 language code (e.g., 'en' for English, 'hi' for Hindi, 'mr' for Marathi, 'es' for Spanish, etc.).
If you are unsure or the text is too short, return 'en'.

Text to analyze:
{text[:500]}"""  # Use first 500 chars for detection

            chat_completion = self.client.chat.completions.create(
                messages=[
                    {
                        "role": "system",
                        "content": "You are a language detection expert. Respond ONLY with the ISO language code."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                model="llama-3.3-70b-versatile",
                temperature=0.0,  # Zero temperature for deterministic result
                max_tokens=10
            )
            
            detected = chat_completion.choices[0].message.content.strip().lower()
            # Clean up response if LLM adds any extra text
            detected = ''.join(c for c in detected if c.isalpha())[:2]
            
            print(f"🔍 Detected language: {detected}")
            return detected
            
        except Exception as e:
            print(f"❌ Language detection error: {str(e)}")
            return "en"

    def translate_text(self, text, source_lang, target_lang):
        """Translate text using Groq API with updated model"""
        if not self.client:
            return "Translation service not available. Please configure GROQ_API_KEY."
        
        if not text or not text.strip():
            return ""
        
        try:
            # Language mapping
            lang_names = {
                'en': 'English',
                'es': 'Spanish',
                'fr': 'French',
                'de': 'German',
                'it': 'Italian',
                'pt': 'Portuguese',
                'hi': 'Hindi',
                'mr': 'Marathi',
                'zh': 'Chinese (Simplified)',
                'ja': 'Japanese',
                'ko': 'Korean',
                'ar': 'Arabic',
                'ru': 'Russian',
                'auto': 'Auto-detect'
            }
            
            # If auto-detect is requested, first detect the language
            if source_lang == 'auto':
                source_lang = self.detect_language(text)
            
            source_name = lang_names.get(source_lang, source_lang)
            target_name = lang_names.get(target_lang, target_lang)
            
            # Create a more detailed prompt for better translation
            prompt = f"""You are a professional translator.
Translate the following text from {source_name} to {target_name}.
Maintain the original meaning, tone, and formatting.

Text to translate:
{text}

Please provide ONLY the translated text in {target_name}, nothing else."""
            
            # Make API call with updated model
            chat_completion = self.client.chat.completions.create(
                messages=[
                    {
                        "role": "system",
                        "content": f"You are a professional translator. Translate text accurately to {target_name}."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                model="llama-3.3-70b-versatile",  # Updated to current available model
                temperature=0.3,  # Lower temperature for more accurate translation
                max_tokens=2048,
                top_p=1,
                stream=False
            )
            
            translated = chat_completion.choices[0].message.content.strip()
            print(f"✅ Translation successful: {source_name} → {target_name}")
            return translated, source_lang
            
        except groq.APIError as e:
            print(f"❌ Groq API error: {str(e)}")
            return f"Translation failed due to API error: {str(e)}\n\nOriginal text:\n{text}", source_lang
        except Exception as e:
            print(f"❌ Translation error: {str(e)}")
            return f"Translation failed: {str(e)}\n\nOriginal text:\n{text}", source_lang