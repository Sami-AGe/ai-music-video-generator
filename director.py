"""director.py - The Director
Uses Groq LLM to generate AI-directed storyboard descriptions.
"""

import os
from typing import Dict, List
from groq import Groq


def get_ai_director_storyboard(
    theme_data: str,
    semantic_frames: List[Dict]
) -> List[Dict]:
    """
    Generate AI storyboard using Groq LLM.
    
    Args:
        theme_data: Overall theme/concept for the video
        semantic_frames: Output from build_semantic_prompts
    
    Returns:
        List of frames with added 'visual_description' field
    """
    # Initialize Groq client
    api_key = os.environ.get('GROQ_API_KEY')
    if not api_key:
        raise ValueError("GROQ_API_KEY not found in environment variables")
    
    client = Groq(api_key=api_key)
    
    # Track last segment for continuity
    last_segment_id = None
    last_visual_description = None
    
    storyboard_frames = []
    
    for frame in semantic_frames:
        segment_id = frame['segment_id']
        intensity = frame['intensity']
        timbre = frame['timbre']
        lyric = frame['lyric']
        has_beat = frame['has_beat']
        
        # Check if this is a new shot
        is_new_shot = (segment_id != last_segment_id)
        
        # Build context for LLM
        context_parts = [
            f"Theme: {theme_data}",
            f"Current segment: {segment_id}",
            f"Is new shot: {is_new_shot}",
            f"Intensity: {intensity}",
            f"Timbre: {timbre}",
            f"Beat present: {has_beat}",
            f"Lyric: {lyric}"
        ]
        
        if not is_new_shot and last_visual_description:
            context_parts.append(f"Previous visual: {last_visual_description}")
        
        context = "\n".join(context_parts)
        
        # System prompt with strict instructions
        system_prompt = (
            "You are a music video director. Output ONLY a 5-8 word visual description. "
            "No quotes, no punctuation at the end, just the description.\n\n"
            "Rules:\n"
            "- If is_new_shot is True: describe a FRESH scene/angle/composition\n"
            "- If is_new_shot is False: EVOLVE the previous visual, maintain subject continuity\n"
            "- Map timbre to lighting: BRIGHT = vivid/sharp light, WARM = soft/cozy light\n"
            "- If intensity is CLIMAX: add dramatic movement or energy\n"
            "- If intensity is GROOVE: add rhythmic movement\n"
            "- If intensity is AMBIENT: use calm, slow motion\n"
            "- Keep it cinematic and coherent with the theme"
        )
        
        # Call Groq API
        try:
            chat_completion = client.chat.completions.create(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": context}
                ],
                model="llama-3.1-8b-instant",
                temperature=0.4,
                max_tokens=50
            )
            
            visual_description = chat_completion.choices[0].message.content.strip()
            # Remove quotes if present
            visual_description = visual_description.strip('"').strip("'").strip()
            
        except Exception as e:
            print(f"Error calling Groq API: {e}")
            # Fallback description
            if is_new_shot:
                visual_description = f"{intensity.lower()} scene with {timbre.lower()} lighting"
            else:
                visual_description = last_visual_description or "abstract visual scene"
        
        # Update frame with visual description
        frame_with_visual = frame.copy()
        frame_with_visual['visual_description'] = visual_description
        frame_with_visual['is_new_shot'] = is_new_shot
        
        storyboard_frames.append(frame_with_visual)
        
        # Update tracking variables
        last_segment_id = segment_id
        last_visual_description = visual_description
    
    return storyboard_frames
