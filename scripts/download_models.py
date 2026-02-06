import os
from huggingface_hub import snapshot_download

# Defined cache location (relative to this script's root parent)
# We match the path expected by cleaner.py for Offline Mode
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE_DIR = os.path.join(PROJECT_ROOT, "downloads", "models", "huggingface")

print(f"🚀 Starting Download to: {CACHE_DIR}")
print("Model: diffusers/stable-diffusion-xl-1.0-inpainting-0.1")
print("This may take a while (10GB+)...")

try:
    # 1. SDXL Inpainting (Now enabled on $WORK storage)
    print("--- Downloading SDXL Inpainting ---")
    snapshot_download(
        repo_id="diffusers/stable-diffusion-xl-1.0-inpainting-0.1",
        local_dir=os.path.join(CACHE_DIR, "stable-diffusion-xl-1.0-inpainting-0.1"),
        local_dir_use_symlinks=False,
        resume_download=True
    )
    
    # 2. Grounding DINO (Detection)
    print("--- Downloading Grounding DINO ---")
    snapshot_download(
        repo_id="IDEA-Research/grounding-dino-base",
        local_dir=os.path.join(CACHE_DIR, "grounding-dino-base"),
        local_dir_use_symlinks=False,
        resume_download=True
    )
    
    # 3. SAM (Segment Anything)
    print("--- Downloading SAM (Segment Anything) ---")
    snapshot_download(
        repo_id="facebook/sam-vit-huge",
        local_dir=os.path.join(CACHE_DIR, "sam-vit-huge"),
        local_dir_use_symlinks=False,
        resume_download=True
    )

    # 4. EasyOCR Models
    print("--- Downloading EasyOCR Models ---")
    import easyocr
    EASYOCR_DIR = os.path.join(PROJECT_ROOT, "downloads", "models", "easyocr")
    os.makedirs(EASYOCR_DIR, exist_ok=True)
    # Initialize reader to trigger download
    # We include languages used in cleaner.py: 'it', 'en', 'de', 'fr', 'es'
    reader = easyocr.Reader(['it', 'en', 'de', 'fr', 'es'], model_storage_directory=EASYOCR_DIR, download_enabled=True)
    print("    ✅ EasyOCR models downloaded.")

    print("✅ Download Complete! You can now submit your SLURM job.")
except Exception as e:
    print(f"❌ Download Failed: {e}")
