# Instagram Content Repurposing Pipeline

## 1. Project Idea
This project is an automated pipeline designed to **ingest, clean, and enrich** social media content (specifically Instagram posts). The goal is to take an existing post, remove all text, logos, and overlays to retrieve the "clean" background, and then generate new, engaging titles and subtitles using AI. This allows for high-quality repurposing of content for different languages, formats, or design systems. The output of the pipeline will be uploaded on Canva for final refinement.

## 2. Architecture
The pipeline consists of three main stages:

1.  **Ingestion (`src/ingestion.py`)**:
    -   Downloads high-resolution images and metadata from Instagram using `instaloader`.
    -   Handles session management and direct downloads to the `downloads/` folder.

2.  **Cleaning (`src/cleaner.py`)**:
    -   **Detection**: Uses **Grounding DINO** to detect dynamic text, logos, and unwanted objects (watermarks, UI elements).
    -   **Segmentation**: Uses **SAM (Segment Anything Model)** to create precise masks of the detected elements.
    -   **Inpainting**: Uses **LaMa (Large Mask Inpainting)** to hallucinate and fill the masked areas, restoring the background.
    -   **OCR**: Uses **EasyOCR** to identify text regions that DINO might miss, ensuring a clean canvas.

3.  **Enhancement (`src/enhancer.py`)**:
    -   Uses **OCR** to extract the original text from the image.
    -   Uses **OpenAI (GPT-4o/mini)** to analyze the original text + post caption and generate optimized Titles and Subtitles.
    -   Outputs the enhanced metadata to a CSV file.

## 3. Tools & Models
-   **Grounding DINO**: Zero-shot object detection.
-   **SAM (Segment Anything)**: High-quality instance segmentation.
-   **LaMa**: State-of-the-art image inpainting.
-   **EasyOCR**: Optical Character Recognition.
-   **OpenAI API**: Text analysis and generation.
-   **Instaloader**: Instagram data ingestion.

## 4. Folder Structure
```
RePurposing/
├── assets/                  # Fonts, logos, and static assets
├── downloads/               # Raw downloaded content (organized by shortcode)
├── downloads/models/        # Local model weights (DINO, SAM, EasyOCR)
├── output/                  # Final processed results (Images + CSV)
├── scripts/                 # Helper scripts for setup, deployment, and execution
├── src/                     # Core source code (cleaner, enhancer, ingestion)
├── main.py                  # Entry point for the pipeline
├── README.md                # This file
├── README_LOCAL.md          # Guide for local development
└── README_LEONARDO.md       # Guide for cluster deployment
```

## 5. Getting Started

### 🏠 Local Development
For instructions on how to set up and run the pipeline on your local machine:
👉 **[Read README_LOCAL.md](README_LOCAL.md)**

### 🚀 Leonardo Cluster Deployment
For instructions on how to deploy and run the pipeline on the Cineca Leonardo HPC cluster:
👉 **[Read README_LEONARDO.md](README_LEONARDO.md)**
