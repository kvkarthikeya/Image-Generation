"""
OpenAI API integration utilities
Includes DALL-E 3 image generation and GPT-4 prompt enhancement
"""

import os
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize OpenAI client
client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))


# Preset styles for image generation
PRESETS = {
    'photorealistic': {
        'name': 'Photorealistic',
        'description': 'Ultra-realistic photograph style',
        'prefix': 'A highly detailed, photorealistic image of',
        'suffix': 'professional photography, 8k resolution, natural lighting, sharp focus'
    },
    'digital_art': {
        'name': 'Digital Art',
        'description': 'Modern digital artwork style',
        'prefix': 'Digital art illustration of',
        'suffix': 'trending on artstation, concept art, digital painting, vibrant colors'
    },
    'oil_painting': {
        'name': 'Oil Painting',
        'description': 'Classic oil painting style',
        'prefix': 'An oil painting of',
        'suffix': 'classical painting style, rich colors, brushwork texture, museum quality'
    },
    'anime': {
        'name': 'Anime',
        'description': 'Japanese anime style',
        'prefix': 'Anime style illustration of',
        'suffix': 'studio anime, detailed, vibrant colors, high quality animation style'
    },
    'watercolor': {
        'name': 'Watercolor',
        'description': 'Watercolor painting style',
        'prefix': 'A watercolor painting of',
        'suffix': 'soft colors, artistic, flowing watercolor technique, delicate details'
    },
    'cyberpunk': {
        'name': 'Cyberpunk',
        'description': 'Futuristic cyberpunk aesthetic',
        'prefix': 'Cyberpunk style image of',
        'suffix': 'neon lights, futuristic, dystopian, high-tech, dark atmosphere'
    },
    'fantasy': {
        'name': 'Fantasy',
        'description': 'Fantasy art style',
        'prefix': 'Epic fantasy artwork of',
        'suffix': 'magical atmosphere, detailed fantasy art, dramatic lighting, mystical'
    },
    'minimalist': {
        'name': 'Minimalist',
        'description': 'Clean minimalist design',
        'prefix': 'Minimalist design of',
        'suffix': 'simple, clean lines, minimal colors, modern aesthetic, elegant'
    },
    '3d_render': {
        'name': '3D Render',
        'description': '3D rendered CGI style',
        'prefix': '3D rendered image of',
        'suffix': 'high quality 3D render, octane render, detailed textures, professional CGI'
    },
    'vintage': {
        'name': 'Vintage',
        'description': 'Vintage retro style',
        'prefix': 'Vintage style image of',
        'suffix': 'retro aesthetic, aged look, nostalgic, classic photography'
    }
}


def generate_image(prompt, size='1024x1024', quality='standard', model='dall-e-3'):
    """
    Generate an image using DALL-E
    
    Args:
        prompt (str): The text prompt for image generation
        size (str): Image size - '1024x1024', '1792x1024', or '1024x1792'
        quality (str): Image quality - 'standard' or 'hd'
        model (str): Model to use - 'dall-e-3' or 'dall-e-2'
    
    Returns:
        dict: Contains 'success' (bool), 'url' (str), 'revised_prompt' (str), and 'error' (str) if failed
    """
    try:
        # Validate API key
        if not os.getenv('OPENAI_API_KEY'):
            return {
                'success': False,
                'error': 'OpenAI API key not configured. Please add it to your .env file.'
            }
        
        # For DALL-E 2, adjust parameters
        if model == 'dall-e-2':
            if size not in ['256x256', '512x512', '1024x1024']:
                size = '1024x1024'
            quality = 'standard'  # DALL-E 2 doesn't support quality parameter
        
        # Generate image
        response = client.images.generate(
            model=model,
            prompt=prompt,
            size=size,
            quality=quality,
            n=1
        )
        
        # Extract image URL and revised prompt
        image_url = response.data[0].url
        revised_prompt = getattr(response.data[0], 'revised_prompt', None)
        
        return {
            'success': True,
            'url': image_url,
            'revised_prompt': revised_prompt
        }
        
    except Exception as e:
        error_message = str(e)
        print(f"Error generating image: {error_message}")
        
        # Provide user-friendly error messages
        if 'api_key' in error_message.lower():
            error_message = 'Invalid API key. Please check your OpenAI API configuration.'
        elif 'quota' in error_message.lower():
            error_message = 'API quota exceeded. Please check your OpenAI account.'
        elif 'content_policy' in error_message.lower():
            error_message = 'The prompt was rejected by content policy. Please modify your prompt.'
        
        return {
            'success': False,
            'error': error_message
        }


def enhance_prompt(original_prompt, max_tokens=150):
    """
    Use GPT-4 to enhance and improve the image generation prompt
    
    Args:
        original_prompt (str): The original user prompt
        max_tokens (int): Maximum tokens for the enhanced prompt
    
    Returns:
        str: Enhanced prompt or None if failed
    """
    try:
        # Validate API key
        if not os.getenv('OPENAI_API_KEY'):
            print("OpenAI API key not configured")
            return None
        
        system_message = """You are an expert at writing prompts for DALL-E 3 image generation.
Your task is to enhance user prompts to create more detailed, vivid, and effective prompts
that will generate better images. Add artistic details, lighting, composition, and style
elements while preserving the user's core intent. Keep the enhanced prompt concise but descriptive.
Return ONLY the enhanced prompt, nothing else."""
        
        response = client.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": system_message},
                {"role": "user", "content": f"Enhance this image prompt: {original_prompt}"}
            ],
            max_tokens=max_tokens,
            temperature=0.7
        )
        
        enhanced_prompt = response.choices[0].message.content.strip()
        return enhanced_prompt
        
    except Exception as e:
        print(f"Error enhancing prompt: {e}")
        return None


def analyze_image_with_gpt(image_url):
    """
    Analyze an image using GPT-4 Vision (optional feature)
    
    Args:
        image_url (str): URL of the image to analyze
    
    Returns:
        str: Description of the image or None if failed
    """
    try:
        if not os.getenv('OPENAI_API_KEY'):
            return None
        
        response = client.chat.completions.create(
            model="gpt-4-vision-preview",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": "Describe this image in detail, including style, composition, colors, and mood."
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": image_url
                            }
                        }
                    ]
                }
            ],
            max_tokens=300
        )
        
        return response.choices[0].message.content
        
    except Exception as e:
        print(f"Error analyzing image: {e}")
        return None
