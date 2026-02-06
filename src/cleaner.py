import os
import cv2
import torch
import numpy as np
from PIL import Image
from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection
from transformers import SamModel, SamProcessor
from simple_lama_inpainting import SimpleLama
import easyocr
import gc

class ImageCleaner:
    def __init__(self):
        print("🚀 Initializing SOTA Cleaning Pipeline (LaMa Edition)...")
        
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"    Device: {self.device}")

        # Check for Offline Mode
        self.local_only = os.getenv("TRANSFORMERS_OFFLINE") == "1" or os.getenv("HF_HUB_OFFLINE") == "1"
        self.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.models_dir = os.path.join(self.base_dir, "downloads", "models", "huggingface")

        # 0. Initialize EasyOCR (For CSV Metadata only)
        print("    📝 Loading EasyOCR...")
        try:
            # EasyOCR needs a specific model directory
            easyocr_model_dir = os.path.join(self.base_dir, "downloads", "models", "easyocr")
            os.makedirs(easyocr_model_dir, exist_ok=True)
            self.reader = easyocr.Reader(['it', 'en', 'de', 'fr', 'es'], model_storage_directory=easyocr_model_dir, download_enabled=not self.local_only)
        except Exception as e:
            print(f"    ⚠️ EasyOCR Failed: {e}")
            self.reader = None
            
        # 1. Initialize Grounding DINO
        print("    👀 Loading Grounding DINO...")
        try:
            dino_repo = "IDEA-Research/grounding-dino-base"
            dino_path = os.path.join(self.models_dir, "grounding-dino-base") if self.local_only else dino_repo
            
            # Use local_files_only=True if offline to prevent any connection attempt
            self.dino_processor = AutoProcessor.from_pretrained(dino_path, local_files_only=self.local_only)
            self.dino_model = AutoModelForZeroShotObjectDetection.from_pretrained(dino_path, local_files_only=self.local_only).to(self.device)
        except Exception as e:
            print(f"    ❌ DINO Failed: {e}")
            self.dino_model = None

        # 2. Initialize SAM
        print("    ✂️ Loading SAM (Segment Anything)...")
        try:
            sam_repo = "facebook/sam-vit-huge"
            sam_path = os.path.join(self.models_dir, "sam-vit-huge") if self.local_only else sam_repo
            
            self.sam_processor = SamProcessor.from_pretrained(sam_path, local_files_only=self.local_only)
            self.sam_model = SamModel.from_pretrained(sam_path, local_files_only=self.local_only).to(self.device)
        except Exception as e:
             print(f"    ❌ SAM Failed: {e}")
             self.sam_model = None

        # 3. Initialize LaMa
        print("    🎨 Loading LaMa Inpainting...")
        try:
            self.lama = SimpleLama()
        except Exception as e:
            print(f"    ❌ LaMa Failed: {e}")
            self.lama = None
            
        print("✅ Pipeline Initialized.")

    def detect_features(self, image_pil):
        """Returns (dino_boxes, static_logo_box)."""
        
        # --- STATIC LOGO MASK ---
        W, H = image_pil.size
        logo_w = int(W * 0.25)
        logo_h = int(H * 0.15)
        static_logo_box = [0, 0, logo_w, logo_h] # Manual override
        
        final_boxes = []
        if not self.dino_model: 
            print("    ⚠️ DINO not loaded.")
            return np.array(final_boxes), static_logo_box
        
        # 1. Removal Prompt (Things to Kill)
        # Added: statue, sculpture, head icon, vertical bar, yellow line
        removal_prompt = "logo . watermark . brand symbol . badge . copyright . decorative line . horizontal line . vertical line . icon"
        
        # 2. Safe Prompt (Things to Save)
        # REMOVED 'background image' because it risks masking everything as safe
        safe_prompt = "person . face . man . woman . child . human"
        
        try:
            # --- RUN REMOVAL DETECTION ---
            inputs_rem = self.dino_processor(images=image_pil, text=removal_prompt, return_tensors="pt").to(self.device)
            with torch.no_grad():
                outputs_rem = self.dino_model(**inputs_rem)
            
            target_sizes = torch.tensor([image_pil.size[::-1]])
            results_rem = self.dino_processor.post_process_grounded_object_detection(
                outputs_rem, inputs_rem.input_ids, threshold=0.15, text_threshold=0.15, target_sizes=target_sizes
            )[0]
            removal_boxes = results_rem["boxes"].cpu().numpy()
            
            # --- RUN SAFE DETECTION ---
            inputs_safe = self.dino_processor(images=image_pil, text=safe_prompt, return_tensors="pt").to(self.device)
            with torch.no_grad():
                outputs_safe = self.dino_model(**inputs_safe)
                
            results_safe = self.dino_processor.post_process_grounded_object_detection(
                outputs_safe, inputs_safe.input_ids, threshold=0.25, text_threshold=0.25, target_sizes=target_sizes
            )[0]
            safe_boxes = results_safe["boxes"].cpu().numpy()
            
            print(f"    -> Raw Removal Boxes: {len(removal_boxes)} | Safe Boxes (People/Signs): {len(safe_boxes)}")

            # --- FILTER LOGIC ---
            def get_iou(boxA, boxB):
                # Determine coordinates of intersection rectangle
                xA = max(boxA[0], boxB[0])
                yA = max(boxA[1], boxB[1])
                xB = min(boxA[2], boxB[2])
                yB = min(boxA[3], boxB[3])
                interArea = max(0, xB - xA) * max(0, yB - yA)
                boxAArea = (boxA[2] - boxA[0]) * (boxA[3] - boxA[1])
                return interArea / float(boxAArea + 1e-6) # Percentage of A covered by B

            filtered_boxes = []
            for r_box in removal_boxes:
                is_safe = False
                for s_box in safe_boxes:
                    # If removal box is largely inside a safe box, or overlaps significantly
                    overlap = get_iou(r_box, s_box)
                    if overlap > 0.05: # If 5% of the removal box touches a person -> Unsafe (Conservative)
                         is_safe = True
                         break
                
                if not is_safe:
                    filtered_boxes.append(r_box)

            # Expansion Strategy (Only on Safe boxes)
            for box in filtered_boxes:
                x1, y1, x2, y2 = box
                w = x2 - x1
                h = y2 - y1
                # Expand by 15%
                dx = max(15, w * 0.15)
                dy = max(15, h * 0.15)
                nx1 = max(0, x1 - dx)
                ny1 = max(0, y1 - dy)
                nx2 = min(W, x2 + dx)
                ny2 = min(H, y2 + dy)
                
                final_boxes.append([nx1, ny1, nx2, ny2])
                
        except Exception as e:
             print(f"    ⚠️ DINO Detection failed: {e}")
             
        return np.array(final_boxes), static_logo_box

    def segment_features(self, image_pil, boxes):
        """Returns binary mask using SAM, or RECTANGULAR FALLBACK if SAM fails."""
        final_mask = np.zeros((image_pil.height, image_pil.width), dtype=np.uint8)
        
        if len(boxes) == 0:
             return final_mask

        # 1. Try SAM
        if self.sam_model:
            try: 
                # SAM expects list of lists of boxes
                inputs = self.sam_processor(image_pil, input_boxes=[[boxes.tolist()]], return_tensors="pt").to(self.device)
                
                with torch.no_grad():
                    outputs = self.sam_model(**inputs)
                    
                masks = self.sam_processor.image_processor.post_process_masks(
                    outputs.pred_masks.cpu(),
                    inputs["original_sizes"].cpu(),
                    inputs["reshaped_input_sizes"].cpu()
                )
                
                batch_masks = masks[0] # (num_boxes, 3, H, W)
                for box_idx in range(batch_masks.shape[0]):
                     m = batch_masks[box_idx, 0, :, :].numpy()
                     final_mask[m > 0] = 255
                     
                return final_mask
            except Exception as e:
                print(f"    ⚠️ SAM Failed: {e}. Switching to rectangular mask.")
        
        # 2. Fallback: Draw Rectangles (Manual Masking)
        # Used if SAM is not loaded or crashed.
        print("    ℹ️ Using Rectangular Mask Fallback.")
        for box in boxes:
            x1, y1, x2, y2 = box.astype(int)
            # Ensure coords are within bounds
            x1 = max(0, x1); y1 = max(0, y1)
            x2 = min(image_pil.width, x2); y2 = min(image_pil.height, y2)
            
            # Draw white rectangle
            cv2.rectangle(final_mask, (x1, y1), (x2, y2), (255), -1)
            
        return final_mask

    def compute_static_mask(self, image_paths, initial_threshold=15):
        # Stub for compatibility if main.py calls it, 
        # but the new pipeline relies on per-image detection.
        # Return None to signal "No static mask used"
        return None

    def clean_image(self, image_path, static_mask=None):
        """
        Orchestrates SOTA cleaning:
        1. Detect (DINO)
        2. Segment (SAM)
        3. Inpaint (SDXL)
        """
        if not os.path.exists(image_path): return None
        
        # Load Image
        image_cv = cv2.imread(image_path)
        image_cv = cv2.cvtColor(image_cv, cv2.COLOR_BGR2RGB)
        original_h, original_w = image_cv.shape[:2]
        
        # Resize to 1024 for processing (SDXL likes 1024)
        target_size = (1024, 1024) 
        # Ideally maintain aspect ratio, but SDXL works best at 1024x1024.
        # Let's resize aspect-correct to max 1024?
        # For simplicity, let's just resize to 1024x1024 for now or keep original if close?
        # User requirement: "Iterate through all images". Usually 1080x1080 for Instagram.
        # Let's use PIL resize.
        
        # Resize maintaining aspect ratio to fit within 1024x1024
        # SDXL works best with 1024x1024.
        # We will resize so long edge is 1024, then pad to 1024x1024.
        
        target_size = 1024
        ratio = min(target_size / original_w, target_size / original_h)
        new_w = int(original_w * ratio)
        new_h = int(original_h * ratio)
        
        pil_resized = Image.fromarray(image_cv).resize((new_w, new_h), Image.LANCZOS)
        
        # Create padded image (1024x1024)
        pil_padded = Image.new("RGB", (target_size, target_size), (0, 0, 0))
        # Paste centered
        paste_x = (target_size - new_w) // 2
        paste_y = (target_size - new_h) // 2
        pil_padded.paste(pil_resized, (paste_x, paste_y))
        
        # 0. Text Extraction (For CSV Metadata)
        extracted_text_blocks = []
        if self.reader:
            print("    📝 Extracting Text Metadata...")
            try:
                # Run on original image for best quality
                results = self.reader.readtext(image_cv) 
                print(f"    -> OCR Found {len(results)} text blocks.")
                for (bbox, text, prob) in results:
                    extracted_text_blocks.append({"text": text, "bbox": bbox, "prob": prob})
                    # print(f"       Found: {text} ({prob:.2f})")
            except Exception as e:
                print(f"    ⚠️ OCR Extraction Failed: {e}")

        # 1. Detection (on Padded Image)
        # 1. Detection (on Padded Image)
        print("    👀 DINO Detecting...")
        dino_boxes, static_box = self.detect_features(pil_padded)
        print(f"    -> Found {len(dino_boxes)} dynamic elements + Static Logo.")
        
        # 2. Segmentation (on Padded Image)
        print("    ✂️ SAM Segmenting...")
        # Get AI mask from DINO boxes
        mask_np = self.segment_features(pil_padded, dino_boxes)
        
        # 2.1 Apply Static Manual Mask (Nuclear Option)
        # Always draw the static box as a white rectangle
        sx1, sy1, sx2, sy2 = map(int, static_box)
        cv2.rectangle(mask_np, (sx1, sy1), (sx2, sy2), (255), -1)
        
        # 2.5 Union with OCR Mask (Safe Fallback)
        # We need to map OCR bboxes (from original image) to Padded Coordinate Space
        scale_x = new_w / original_w
        scale_y = new_h / original_h
        
        for block in extracted_text_blocks:
            # bbox is [[x1,y1], [x2,y1], [x2,y2], [x1,y2]]
            pts_orig = np.array(block["bbox"], dtype=np.float32)
            
            # Scale
            pts_scaled = pts_orig * [scale_x, scale_y]
            
            # Shift (Paste Offset)
            pts_shifted = pts_scaled + [paste_x, paste_y]
            
            pts_final = pts_shifted.astype(np.int32)
            
            # Draw on mask
            cv2.fillPoly(mask_np, [pts_final], 255)
            
        # 3. Dilation
        kernel = np.ones((6,6), np.uint8)
        dilated_mask = cv2.dilate(mask_np, kernel, iterations=1)
        pil_mask = Image.fromarray(dilated_mask).convert("L")
        
        # 4. Inpainting
        print("    🎨 LaMa Inpainting...")
        if self.lama:
            try:
                # SimpleLama expects (image, mask). Mask should be 'L' mode.
                # Returns PIL Image.
                inpainted_padded = self.lama(pil_padded, pil_mask)
                
                 # Un-pad and Un-resize
                # Crop back the active area
                inpainted_cropped = inpainted_padded.crop((paste_x, paste_y, paste_x + new_w, paste_y + new_h))
                
                # Resize back to original
                cleaned_image = inpainted_cropped.resize((original_w, original_h), Image.LANCZOS)
            except Exception as e:
                 print(f"    ❌ LaMa Failed: {e}")
                 cleaned_image = Image.fromarray(image_cv)
                 
        else:
            print("    ⚠️ LaMa not loaded. Returning original.")
            cleaned_image = Image.fromarray(image_cv)
            

        # Convert back
        final_cv = cv2.cvtColor(np.array(cleaned_image), cv2.COLOR_RGB2BGR)

        # Fix debug output resizing as well
        # mask is 1024x1024 padded. Crop it too.
        mask_pil = Image.fromarray(dilated_mask)
        mask_cropped = mask_pil.crop((paste_x, paste_y, paste_x + new_w, paste_y + new_h))
        debug_mask = np.array(mask_cropped.resize((original_w, original_h), Image.NEAREST))
        
        # Define empty mask for compatibility
        empty_mask = np.zeros((original_h, original_w), dtype=np.uint8)
        
        return final_cv, extracted_text_blocks, empty_mask, empty_mask, empty_mask, debug_mask
