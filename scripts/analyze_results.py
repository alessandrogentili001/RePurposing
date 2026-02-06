import os
import cv2
import numpy as np
import sys

def analyze_results(base_dir):
    print(f"--- 🔍 Analyzing Results in {base_dir} ---")
    
    if not os.path.exists(base_dir):
        print("❌ Directory not found.")
        return

    for root, dirs, files in os.walk(base_dir):
        # Sort files for readability
        files.sort()
        
        # Group by slide index
        slide_stats = {}
        
        for f in files:
            if not f.endswith(".png"): continue
            
            # Parse filename: debug_mask_TYPE_INDEX.png
            parts = f.replace(".png", "").split("_")
            if "mask" not in parts: continue
            
            try:
                # debug, mask, TYPE, index
                # e.g. debug_mask_static_01.png -> type=static, idx=01
                mask_type = parts[2]
                idx = parts[-1]
                
                if idx not in slide_stats: slide_stats[idx] = {}
                
                path = os.path.join(root, f)
                img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
                
                if img is None:
                    slide_stats[idx][mask_type] = "Error"
                else:
                    non_zero = cv2.countNonZero(img)
                    total = img.size
                    pct = (non_zero / total) * 100
                    slide_stats[idx][mask_type] = f"{pct:.2f}%"
                    
            except Exception as e:
                continue
                
        if slide_stats:
            print(f"\n📁 Session: {os.path.basename(root)}")
            print(f"{'Slide':<6} | {'Static':<10} | {'Text':<10} | {'Objects':<10} | {'Overall':<10}")
            print("-" * 55)
            
            for idx in sorted(slide_stats.keys()):
                s = slide_stats[idx]
                static = s.get("static", "N/A")
                text = s.get("text", "N/A")
                obj = s.get("objects", "N/A")
                overall = s.get("overall", "N/A")
                print(f"{idx:<6} | {static:<10} | {text:<10} | {obj:<10} | {overall:<10}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        analyze_results(sys.argv[1])
    else:
        # Default path
        base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output")
        analyze_results(base)
