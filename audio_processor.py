"""audio_processor.py - The Analyst
Extracts molecular audio data with global normalization and state-aware segmentation.
"""

import librosa
import numpy as np
import hashlib
from typing import Dict, List, Tuple


def extract_molecular_audio_data(
    file_path: str,
    start_time: float,
    target_duration: float,
    lyrics_map: List[Dict]
) -> Dict:
    """
    Extract audio features at 1FPS resolution with global normalization.
    
    Args:
        file_path: Path to the audio file
        start_time: Start time in seconds
        target_duration: Duration to analyze in seconds
        lyrics_map: List of dicts with 'timestamp' and 'text' keys
    
    Returns:
        Dict containing timeline data with normalized features and segment IDs
    """
    # Load audio file
    y, sr = librosa.load(file_path, sr=None, offset=start_time, duration=target_duration)
    
    # Calculate total duration
    total_duration = librosa.get_duration(y=y, sr=sr)
    
    # Step 1: Extract features at 1FPS resolution
    hop_length = sr  # 1 second worth of samples for 1FPS
    
    # RMS Energy (Root Mean Square)
    rms = librosa.feature.rms(y=y, hop_length=hop_length)[0]
    
    # Spectral Centroid (brightness/timbre)
    spectral_centroid = librosa.feature.spectral_centroid(y=y, sr=sr, hop_length=hop_length)[0]
    
    # Beat frames
    try:
        tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr, hop_length=hop_length)
        # Ensure tempo is a scalar
        if isinstance(tempo, np.ndarray):
            tempo = float(tempo[0]) if len(tempo) > 0 else 120.0
        else:
            tempo = float(tempo)
    except Exception as e:
        print(f"Warning: Beat tracking failed: {e}. Using default tempo.")
        tempo = 120.0
        beat_frames = np.array([])
    
    # Convert beat frames to time
    beat_times = librosa.frames_to_time(beat_frames, sr=sr, hop_length=hop_length)
    
    # Ensure all arrays have the same length (1FPS)
    num_frames = int(np.ceil(total_duration))
    
    # Pad or trim arrays to match num_frames
    def pad_or_trim(arr, target_length):
        if len(arr) < target_length:
            return np.pad(arr, (0, target_length - len(arr)), mode='edge')
        return arr[:target_length]
    
    rms = pad_or_trim(rms, num_frames)
    spectral_centroid = pad_or_trim(spectral_centroid, num_frames)
    
    # Step 2: Global Normalization (fixing lo-fi vs hi-fi issue)
    # Calculate min and max across entire song
    rms_min, rms_max = rms.min(), rms.max()
    centroid_min, centroid_max = spectral_centroid.min(), spectral_centroid.max()
    
    # Normalize to 0.0 - 1.0 range
    if rms_max > rms_min:
        rms_normalized = (rms - rms_min) / (rms_max - rms_min)
    else:
        rms_normalized = np.zeros_like(rms)
    
    if centroid_max > centroid_min:
        centroid_normalized = (spectral_centroid - centroid_min) / (centroid_max - centroid_min)
    else:
        centroid_normalized = np.zeros_like(spectral_centroid)
    
    # Step 3: Assign states
    timeline_data = []
    
    for i in range(num_frames):
        current_time = start_time + i
        energy_val = float(rms_normalized[i])
        centroid_val = float(centroid_normalized[i])
        
        # Intensity classification
        if energy_val > 0.7:
            intensity = "CLIMAX"
        elif energy_val > 0.3:
            intensity = "GROOVE"
        else:
            intensity = "AMBIENT"
        
        # Timbre classification
        timbre = "BRIGHT" if centroid_val > 0.5 else "WARM"
        
        # Check if this frame has a beat
        has_beat = any(abs(bt - i) < 0.5 for bt in beat_times)
        
        # Find lyrics for this timestamp
        current_lyric = ""
        for lyric_entry in lyrics_map:
            if abs(lyric_entry.get('timestamp', 0) - current_time) < 0.5:
                current_lyric = lyric_entry.get('text', '')
                break
        
        timeline_data.append({
            'second': current_time,
            'energy_val': energy_val,
            'centroid_val': centroid_val,
            'intensity': intensity,
            'timbre': timbre,
            'has_beat': has_beat,
            'lyric': current_lyric
        })
    
    # Step 4: Segmentation - Group into 4-second blocks with MD5 hash
    block_size = 4
    for i in range(0, len(timeline_data), block_size):
        block = timeline_data[i:i + block_size]
        
        # Collect block characteristics for hashing
        block_lyrics = " ".join([frame['lyric'] for frame in block])
        block_intensity = block[0]['intensity'] if block else "AMBIENT"
        block_timbre = block[0]['timbre'] if block else "WARM"
        
        # Generate MD5 hash
        hash_input = f"{block_lyrics}_{block_intensity}_{block_timbre}"
        segment_id = hashlib.md5(hash_input.encode()).hexdigest()[:16]
        
        # Assign segment_id to all frames in this block
        for frame in block:
            frame['segment_id'] = segment_id
    
    return {
        'timeline': timeline_data,
        'tempo': float(tempo),
        'total_duration': total_duration,
        'num_frames': num_frames
    }
