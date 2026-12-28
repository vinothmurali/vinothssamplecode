import os
from datetime import datetime
from pathlib import Path

import requests
import torch
from dotenv import load_dotenv
from diffusers import (
    StableDiffusionPipeline,
    StableDiffusionXLPipeline,
)

# ----------------------------------------
# 1. Load configuration
# ----------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent

load_dotenv(PROJECT_DIR / ".env")

MODEL_ID = os.getenv(
    "MODEL_ID",
    "stabilityai/stable-diffusion-xl-base-1.0"
)

IMAGE_WIDTH = int(os.getenv("IMAGE_WIDTH", "768"))
IMAGE_HEIGHT = int(os.getenv("IMAGE_HEIGHT", "768"))
INFERENCE_STEPS = int(os.getenv("INFERENCE_STEPS", "25"))

OUTPUT_DIR = PROJECT_DIR / os.getenv(
    "OUTPUT_DIR",
    "generated_images"
)

LM_STUDIO_URL = os.getenv(
    "LM_STUDIO_URL",
    "http://localhost:1234/v1"
)

LM_STUDIO_MODEL = os.getenv(
    "LM_STUDIO_MODEL",
    "ornith-1.5-9b"
)

LM_STUDIO_API_KEY = os.getenv("LM_STUDIO_API_KEY")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def select_lm_studio_model():
    print("\nChecking LM Studio models...")

    url = f"{LM_STUDIO_URL.rstrip('/')}/models"

    headers = {
        "Authorization": f"Bearer {LM_STUDIO_API_KEY}"
    }

    try:
        response = requests.get(
            url,
            headers=headers,
            timeout=15
        )

        response.raise_for_status()

        models = response.json().get("data", [])

        # Exclude embedding models
        model_ids = [
            model["id"]
            for model in models
            if "embedding" not in model["id"].lower()
            and "embed" not in model["id"].lower()
        ]

        if not model_ids:
            print("No language models available.")
            return None

        print("\nAvailable LM Studio models:")

        for index, model_id in enumerate(model_ids, start=1):
            print(f"{index}. {model_id}")

        print("0. Skip LM Studio (use original prompt)")

        while True:
            choice = input("\nSelect your LLM: ").strip()

            if choice == "0":
                return None

            if choice.isdigit():
                selected_index = int(choice) - 1

                if 0 <= selected_index < len(model_ids):
                    selected_model = model_ids[selected_index]

                    print(f"\nSelected: {selected_model}")

                    return selected_model

            print("Invalid selection. Please try again.")

    except requests.RequestException as error:
        print(f"\nCould not connect to LM Studio: {error}")
        print("Continuing without prompt enhancement.")
        return None
# ----------------------------------------
# 2. Enhance prompt using LM Studio
# ----------------------------------------

def enhance_prompt(original_prompt, selected_model):

    print("\nSending prompt to LM Studio...")

    url = f"{LM_STUDIO_URL.rstrip('/')}/chat/completions"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {LM_STUDIO_API_KEY}"
    }

    payload = {
        "model": selected_model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are an expert AI image prompt engineer. "
                    "Transform short descriptions into detailed visual prompts. "
                    "Preserve the user's original intent. "
                    "Return only the enhanced prompt."
                )
            },
            {
                "role": "user",
                "content": original_prompt
            }
        ],
        "temperature": 0.7
    }

    try:
        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=120
        )

        response.raise_for_status()

        result = response.json()

        enhanced_prompt = (
            result["choices"][0]["message"]["content"]
        )

        if not enhanced_prompt or not enhanced_prompt.strip():
            raise ValueError("LM Studio returned an empty prompt.")

        print("\nEnhanced prompt:")
        print(enhanced_prompt)

        return enhanced_prompt.strip()

    except (requests.RequestException, KeyError, IndexError, TypeError, ValueError) as error:

        print(f"\nLM Studio enhancement failed: {error}")
        print("Using your original prompt instead.")

        return original_prompt


# ----------------------------------------
# 3. Start application
# ----------------------------------------

print("\nWelcome to Vinoth's AI Image Generator!")

prompt = input(
    "\nWhat image would you like to generate?\n> "
).strip()

if not prompt:
    print("Please enter a prompt.")
    raise SystemExit(1)


# ----------------------------------------
# 4. Enhance prompt
# ----------------------------------------

selected_model = select_lm_studio_model()

if selected_model:
    final_prompt = enhance_prompt(prompt, selected_model)
else:
    print("\nUsing original prompt without LM Studio.")
    final_prompt = prompt


# ----------------------------------------
# 5. Load image-generation model
# ----------------------------------------

print(f"\nLoading image model: {MODEL_ID}")

if MODEL_ID == "stabilityai/stable-diffusion-xl-base-1.0":
    pipeline_class = StableDiffusionXLPipeline
else:
    pipeline_class = StableDiffusionPipeline

pipe = pipeline_class.from_pretrained(
    MODEL_ID,
    torch_dtype=torch.float16,
    use_safetensors=True
)

pipe.enable_model_cpu_offload()


# ----------------------------------------
# 6. Generate image
# ----------------------------------------

print("\nGenerating your image...")

image = pipe(
    prompt=final_prompt,
    width=IMAGE_WIDTH,
    height=IMAGE_HEIGHT,
    num_inference_steps=INFERENCE_STEPS
).images[0]


# ----------------------------------------
# 7. Save image
# ----------------------------------------

filename = (
    f"image_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
)

output_path = OUTPUT_DIR / filename

image.save(output_path)

print(f"\nSuccess! Image saved to: {output_path}")

# Automatically open the generated image
os.startfile(str(output_path))