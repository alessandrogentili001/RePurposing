import instaloader
import os
import shutil
from typing import List

def download_post(url: str, output_dir: str) -> List[str]:
    """
    Downloads images from an Instagram post URL to the specified directory.
    
    Args:
        url: The Instagram post URL.
        output_dir: The directory to save downloaded images.
        
    Returns:
        List of paths to the downloaded image files.
    """
    # Create valid temporary directory for instaloader inside output_dir to avoid clutter
    # Actually instaloader downloads to a folder named by the target profile/hashtag or ID.
    # We want to force it to a specific temp location and then move files or just start clean.
    
    # Extract shortcode from URL
    shortcode = url.split("/p/")[1].split("/")[0]
    
    L = instaloader.Instaloader(
        download_pictures=True,
        download_videos=False, 
        download_video_thumbnails=False,
        download_geotags=False,
        download_comments=False,
        save_metadata=False,
        compress_json=False
    )
    
    # Try to load session if available
    import glob
    sessions = glob.glob("session-*")
    if sessions:
        try:
            # Pick the first session file found
            session_file = sessions[0]
            # format usually session-username
            username = os.path.basename(session_file).replace("session-", "")
            print(f"Attempting to load session for: {username}")
            L.load_session_from_file(username, filename=session_file)
        except Exception as e:
            print(f"Warning: Could not load session: {e}")
    
    # Instaloader downloads into a folder named by the target.
    # We download directly to output_dir/shortcode
    
    print(f"Downloading post {shortcode}...")
    try:
        post = instaloader.Post.from_shortcode(L.context, shortcode)
        
        original_cwd = os.getcwd()
        try:
            os.chdir(output_dir)
            
            print(f"DEBUG: Changed dir to {os.getcwd()}")
            L.download_post(post, target=shortcode)
        finally:
            os.chdir(original_cwd)
            
        # The files are now in output_dir/shortcode
        search_path = os.path.join(output_dir, shortcode)
        
        # Check if anything arrived
        if os.path.exists(search_path):
             print(f"DEBUG: Post-download listing of {search_path}: {os.listdir(search_path)}")
        else:
             print(f"DEBUG: Target directory {search_path} does not exist after download!")

    except Exception as e:
        print(f"Error downloading post: {e}")
        try:
            os.chdir(original_cwd) # Safety
        except:
            pass
        return []

    # Flatten the downloaded files to the output_dir and filter for images
    image_paths = []
    
    # Instaloader creates a folder `temp_download_path`. 
    # Inside it puts the files.
    
    for root, _, files in os.walk(search_path):
        print(f"DEBUG: Walking {root}, found files: {files}")
        for file in files:
            if file.lower().endswith(('.png', '.jpg', '.jpeg')):
                src_path = os.path.join(root, file)
                # We rename them to be 01.jpg, 02.jpg etc based on modification time or alphabetical to keep order
                # Instaloader names them with timestamp which keeps order.
                image_paths.append(src_path)
    
    print(f"DEBUG: Found {len(image_paths)} images: {image_paths}")
    
    # Sort paths just in case to maintain carousel order
    image_paths.sort()
    
    final_paths = []
    # Move to output_dir root (or just separate images)
    # The requirement is to download to /temp_in/
    # So we should probably just return the paths in the temp folder, or clean it up.
    # Let's clean up: keep only images, move them to output_dir (which is passed as temp_in argument usually)
    
    # Actually the requirement says "download ... to a /temp_in/ folder".
    # So if output_dir IS temp_in, we are good.
    # But instaloader creates a subfolder if we use `target`.
    # Let's move files out of the subfolder if necessary or just return the paths.
    
    return image_paths

if __name__ == "__main__":
    # Test
    # url = "https://www.instagram.com/p/C_sample/"
    # print(download_post(url, "temp_in"))
    pass
