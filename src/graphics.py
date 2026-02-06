from PIL import Image, ImageDraw, ImageFont
import os
import textwrap

class Rebrander:
    def __init__(self, font_path, logo_path):
        self.font_path = font_path
        self.logo_path = logo_path
        
        # Load logo
        if os.path.exists(logo_path):
            self.logo = Image.open(logo_path).convert("RGBA")
        else:
            print(f"Warning: Logo not found at {logo_path}")
            self.logo = None
            
        # Check font
        if not os.path.exists(font_path):
             print(f"Error: Font not found at {font_path}. Using default.")
             self.font_path = None # Will force default load

    def process_image(self, clean_image_cv2, extracted_text, is_first_image):
        """
        Applies text and watermark to the clean image.
        
        Args:
            clean_image_cv2: The image (numpy array, BGR) from cv2.
            extracted_text: The text to write.
            is_first_image: Boolean to determine if watermark should be applied.
            
        Returns:
            final_image: PIL Image object ready to save.
        """
        # Convert CV2 BGR to PIL RGB
        # clean_image_cv2 is numpy array.
        # CV2 is BGR, PIL needs RGB
        import cv2
        image_rgb = cv2.cvtColor(clean_image_cv2, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(image_rgb)
        draw = ImageDraw.Draw(pil_image)
        
        width, height = pil_image.size
        
        # --- Typography ---
        # --- Typography ---
        if extracted_text and isinstance(extracted_text, list): # Assuming extracted_text is now a list of blocks
            # --- Typography: 1:1 Spatial Mapping ---
            
            # We iterate over every detected element individually
            for element in extracted_text:
                text_content = element['text'].upper()
                x = element['x']
                y = element['y']
                w = element['w']
                h = element['h']
                
                # Goal: Text must fit within 'h' (Height) primarily, and 'w' (Width) secondarily.
                # Anchor: Top-Left (x, y)
                
                # Start with a guess based on height
                # Font Height is roughly Ascent + Descent.
                # In standard fonts, point size ~= height in pixels (roughly).
                
                target_height = h
                
                # Binary search or Iterative finding of max font size
                best_font = None
                best_size = 10
                
                # We search from size 10 up to 200 (arbitrary cap)
                low = 10
                high = 300
                optimal_size = 10
                
                while low <= high:
                    mid = (low + high) // 2
                    try:
                        f = ImageFont.truetype(self.font_path, mid) if self.font_path else ImageFont.load_default()
                    except:
                        f = ImageFont.load_default()
                    
                    bbox = f.getbbox(text_content)
                    # bbox: (left, top, right, bottom) usually relative to baseline
                    # But we want total rendered height.
                    fd = f.getmetrics() # (ascent, descent)
                    # total_h = fd[0] + fd[1] 
                    # Actually getbbox gives tight bounding box.
                    
                    fw = bbox[2] - bbox[0]
                    fh = bbox[3] - bbox[1] + int(mid * 0.1) # Add a little padding
                    
                    if fh <= target_height and fw <= (w * 1.2): # Allow slight width overflow (20%) because new font might be wider/narrower
                        optimal_size = mid
                        low = mid + 1
                    else:
                        high = mid - 1
                
                # Load final font
                try:
                    font = ImageFont.truetype(self.font_path, optimal_size) if self.font_path else ImageFont.load_default()
                except:
                    font = ImageFont.load_default()
                
                # Draw text at Middle-Top (x + w/2, y) to preserve visual symmetry of the block
                center_x = x + (w / 2)
                
                # Shadow/Outline
                shadow_offset = max(2, int(optimal_size * 0.05))
                # Note: 'mt' anchor means (x,y) is the top-middle point of the text
                draw.text((center_x + shadow_offset, y + shadow_offset), text_content, font=font, fill="black", anchor="mt")
                draw.text((center_x, y), text_content, font=font, fill="white", anchor="mt")

        # --- Watermark (Fixed Position) ---
        if is_first_image and self.logo:
            # Fixed Offset: 50px from Top-Right
            
            # Resize Logic:
            # Logo should be reasonable size, e.g. 15% of width
            target_logo_width = int(width * 0.15)
            aspect_ratio = self.logo.height / self.logo.width
            target_logo_height = int(target_logo_width * aspect_ratio)
            
            logo_resized = self.logo.resize((target_logo_width, target_logo_height), Image.Resampling.LANCZOS)
            
            margin = 50 # Fixed 50px
            x_pos = width - target_logo_width - margin
            y_pos = margin # 50px from top
            
            # Make logo visible on any background by adding a shadow/glow
            
            # Create a shadow layer (Logo alpha channel blurred or offset)
            if logo_resized.mode == 'RGBA':
                 # Extract alpha
                 alpha = logo_resized.getchannel('A')
                 
                 # Create black shadow image
                 shadow = Image.new('RGBA', logo_resized.size, (0, 0, 0, 0))
                 shadow.paste((0,0,0,255), mask=alpha)
                 
                 # Offset shadow
                 sh_x = x_pos + 2
                 sh_y = y_pos + 2
                 
                 pil_image.paste(shadow, (sh_x, sh_y), mask=shadow)
                 
                 # Paste Logo
                 pil_image.paste(logo_resized, (x_pos, y_pos), mask=logo_resized)
            else:
                 # Fallback for non-alpha logo (simple paste with box shadow?)
                 # Just paste
                 pil_image.paste(logo_resized, (x_pos, y_pos))
                 
            print("DEBUG: Watermark applied.")

        return pil_image
