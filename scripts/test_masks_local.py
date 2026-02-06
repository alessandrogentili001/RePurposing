import os
import cv2
import sys
import numpy as np
import torch
from PIL import Image

# Add src to path
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import cleaner as cleaner_module

# --- MOCKING SOTA DEPENDENCIES ---
# We mock these BEFORE instantiating ImageCleaner

class MockProcessor:
    @staticmethod
    def from_pretrained(*args, **kwargs): return MockProcessor()
    def __call__(self, *args, **kwargs):
        class MockInput(dict):
            def to(self, device): return self
            def cpu(self): return self # handling .cpu() calls on tensors inside if needed? No, inputs[...] returns tensor.
            
            # Populate dict keys
            def __init__(self):
                self["input_ids"] = None
                # SAM specific
                self["original_sizes"] = torch.tensor([[1024, 1024]]) 
                self["reshaped_input_sizes"] = torch.tensor([[1024, 1024]])
                self["pixel_values"] = torch.randn(1, 3, 1024, 1024) # SDXL might need this? Or SAM?

            def __getattr__(self, name):
                if name in self: return self[name]
                raise AttributeError(f"'MockInput' object has no attribute '{name}'")
        return MockInput()
    def to(self, device): return self
    
    # DINO Post-Processing
    def post_process_grounded_object_detection(self, *args, **kwargs):
        # Return 1 fake box for testing
        return [{"boxes": torch.tensor([[100, 100, 200, 200]])}] # [x1, y1, x2, y2]
        
    # SAM Post-Processing
    class MockImageProcessor:
        def post_process_masks(self, *args, **kwargs):
            # Return fake mask tensor: (batch, num_boxes, 3, H, W)
            # Let's say batch=1, boxes=1, masks=3, 1024x1024
            return torch.ones((1, 1, 3, 1024, 1024), dtype=torch.bool)
            
    image_processor = MockImageProcessor()

class MockModel:
    @staticmethod
    def from_pretrained(*args, **kwargs): return MockModel()
    def to(self, device): return self
    def __call__(self, *args, **kwargs):
        class MockOutput:
            logits = torch.randn(1, 100, 256)
            pred_boxes = torch.randn(1, 100, 4)
            pred_masks = torch.randn(1, 1, 3, 1024, 1024)
            iou_scores = torch.randn(1, 1, 1, 3)
        return MockOutput()

class MockPipeline:
    @staticmethod
    def from_pretrained(*args, **kwargs): return MockPipeline()
    def to(self, device): return self
    def __call__(self, image, mask_image, **kwargs):
        class MockResult:
            images = [image] # Return original
        return MockResult()
    def enable_model_cpu_offload(self): pass

# Apply Mocks
cleaner_module.AutoProcessor = MockProcessor
cleaner_module.AutoModelForZeroShotObjectDetection = MockModel
cleaner_module.SamProcessor = MockProcessor
cleaner_module.SamModel = MockModel
cleaner_module.AutoPipelineForInpainting = MockPipeline

from cleaner import ImageCleaner

def test_sota_pipeline():
    print("--- 🧪 Testing SOTA Pipeline Logic (Mocked) ---")
    
    os.environ["TRANSFORMERS_OFFLINE"] = "0"
    
    print("Initializing Cleaner (MOCKED)...")
    cleaner = ImageCleaner()
    
    # Get Images
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    img_dir = os.path.join(base_dir, "canva_backgrounds")
    
    if not os.path.exists(img_dir): print("❌ No image dir"); return
    image_paths = [os.path.join(img_dir, f) for f in os.listdir(img_dir) if f.endswith(".png")]
    if not image_paths: print("❌ No images"); return
    
    test_img = image_paths[0]
    print(f"Processing {test_img}...")
    
    try:
        final_cv, text_blocks, _, _, _, debug_mask = cleaner.clean_image(test_img)
        
        print("✅ Pipeline Success!")
        print(f"    Image Shape: {final_cv.shape}")
        print(f"    Text Blocks Found (OCR): {len(text_blocks)}")
        print(f"    Debug Mask Generated: {debug_mask.shape}")
        
        cv2.imwrite("debug_test_sota_result.png", final_cv)
        
    except Exception as e:
        print(f"❌ Pipeline Failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_sota_pipeline()
