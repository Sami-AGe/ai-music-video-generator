"""interpreter.py - The Translator
Builds semantic prompts from audio data and lyrics.
"""

from typing import Dict, List


def build_semantic_prompts(
    audio_payload: Dict,
    lyrics_data: List[Dict]
) -> List[Dict]:
    """
    Build semantic prompts from audio timeline data.
    
    Args:
        audio_payload: Output from extract_molecular_audio_data
        lyrics_data: List of dicts with 'timestamp' and 'text' keys
    
    Returns:
        List of dicts with second, segment_id, hybrid_prompt, intensity, timbre
    """
    timeline = audio_payload.get('timeline', [])
    semantic_frames = []
    
    for frame in timeline:
        second = frame['second']
        segment_id = frame.get('segment_id', 'unknown')
        intensity = frame['intensity']
        timbre = frame['timbre']
        has_beat = frame['has_beat']
        energy_val = frame['energy_val']
        lyric = frame.get('lyric', '')
        
        # Force "No vocals are playing" if normalized energy < 0.2
        if energy_val < 0.2:
            lyric = "No vocals are playing"
        elif not lyric:
            # Find closest lyric in lyrics_data
            closest_lyric = ""
            min_diff = float('inf')
            for lyric_entry in lyrics_data:
                time_diff = abs(lyric_entry.get('timestamp', 0) - second)
                if time_diff < min_diff and time_diff < 2.0:  # Within 2 seconds
                    min_diff = time_diff
                    closest_lyric = lyric_entry.get('text', '')
            
            lyric = closest_lyric if closest_lyric else "No vocals are playing"
        
        # Build hybrid prompt
        beat_status = "on beat" if has_beat else "between beats"
        
        hybrid_prompt = (
            f"Intensity: {intensity}, "
            f"Timbre: {timbre}, "
            f"Beat: {beat_status}, "
            f"Lyric: {lyric}"
        )
        
        semantic_frames.append({
            'second': second,
            'segment_id': segment_id,
            'hybrid_prompt': hybrid_prompt,
            'intensity': intensity,
            'timbre': timbre,
            'lyric': lyric,
            'has_beat': has_beat
        })
    
    return semantic_frames
