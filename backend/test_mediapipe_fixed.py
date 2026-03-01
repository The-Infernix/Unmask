import sys
import subprocess

print("=" * 50)
print("MediaPipe Installation Test")
print("=" * 50)

# Check Python version
print(f"Python version: {sys.version}")
print()

# Try to import mediapipe
try:
    import mediapipe as mp
    print(f"✅ MediaPipe imported successfully")
    print(f"   Version: {mp.__version__}")
    print(f"   Location: {mp.__file__}")
    
    # Check available modules
    print(f"\nAvailable modules in mediapipe:")
    print(f"- solutions: {'✅' if hasattr(mp, 'solutions') else '❌'}")
    print(f"- python: {'✅' if hasattr(mp, 'python') else '❌'}")
    
    # Try to initialize face mesh
    print(f"\nTrying to initialize FaceMesh...")
    face_mesh = mp.solutions.face_mesh.FaceMesh(
        static_image_mode=True,
        max_num_faces=1,
        min_detection_confidence=0.5
    )
    print("✅ FaceMesh initialized successfully")
    
except ImportError as e:
    print(f"❌ Failed to import mediapipe: {e}")
    
    # Suggest installation
    print("\nAttempting to install mediapipe...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "mediapipe"])
    
except Exception as e:
    print(f"❌ Error: {e}")

print("\n" + "=" * 50)