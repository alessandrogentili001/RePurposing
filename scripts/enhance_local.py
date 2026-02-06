import os
import sys
import pandas as pd
import glob

# Add src to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.enhancer import ContentEnhancer

def enhance_local_results():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    results_dir = os.path.join(base_dir, "output")
    downloads_dir = os.path.join(base_dir, "downloads")
    
    print(f"🚀 Starting Local Enhancement on: {results_dir}")
    
    enhancer = ContentEnhancer()
    if not enhancer.client:
        print("❌ OpenAI Client not initialized. Check .env file.")
        return

    # Iterate over every result folder
    subfolders = [f.path for f in os.scandir(results_dir) if f.is_dir()]
    
    for folder in subfolders:
        shortcode = os.path.basename(folder)
        csv_path = os.path.join(folder, "canva_data.csv")
        
        if not os.path.exists(csv_path):
            continue
            
        print(f"\n📂 Processing: {shortcode}")
        
        # Find Context File
        # Logic: Look in downloads/temp_dl/shortcode OR downloads/shortcode
        context_path = None
        possible_paths = [
            os.path.join(downloads_dir, shortcode)
        ]
        
        post_context = ""
        for p in possible_paths:
            txt_files = glob.glob(os.path.join(p, "*.txt"))
            if txt_files:
                context_path = txt_files[0]
                break
        
        if context_path:
             try:
                 post_context = open(context_path, "r", encoding="utf-8").read()
                 print(f"    📝 Context loaded: {os.path.basename(context_path)}")
             except:
                 pass
        else:
             print("    ⚠️ No context file found.")

        # Read CSV
        try:
            df = pd.read_csv(csv_path)
            
            new_rows = []
            changed = False
            
            for index, row in df.iterrows():
                # Reconstruct raw text
                t = str(row.get("Title", ""))
                s = str(row.get("Subtitle", ""))
                raw_text_combined = f"{t} {s}".strip()
                
                if not raw_text_combined or raw_text_combined == "nan":
                    new_rows.append(row)
                    continue
                
                # Enhance
                print(f"    ✨ Enhancing Slide {index+1}...")
                # We split by space to simulate 'lines' roughly, or just pass list
                res = enhancer.enhance_text([raw_text_combined], post_context) # enhance_text expects list of strings
                
                row["Title"] = res["Title"]
                row["Subtitle"] = res["Subtitle"]
                new_rows.append(row)
                changed = True
            
            if changed:
                pd.DataFrame(new_rows).to_csv(csv_path, index=False)
                print(f"    ✅ Updated CSV: {csv_path}")
                
        except Exception as e:
            print(f"    ❌ Failed to process CSV: {e}")

if __name__ == "__main__":
    enhance_local_results()
