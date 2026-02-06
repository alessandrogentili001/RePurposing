# Local Development Pipeline

This guide explains how to set up and run the image repurposing pipeline on your local machine.

## 1. Prerequisites
- **Python 3.10+** installed.
- **CUDA-capable GPU** (Recommended for performance, though CPU/MPS might work with modifications).
- **OpenAI API Key** (for text enhancement).

## 2. Installation

1.  **Create a Virtual Environment**:
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows: venv\\Scripts\\activate
    ```

2.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

3.  **Configure Environment**:
     Copy `.env.example` to `.env` and add your API key.
    ```bash
    cp .env.example .env
    # Edit .env and set OPENAI_API_KEY
    ```

## 3. Setup Models (One-Time)
Run the setup script to download the necessary AI models (Grounding DINO, SAM, EasyOCR) to the `downloads/models` directory.

```bash
python scripts/setup_local.py
```
*Note: The LaMa inpainting model is handled automatically by the library on first use.*

## 4. Usage

### Option A: Quick Run (Recommended)
Use the helper script which sets up the offline environment variables for stability.

```bash
./scripts/run_local.sh [URL or --local-dir path]
```
Example:
```bash
./scripts/run_local.sh https://www.instagram.com/p/example/
```

### Option B: Manual Run
You can run `main.py` directly. Ensure `venv` is active.

```bash
python main.py [URL]
```

## 5. Output
Results will be saved in the `output/` directory, organized by post shortcode.
Each folder contains:
- Processed images (`Slide_XX.png`)
- `canva_data.csv` (Titles and Subtitles)
