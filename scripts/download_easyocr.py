
import easyocr
import os

print("🚀 Downloading EasyOCR models...")
# Initialize reader to trigger download
# This downloads into ~/.EasyOCR/model by default
reader = easyocr.Reader(['it', 'en', 'de', 'fr', 'es'], download_enabled=True)
print("✅ EasyOCR models downloaded!")
