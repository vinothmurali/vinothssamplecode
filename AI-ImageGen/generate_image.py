import os
from datetime import datetime
from pathlib import Path

import torch
from dotenv import load_dotenv
from diffusers import StableDiffusionPipeline

# Load configuration
PROJECT_DIR = Path(__file__).resolve().parent
load_dotenv(PROJECT_DIR / ".env")

MODEL_ID = os.getenv(
    "MODEL_ID",
    "stable-diffusion-v1-5/stable-diffusion-v1-5"
)

IMAGE_WIDTH = int(os.getenv("IMAGE_WIDTH", "512"))
IMAGE_HEIGHT = int(os.getenv("IMAGE_HEIGHT", "512"))
INFERENCE_STEPS = int(os.getenv("INFERENCE_STEPS", "20"))

OUTPUT_DIR = PROJECT_DIR / os.getenv(
    "OUTPUT_DIR",
    "generated_images"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

print("\nWelcome to Vinoth's AI Image Generator!")

prompt = input("\nWhat image would you like to generate?\n> ").strip()

if not prompt:
    print("Please enter a prompt.")
    raise SystemExit(1)

print("\nLoading Stable Diffusion...")

pipe = StableDiffusionPipeline.from_pretrained(
    MODEL_ID,
    torch_dtype=torch.float16,
    use_safetensors=True
)

pipe.enable_model_cpu_offload()

print("\nGenerating your image...")

image = pipe(
    prompt=prompt,
    width=IMAGE_WIDTH,
    height=IMAGE_HEIGHT,
    num_inference_steps=INFERENCE_STEPS
).images[0]

filename = f"image_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"

output_path = OUTPUT_DIR / filename

image.save(output_path)

print(f"\nSuccess! Image saved to: {output_path}")