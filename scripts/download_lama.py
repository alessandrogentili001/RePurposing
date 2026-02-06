import os
import sys

# Set cache dir to local project folder so we can sync it
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
models_dir = os.path.join(project_root, "downloads", "models", "lama")
os.makedirs(models_dir, exist_ok=True)
os.environ['TORCH_HOME'] = models_dir

# Force CPU to avoid "No NVIDIA driver" error on login nodes
os.environ["CUDA_VISIBLE_DEVICES"] = ""

print(f"Set TORCH_HOME to {models_dir}")

try:
    from simple_lama_inpainting import SimpleLama
    print("Initializing LaMa to force download...")
    lama = SimpleLama()
    print("✅ LaMa model downloaded successfully.")
except Exception as e:
    print(f"❌ Failed to download LaMa: {e}")
