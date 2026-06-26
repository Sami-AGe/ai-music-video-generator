"""
Test script for AI Music Video Generator
This script tests all modules individually to ensure they work correctly.
"""

import os
import sys
from pathlib import Path

# Add the backend directory to the path
sys.path.insert(0, str(Path(__file__).parent))


def test_imports():
    """Test if all modules can be imported."""
    print("=" * 60)
    print("TESTING MODULE IMPORTS")
    print("=" * 60)
    
    modules = [
        "audio_processor",
        "interpreter",
        "director",
        "generator",
        "main"
    ]
    
    all_ok = True
    for module_name in modules:
        try:
            __import__(module_name)
            print(f"✓ {module_name}.py imported successfully")
        except Exception as e:
            print(f"✗ Failed to import {module_name}: {e}")
            all_ok = False
    
    return all_ok


def test_env_variables():
    """Test if required environment variables are set."""
    print("\n" + "=" * 60)
    print("TESTING ENVIRONMENT VARIABLES")
    print("=" * 60)
    
    try:
        from dotenv import load_dotenv
        load_dotenv(Path(__file__).parent / '.env')
    except ImportError:
        print("✗ python-dotenv not installed")
        return False
    
    groq_key = os.environ.get('GROQ_API_KEY', '')
    stability_key = os.environ.get('STABILITY_API_KEY', '')
    
    groq_ok = True
    stability_ok = True
    
    if not groq_key or groq_key == "your_groq_api_key_here":
        print("✗ GROQ_API_KEY is not set or is using placeholder value")
        print("  Please update .env file with your actual Groq API key")
        print("  Get it from: https://console.groq.com/keys")
        groq_ok = False
    else:
        print(f"✓ GROQ_API_KEY is set (length: {len(groq_key)})")
    
    if not stability_key or stability_key == "your_stability_api_key_here":
        print("✗ STABILITY_API_KEY is not set or is using placeholder value")
        print("  Please update .env file with your actual Stability AI key")
        print("  Get it from: https://platform.stability.ai/account/keys")
        stability_ok = False
    else:
        print(f"✓ STABILITY_API_KEY is set (length: {len(stability_key)})")
    
    return groq_ok and stability_ok


def test_dependencies():
    """Test if all required dependencies are installed."""
    print("\n" + "=" * 60)
    print("TESTING DEPENDENCIES")
    print("=" * 60)
    
    dependencies = [
        ('fastapi', 'FastAPI'),
        ('uvicorn', 'Uvicorn'),
        ('librosa', 'Librosa'),
        ('groq', 'Groq'),
        ('numpy', 'NumPy'),
        ('requests', 'Requests'),
        ('soundfile', 'SoundFile'),
        ('dotenv', 'Python-dotenv')
    ]
    
    all_ok = True
    for module_name, display_name in dependencies:
        try:
            __import__(module_name)
            print(f"✓ {display_name} is installed")
        except ImportError:
            print(f"✗ {display_name} is NOT installed")
            print(f"  Install with: pip install {module_name}")
            all_ok = False
    
    return all_ok


def test_output_directory():
    """Test if output directory exists."""
    print("\n" + "=" * 60)
    print("TESTING OUTPUT DIRECTORY")
    print("=" * 60)
    
    output_dir = Path("/app/backend/generated_frames")
    if output_dir.exists() and output_dir.is_dir():
        print(f"✓ Output directory exists: {output_dir}")
        return True
    else:
        print(f"✗ Output directory does NOT exist: {output_dir}")
        print("  Creating directory...")
        try:
            output_dir.mkdir(exist_ok=True, parents=True)
            print("✓ Directory created successfully")
            return True
        except Exception as e:
            print(f"✗ Failed to create directory: {e}")
            return False


def test_api_health():
    """Test if the API is running and responding."""
    print("\n" + "=" * 60)
    print("TESTING API HEALTH")
    print("=" * 60)
    
    try:
        import requests
        response = requests.get("http://localhost:8001/api/", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print("✓ API is running and responding")
            print(f"  Status: {data.get('status')}")
            print(f"  Message: {data.get('message')}")
            return True
        else:
            print(f"✗ API returned status code: {response.status_code}")
            return False
    except Exception as e:
        print("✗ Cannot connect to API at http://localhost:8001/api/")
        print("  Make sure the server is running:")
        print("  uvicorn main:app --host 0.0.0.0 --port 8001 --reload")
        print(f"  Error: {e}")
        return False


def main():
    """Run all tests."""
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 10 + "AI MUSIC VIDEO GENERATOR TEST SUITE" + " " * 12 + "║")
    print("╚" + "=" * 58 + "╝")
    print()
    
    results = []
    
    # Run tests
    results.append(("Module Imports", test_imports()))
    results.append(("Dependencies", test_dependencies()))
    results.append(("Output Directory", test_output_directory()))
    results.append(("Environment Variables", test_env_variables()))
    results.append(("API Health", test_api_health()))
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status:8} - {test_name}")
    
    print("\n" + "-" * 60)
    print(f"Total: {passed}/{total} tests passed")
    print("-" * 60)
    
    if passed == total:
        print("\n🎉 All tests passed! Your system is ready to generate music videos!")
    else:
        print("\n⚠️  Some tests failed. Please fix the issues above before proceeding.")
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)