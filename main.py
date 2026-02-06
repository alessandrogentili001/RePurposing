import os
import argparse
import sys
import pandas as pd
import cv2
import shutil
from src.ingestion import download_post
from src.ingestion import download_post
from src.enhancer import ContentEnhancer
# from src.cleaner import ImageCleaner # Moved to lazy import

def get_shortcode(url):
    try:
        # Strip query params first
        url_clean = url.split("?")[0]
        if "/p/" in url_clean:
            parts = url_clean.split("/p/")[1].split("/")
            return parts[0] if parts[0] else parts[1]
        elif "/reel/" in url_clean:
            parts = url_clean.split("/reel/")[1].split("/")
            return parts[0] if parts[0] else parts[1]
        else:
            return "unknown_post"
    except:
        return "unknown_post"

def process_batch(cleaner, image_paths, output_dir):
    """
    Processes a batch of images using the cleaner and saves results.
    """
    csv_data = []
    print("--- Step 3: High-Fidelity Cleaning ---")
    
    # Pre-compute static mask for the batch (Step 2 of Pipeline)
    try:
        static_mask = cleaner.compute_static_mask(image_paths)
    except AttributeError:
        # Fallback if method missing (shouldn't happen)
        static_mask = None

    if static_mask is not None:
         # Save the master static mask for reference (optional, or per slide)
         # We'll save per slide as returned by clean_image (cropped)
         print("    ✅ Static Pattern Mask computed.")
    else:
         print("    ℹ️ No static mask computed (or single image).")

    # Init Enhancer
    enhancer = None
    try:
        enhancer = ContentEnhancer()
        if not enhancer.client:
            print("    ⚠️ OpenAI Client not available. Skipping Enhancement (Raw OCR fallback).")
            enhancer = None
    except Exception as e:
        print(f"    ⚠️ Enhancer detection failed: {e}")
    
    # Try to find Post Context (.txt file)
    post_context = ""
    if image_paths:
        base_dir = os.path.dirname(image_paths[0])
        import glob
        txt_files = glob.glob(os.path.join(base_dir, "*.txt"))
        if txt_files:
            try:
                post_context = open(txt_files[0], "r", encoding="utf-8").read()
                print(f"    📝 Found Post Context: {os.path.basename(txt_files[0])}")
            except Exception as e:
                print(f"    ⚠️ Could not read context: {e}")

    for i, image_path in enumerate(image_paths):
        filename = os.path.basename(image_path)
        print(f"Processing [{i+1}/{len(image_paths)}]: {filename}")
        
        try:
            # Clean (Pass static_mask)
            cleaned_img, text_blocks, debug_mask_objects, debug_mask_text, debug_mask_static, debug_mask_overall = cleaner.clean_image(image_path, static_mask=static_mask)
            
            # Save: naming Slide_01.png
            slide_num = f"Slide_{str(i+1).zfill(2)}.png"
            save_path = os.path.join(output_dir, slide_num)
            cv2.imwrite(save_path, cleaned_img)
            
            # --- DEBUG MASKS DISABLED ---
            # mask_text_name = f"debug_mask_text_{str(i+1).zfill(2)}.png"
            # cv2.imwrite(os.path.join(output_dir, mask_text_name), debug_mask_text)
            # mask_static_name = f"debug_mask_static_{str(i+1).zfill(2)}.png"
            # cv2.imwrite(os.path.join(output_dir, mask_static_name), debug_mask_static)
            # mask_obj_name = f"debug_mask_objects_{str(i+1).zfill(2)}.png"
            # cv2.imwrite(os.path.join(output_dir, mask_obj_name), debug_mask_objects)
            # mask_overall_name = f"debug_mask_overall_{str(i+1).zfill(2)}.png"
            # cv2.imwrite(os.path.join(output_dir, mask_overall_name), debug_mask_overall)
            
            # Text Processing
            # Sort blocks by Y
            sorted_blocks = sorted(text_blocks, key=lambda x: x['bbox'][0][1])
            raw_lines = [b['text'] for b in sorted_blocks]
            
            if enhancer:
                # Use Enhancer with Context
                enhanced = enhancer.enhance_text(raw_lines, post_context)
                title = enhanced.get("Title", "")
                subtitle = enhanced.get("Subtitle", "")
            else:
                # Fallback: Join all text
                raw_text = " ".join(raw_lines)
                raw_text = " ".join(raw_text.split())
                if len(raw_text) > 30:
                    title = raw_text[:30]
                    subtitle = raw_text[30:]
                else:
                    title = raw_text
                    subtitle = ""
                
            entry = {
                "Background_Image": slide_num,
                "Title": title,
                "Subtitle": subtitle
            }
            csv_data.append(entry)
            print(f"  ✅ Saved {slide_num}")
            
        except Exception as e:
            print(f"❌ Error processing {filename}: {e}")
            import traceback
            traceback.print_exc()

    # Step 4: CSV
    print("--- Step 4: Finalizing Artifacts ---")
    CSV_PATH = os.path.join(output_dir, "canva_data.csv")
    
    if csv_data:
        df = pd.DataFrame(csv_data)
        # Ensure column order
        df = df[["Background_Image", "Title", "Subtitle"]]
        df.to_csv(CSV_PATH, index=False)
        print(f"✅ Saved data to {CSV_PATH}")
    
    print(f"\n🎉 Mission Complete! \nFolder: {output_dir}")

def run_task(url=None, local_dir=None, download_only=False, cleaner=None):
    """
    Runs the pipeline for a single URL or local directory.
    """
    # Base Paths
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    DOWNLOADS_DIR = os.path.join(BASE_DIR, "downloads")
    
    # Determine Shortcode and Output Dir
    if url:
        shortcode = get_shortcode(url)
    elif local_dir:
        shortcode = os.path.basename(os.path.normpath(local_dir))
    else:
        shortcode = "unknown_task"

    OUTPUT_ROOT = os.path.join(BASE_DIR, "final_clean_assets")
    POST_DIR = os.path.join(OUTPUT_ROOT, shortcode) # Group by post inside final assets
    
    # Ensure directories exist
    os.makedirs(DOWNLOADS_DIR, exist_ok=True)
    os.makedirs(POST_DIR, exist_ok=True)
    
    # Step 1: Ingestion (Download or Local Load)
    image_paths = []
    
    if local_dir:
        print(f"--- Offline Mode: Loading from {local_dir} ---")
        import glob
        for ext in ['*.jpg', '*.jpeg', '*.png', '*.webp']:
            image_paths.extend(glob.glob(os.path.join(local_dir, ext)))
        image_paths = sorted(image_paths)
        if not image_paths:
             print(f"❌ No images found in {local_dir}")
             return
        print(f"✅ Found {len(image_paths)} images.")

    elif url:
        # Check if already downloaded (for Offline HPC usage)
        if shortcode != "unknown_task" and shortcode != "unknown_post":
            # Instaloader saves to downloads/shortcode/ or downloads/username/
            # Here inside download_post we use `temp_dl` or target.
            
            # Wait, download_post downloads to DOWNLOADS_DIR/temp_dl usually?
            # Let's check where download_post puts things. 
            pass

        print(f"\n🚀 Starting Task for: {url} (Shortcode: {shortcode})")
        
        # Check if already present in downloads/shortcode or downloads/temp_dl/shortcode
        path_variants = [
            os.path.join(DOWNLOADS_DIR, shortcode)
        ]
        
        found_images = False
        for p in path_variants:
            if os.path.exists(p) and os.listdir(p):
                 import glob
                 found_files = []
                 for ext in ['*.jpg', '*.jpeg', '*.png', '*.webp']:
                    found_files.extend(glob.glob(os.path.join(p, ext)))
                 
                 if found_files:
                     print(f"ℹ️ Found existing data in {p}. Skipping download (Offline Mode Support).")
                     image_paths = sorted(found_files)
                     found_images = True
                     break
        
        if not found_images:
            print("--- Step 1: Ingestion ---")
            image_paths = download_post(url, DOWNLOADS_DIR)
        
        if download_only:
            print(f"✅ Download complete/verified. Images in: {DOWNLOADS_DIR}")
            return

    # Fallback / Error Handling for Download
    if not image_paths:
        # Might have failed or just returned empty
        print("❌ Download failed or no images found.")
        return
    
    print(f"📂 Output will be in: {POST_DIR}")

    # Step 2: Initialize Systems
    if not cleaner and not download_only:
        print("--- Step 2: Initializing SDXL Cleaner (Lazy Init) ---")
        from src.cleaner import ImageCleaner
        cleaner = ImageCleaner()

    if not download_only and cleaner:
        # Step 3: Process
        process_batch(cleaner, image_paths, POST_DIR)
    else:
        print("Skipping processing (Cleaner not present or download only)")

def main():
    parser = argparse.ArgumentParser(description="Hybrid Canva-Automation Pipeline")
    parser.add_argument("url", nargs="?", help="Instagram Post URL")
    parser.add_argument("--user", help="Instagram Username (Optional)", default=None)
    parser.add_argument("--download-only", action="store_true", help="Only download images and exit")
    parser.add_argument("--local-dir", help="Path to local directory containing images (Offline Mode)")
    args = parser.parse_args()

    # Shared Cleaner Initialization
    cleaner = None
    if not args.download_only:
        try:
             print("--- Pre-Initializing AI Models ---")
             from src.cleaner import ImageCleaner
             cleaner = ImageCleaner()
        except Exception as e:
             print(f"Warning: Failed to init cleaner: {e}")

    # Dispatch logic
    if args.url:
        run_task(url=args.url, download_only=args.download_only, cleaner=cleaner)
    elif args.local_dir:
        run_task(local_dir=args.local_dir, download_only=args.download_only, cleaner=cleaner)
    else:
        # Default behavior: Process the two specific URLs provided
        TARGET_URLS = [
            "https://www.instagram.com/p/DS24RJGDM0J/?img_index=10",
            "https://www.instagram.com/p/DTTIDo1DKoM/?img_index=3",
            "https://www.instagram.com/p/DTK4ZScDDby/?img_index=3",
            "https://www.instagram.com/p/DTIFVuGDPVX/?img_index=2"
        ]
        print(f"ℹ️ No arguments provided. Running default pipeline on {len(TARGET_URLS)} URLs.")
        
        for url in TARGET_URLS:
            try:
                run_task(url=url, download_only=args.download_only, cleaner=cleaner)
            except Exception as e:
                print(f"❌ Error in task loop {url}: {e}")

if __name__ == "__main__":
    main()
