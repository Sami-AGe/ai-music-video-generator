"""generator.py - The Artist
Generates images using Stability AI REST API.
"""

import os
import requests
from typing import Tuple


def generate_sketch_from_prompt(
    prompt_text: str,
    output_filename: str,
    seed: int = 0
) -> bool:
    """
    Generate a sketch image using Stability AI API.
    
    Args:
        prompt_text: Text description for image generation
        output_filename: Full path for output file
        seed: Random seed for reproducibility
    
    Returns:
        Boolean indicating success
    """
    # Get API key
    api_key = os.environ.get('STABILITY_API_KEY')
    if not api_key:
        raise ValueError("STABILITY_API_KEY not found in environment variables")
    
    # API endpoint
    url = "https://api.stability.ai/v2beta/stable-image/generate/sd3"
    
    # Headers with Bearer token
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "image/*"
    }
    
    # Build the prompt with sketch styling
    full_prompt = f"Simple black and white pencil sketch, {prompt_text}"
    
    # Prepare multipart/form-data
    files = {
        "none": ("", "")
    }
    
    data = {
        "prompt": full_prompt,
        "output_format": "jpeg",
        "mode": "text-to-image",
        "seed": str(seed),
        "aspect_ratio": "16:9"
    }
    
    try:
        # Make API request
        response = requests.post(
            url,
            headers=headers,
            files=files,
            data=data,
            timeout=60
        )
        
        if response.status_code == 200:
            # Save image to disk
            with open(output_filename, 'wb') as f:
                f.write(response.content)
            print(f"Successfully generated: {output_filename}")
            return True
        else:
            print(f"Error generating image: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"Exception during image generation: {e}")
        return False
