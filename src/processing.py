import cv2
import easyocr
import numpy as np
import os

class ImageCleaner:
    def __init__(self):
        # Initialize EasyOCR reader
        # Using gpu=False if CUDA is not available is safer, but let's try auto.
        # Languages: English for now, maybe add more if needed
        print("Initializing EasyOCR...")
        self.reader = easyocr.Reader(['it'])

    def detect_and_clean(self, image_input):
        """
        Detects text in the image, extracts it, and inpaints the regions.
        
        Args:
            image_input: Path to the image file (str) OR loaded image (numpy array).
            
        Returns:
            processed_image: The numpy array of the clean image.
            extracted_text: The concatenated text found in the image.
        """
        if isinstance(image_input, str):
            image = cv2.imread(image_input)
            if image is None:
                raise ValueError(f"Could not read image: {image_input}")
        else:
            image = image_input

        # OCR Detection
        # result is list of (bbox, text, prob)
        results = self.reader.readtext(image)
        
        # Sort by Y
        results.sort(key=lambda x: x[0][0][1])
        
        # Sort by Y
        if not results:
            return image, []
            
        if not results:
            return image, []
            
        # 1. Sort by Y initially
        results.sort(key=lambda x: x[0][0][1])
        
        # 2. Row Merging Logic
        rows = []
        if results:
            current_row = [results[0]]
            prev_y_center = (results[0][0][0][1] + results[0][0][2][1]) / 2
            
            for i in range(1, len(results)):
                # Calculate centers
                bbox = results[i][0]
                y_center = (bbox[0][1] + bbox[2][1]) / 2
                h = bbox[2][1] - bbox[0][1]
                
                # Threshold for "same row": half a line height?
                if abs(y_center - prev_y_center) < (h * 0.5):
                    current_row.append(results[i])
                    # Update average center? Or keep simplified? 
                    # Keep simplistic.
                else:
                    rows.append(current_row)
                    current_row = [results[i]]
                    prev_y_center = y_center
            rows.append(current_row)

        social_keywords = ['ig@', '@', 'instagram', 'www.', '.com', 'mindset', 'migliore', 'page', 'follow']
        
        mask = np.zeros(image.shape[:2], dtype=np.uint8)
        final_elements = []
        
        for row in rows:
            # Sort row by X
            row.sort(key=lambda x: x[0][0][0])
            
            # Combine
            texts = [r[1] for r in row]
            combined_text = " ".join(texts)
            
            # Union BBox
            all_x = []
            all_y = []
            row_polys = []
            
            for (bbox, t, p) in row:
                pts = np.array([bbox], dtype=np.int32)
                row_polys.append(pts)
                for pt in bbox:
                    all_x.append(pt[0])
                    all_y.append(pt[1])
            
            min_x, max_x = min(all_x), max(all_x)
            min_y, max_y = min(all_y), max(all_y)
            
            # Social Check
            lower_text = combined_text.lower()
            is_social = any(k in lower_text for k in social_keywords)
            img_h = image.shape[0]
            if min_y > img_h * 0.9: is_social = True
            
            # Mask Config
            # To fix "messy text", we should wipe the whole bounding box + padding
            # This ensures clean canvas for the new sentence.
            
            # Create a convex hull or simple rect for the whole row?
            # Simple rect is safer for "wiping" but might hit neighbours.
            # Let's use individual boxes dilated until they merge.
            
            iter_count = 10 if is_social else 4
            kernel = np.ones((5,5), np.uint8)
            
            # Add each word's poly to mask
            temp_mask = np.zeros_like(mask)
            for pts in row_polys:
                 cv2.fillPoly(temp_mask, pts, 255)
            
             # Heavy dilation to merge words in row
            row_mask = cv2.dilate(temp_mask, kernel, iterations=iter_count)
            mask = cv2.bitwise_or(mask, row_mask)
            
            if is_social:
                 print(f"DEBUG: Removed social row: {combined_text}")
                 continue
            
            final_elements.append({
                "text": combined_text,
                "x": min_x,
                "y": min_y,
                "w": max_x - min_x,
                "h": max_y - min_y
            })

        # 3. Corner Cleaning (Blind Spot Removal) to fix "Watermark still there"
        # Often watermarks are in corners and OCR misses them.
        h, w = image.shape[:2]
        corner_size = 120
        # Bottom-Right
        cv2.rectangle(mask, (w - corner_size, h - corner_size), (w, h), 255, -1)
        # Bottom-Left
        cv2.rectangle(mask, (0, h - corner_size), (corner_size, h), 255, -1)
        # Top-Right (Careful not to hit logo area? No, we simply clean it, then draw logo on top!)
        # Wait, if we clean Top-Right, we might clean meaningful header text?
        # Usually headers are not in the extreme corner.
        # Let's add it. Refiner can disable if issues arise.
        cv2.rectangle(mask, (w - corner_size, 0), (w, corner_size), 255, -1)
        
        print("DEBUG: Applied Blind Corner Cleaning")

        # Inpaint
        cleaned_image = cv2.inpaint(image, mask, 3, cv2.INPAINT_TELEA)
        
        return cleaned_image, final_elements

if __name__ == "__main__":
    # Test
    # cleaner = ImageCleaner()
    # clean_img, text = cleaner.detect_and_clean("temp_in/test.jpg")
    # cv2.imwrite("test_clean.jpg", clean_img)
    # print(text)
    pass
