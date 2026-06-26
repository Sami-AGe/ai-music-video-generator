"""main.py - The Orchestrator
FastAPI application for AI Music Video Generator with cache optimization.
"""

import os
import json
import random
import tempfile
from pathlib import Path
from typing import List, Dict
from fastapi import FastAPI, UploadFile, Form, APIRouter
from fastapi.responses import JSONResponse, HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Import our custom modules
from audio_processor import extract_molecular_audio_data
from interpreter import build_semantic_prompts
from director import get_ai_director_storyboard
from generator import generate_sketch_from_prompt

# Load environment variables
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Create the main app
app = FastAPI(title="AI Music Video Generator")

# Create a router with /api prefix
api_router = APIRouter(prefix="/api")

# Global cache memory
shot_cache: Dict[str, str] = {}  # segment_id -> filename
seed_cache: Dict[str, int] = {}  # segment_id -> seed

# Output directory
OUTPUT_DIR = Path("/app/backend/generated_frames")
OUTPUT_DIR.mkdir(exist_ok=True, parents=True)


@api_router.get("/")
async def root():
    """Health check endpoint."""
    return {
        "message": "AI Music Video Generator API",
        "status": "operational",
        "cache_stats": {
            "cached_segments": len(shot_cache),
            "unique_seeds": len(seed_cache)
        }
    }


@api_router.post("/generate-movie/")
async def generate_movie(
    file: UploadFile,
    theme: str = Form(...),
    lyrics_data: str = Form("[]")
):
    """
    Generate a music video from an MP3 file.
    
    Args:
        file: MP3 audio file
        theme: Overall theme/concept for the video
        lyrics_data: JSON string of lyrics with timestamps
    
    Returns:
        JSON with generated frame filenames and metadata
    """
    temp_audio_path = None
    
    try:
        # Parse lyrics_data with try/except block
        try:
            lyrics_list = json.loads(lyrics_data)
            if not isinstance(lyrics_list, list):
                lyrics_list = []
        except (json.JSONDecodeError, TypeError):
            print("Warning: Could not parse lyrics_data, using empty list")
            lyrics_list = []
        
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_audio_path = temp_file.name
        
        print(f"Processing audio file: {file.filename}")
        print(f"Theme: {theme}")
        print(f"Lyrics entries: {len(lyrics_list)}")
        
        # Step 1: Extract audio features
        print("\n[1/4] Extracting audio features...")
        audio_payload = extract_molecular_audio_data(
            file_path=temp_audio_path,
            start_time=0,
            target_duration=None,  # Process entire file
            lyrics_map=lyrics_list
        )
        print(f"Extracted {audio_payload['num_frames']} frames at 1FPS")
        
        # Step 2: Build semantic prompts
        print("\n[2/4] Building semantic prompts...")
        semantic_frames = build_semantic_prompts(
            audio_payload=audio_payload,
            lyrics_data=lyrics_list
        )
        print(f"Built {len(semantic_frames)} semantic frames")
        
        # Step 3: Get AI director storyboard
        print("\n[3/4] Generating AI storyboard...")
        storyboard = get_ai_director_storyboard(
            theme_data=theme,
            semantic_frames=semantic_frames
        )
        print(f"Generated storyboard with {len(storyboard)} shots")
        
        # Step 4: Generate images with cache optimization
        print("\n[4/4] Generating images with cache optimization...")
        generated_files = []
        cache_hits = 0
        new_generations = 0
        
        for idx, frame in enumerate(storyboard):
            segment_id = frame['segment_id']
            visual_description = frame['visual_description']
            
            # Check cache
            if segment_id in shot_cache:
                # Cache hit - reuse existing image
                cached_filename = shot_cache[segment_id]
                generated_files.append({
                    'frame_number': idx,
                    'second': frame['second'],
                    'segment_id': segment_id,
                    'filename': cached_filename,
                    'visual_description': visual_description,
                    'cached': True
                })
                cache_hits += 1
                print(f"  Frame {idx}: CACHE HIT (segment {segment_id[:8]}...)")
            else:
                # Cache miss - generate new image
                # Assign and lock a seed for this segment
                if segment_id not in seed_cache:
                    seed_cache[segment_id] = random.randint(0, 999999)
                
                seed = seed_cache[segment_id]
                output_filename = OUTPUT_DIR / f"frame_{idx:04d}_seg_{segment_id[:8]}.jpg"
                
                # Generate image
                success = generate_sketch_from_prompt(
                    prompt_text=visual_description,
                    output_filename=str(output_filename),
                    seed=seed
                )
                
                if success:
                    # Cache the result
                    shot_cache[segment_id] = str(output_filename)
                    generated_files.append({
                        'frame_number': idx,
                        'second': frame['second'],
                        'segment_id': segment_id,
                        'filename': str(output_filename),
                        'visual_description': visual_description,
                        'seed': seed,
                        'cached': False
                    })
                    new_generations += 1
                    print(f"  Frame {idx}: GENERATED (segment {segment_id[:8]}..., seed {seed})")
                else:
                    print(f"  Frame {idx}: FAILED to generate")
        
        # Summary
        print(f"\n✓ Generation complete!")
        print(f"  Total frames: {len(generated_files)}")
        print(f"  Cache hits: {cache_hits}")
        print(f"  New generations: {new_generations}")
        if generated_files and len(generated_files) > 0:
            cost_savings = cache_hits / len(generated_files) * 100
            print(f"  Cost savings: {cost_savings:.1f}%")
        else:
            cost_savings = 0
            print(f"  Cost savings: N/A (no frames generated)")

        
        return {
            "status": "success",
            "theme": theme,
            "total_frames": len(generated_files),
            "cache_hits": cache_hits,
            "new_generations": new_generations,
            "cost_savings_percent": round(cache_hits / len(generated_files) * 100, 2) if generated_files else 0,
            "frames": generated_files,
            "audio_metadata": {
                "duration": audio_payload['total_duration'],
                "tempo": audio_payload['tempo'],
                "num_frames": audio_payload['num_frames']
            }
        }
        
    except Exception as e:
        print(f"Error during generation: {e}")
        import traceback
        traceback.print_exc()
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": str(e)
            }
        )
    
    finally:
        # Cleanup temporary file
        if temp_audio_path and os.path.exists(temp_audio_path):
            try:
                os.unlink(temp_audio_path)
            except:
                pass


@api_router.get("/cache-stats/")
async def get_cache_stats():
    """Get current cache statistics."""
    return {
        "shot_cache_size": len(shot_cache),
        "seed_cache_size": len(seed_cache),
        "cached_segments": list(shot_cache.keys()),
        "total_unique_seeds": len(seed_cache)
    }


@api_router.post("/clear-cache/")
async def clear_cache():
    """Clear all caches."""
    global shot_cache, seed_cache
    shot_cache.clear()
    seed_cache.clear()
    return {
        "status": "success",
        "message": "All caches cleared"
    }


# Include the router in the main app
app.include_router(api_router)

# Serve web interface at root
@app.get("/", response_class=HTMLResponse)
async def serve_web_interface():
    """Serve the web interface."""
    html_path = ROOT_DIR / "web_interface.html"
    if html_path.exists():
        with open(html_path, 'r', encoding='utf-8') as f:
            return f.read()
    return "<h1>Web interface not found</h1>"

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
