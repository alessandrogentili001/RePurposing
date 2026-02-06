import os
import sys
from huggingface_hub import snapshot_download

# Define paths
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(PROJECT_ROOT, "downloads", "models", "huggingface")

def setup_local():
    print(f"🚀 Setting up Local Environment in: {PROJECT_ROOT}")
    
    # 1. Ensure directories
    os.makedirs(MODELS_DIR, exist_ok=True)
    
    try:
        # 2. Grounding DINO
        print("\n⬇️  Downloading Grounding DINO (Object Detection)...")
        snapshot_download(
            repo_id="IDEA-Research/grounding-dino-base",
            local_dir=os.path.join(MODELS_DIR, "grounding-dino-base"),
            local_dir_use_symlinks=False
        )
        
        # 3. SAM (Segment Anything)
        print("\n⬇️  Downloading SAM (Segment Anything)...")
        snapshot_download(
            repo_id="facebook/sam-vit-huge",
            local_dir=os.path.join(MODELS_DIR, "sam-vit-huge"),
            local_dir_use_symlinks=False
        )
        
        # 4. EasyOCR
        print("\n⬇️  Downloading EasyOCR models...")
        import easyocr
        EASYOCR_DIR = os.path.join(PROJECT_ROOT, "downloads", "models", "easyocr")
        os.makedirs(EASYOCR_DIR, exist_ok=True)
        # Trigger download
        easyocr.Reader(['it', 'en', 'de', 'fr', 'es'], model_storage_directory=EASYOCR_DIR, download_enabled=True)
        
        # 5. LaMa (handled by library, but we can verify)
        print("\n✅ LaMa model will be downloaded automatically by the library on first run.")

        print("\n🎉 Setup Complete! Models are ready.")
        print(f"   Models stored in: {MODELS_DIR}")
        
    except Exception as e:
        print(f"\n❌ Setup Failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    setup_local()
