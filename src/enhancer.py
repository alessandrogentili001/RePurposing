from openai import OpenAI
import os
import json
from dotenv import load_dotenv

load_dotenv()

class ContentEnhancer:
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            print("⚠️ Warning: OPENAI_API_KEY not found. Enhancer will return raw text.")
            self.client = None
        else:
            self.client = OpenAI(api_key=self.api_key)

    def enhance_text(self, raw_lines, post_context=""):
        """
        Uses OpenAI to extract a catchy Title and a summary Subtitle.
        """
        if not self.client or not raw_lines:
            # Fallback
            title = raw_lines[0] if raw_lines else ""
            subtitle = " ".join(raw_lines[1:]) if len(raw_lines) > 1 else ""
            return {"Title": title, "Subtitle": subtitle}

        prompt = f"""
        Sei un esperto Social Media Editor.
        Il tuo compito è correggere e riadattare il testo estratto da un'immagine (OCR).
        
        CONTESTO (Didascalia del Post):
        "{post_context[:2000]}"
        
        TESTO ESTRATTO (Da Immagine):
        "{' '.join(raw_lines)}"
        
        Istruzioni:
        1. **Lingua**: L'output DEVE essere tassativamente in ITALIANO.
        2. **Correggi Errori**: Correggi typo OCR, parole spezzate o punteggiatura strana.
        3. **Sfrutta il Contesto**: Usa la didascalia per capire il significato, inferire parole mancanti o migliorare il fraseggio, MA dai priorità al testo trovato nell'immagine.
        4. **Titolo**: Crea un Titolo breve, accattivante e che catturi l'attenzione (max 5-7 parole).
        5. **Sottotitolo**: Riassumi o rifinisci il resto del testo in un Sottotitolo coerente e coinvolgente. Elimina il superfluo.
        6. **Formato**: Ritona SOLO un JSON valido.
        
        Struttura Risposta JSON:
        {{
            "Title": "Inserisci Titolo Accattivante Qui",
            "Subtitle": "Inserisci Sottotitolo Rifinito Qui"
        }}
        """

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "Sei un esperto di contenuti social media."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"}
            )
            content = response.choices[0].message.content
            return json.loads(content)
        except Exception as e:
            print(f"OpenAI Error: {e}")
            # Fallback
            return {
                "Title": raw_lines[0] if raw_lines else "", 
                "Subtitle": " ".join(raw_lines[1:]) if len(raw_lines) > 1 else ""
            }
