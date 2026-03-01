import sys
import os

# Add the backend directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import numpy as np
import cv2
from PIL import Image
import io
import torch
import torch.nn as nn
from typing import Dict
import time

# Now import our modules
from utils.blink_detector import BlinkDetector
from utils.deepfake_cnn import DeepfakeCNN

app = FastAPI(title="Deepfake Defender API")

# Enable CORS for browser extension
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize detectors
print("Initializing Blink Detector...")
blink_detector = BlinkDetector()
print("✓ Blink Detector ready")

print("Initializing Deepfake CNN...")
deepfake_cnn = DeepfakeCNN()
print("✓ Deepfake CNN ready")

# Move model to AMD GPU if available
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Using device: {device}")
if torch.cuda.is_available():
    print(f"GPU: {torch.cuda.get_device_name(0)}")
    deepfake_cnn.model = deepfake_cnn.model.to(device)

@app.get("/")
async def root():
    return {
        "message": "Deepfake Defender API is running on AMD ROCm 🚀",
        "device": str(device),
        "status": "ready"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy", "device": str(device)}

@app.post("/analyze-frame")
async def analyze_frame(file: UploadFile = File(...)) -> Dict:
    """
    Analyze a single video frame for deepfake indicators
    """
    try:
        # Read and process image
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if frame is None:
            return {"error": "Could not decode image"}
            
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Run parallel detection
        start_time = time.time()
        
        # 1. Blink pattern analysis
        blink_score = blink_detector.analyze_frame(frame_rgb)
        
        # 2. CNN-based deepfake detection
        cnn_score = deepfake_cnn.predict(frame_rgb)
        
        # 3. Advanced fusion logic
        # Weight based on confidence of each signal
        blink_confidence = 0.7  # Blink detection is moderately reliable
        cnn_confidence = 0.8    # CNN is more reliable

        # Adjust weights based on scores
        if blink_score > 0.8 or blink_score < 0.2:
            # Extreme blink scores are more reliable
            blink_confidence = 0.85

        if cnn_score > 0.8 or cnn_score < 0.2:
            # Extreme CNN scores are more reliable
            cnn_confidence = 0.9

        # Normalize weights
        total_confidence = blink_confidence + cnn_confidence
        blink_weight = blink_confidence / total_confidence
        cnn_weight = cnn_confidence / total_confidence

        # Calculate final score
        final_score = (blink_weight * blink_score) + (cnn_weight * cnn_score)

        # Add a small random variation to make it more realistic
        # (remove in production)
        variation = np.random.normal(0, 0.02)
        final_score = max(0, min(1, final_score + variation))
                
        inference_time = time.time() - start_time
        
        # Determine result
        # Dynamic threshold based on score confidence
        if final_score > 0.7:
            is_deepfake = True
            confidence_level = "HIGH"
        elif final_score > 0.55:
            is_deepfake = True
            confidence_level = "MEDIUM"
        elif final_score < 0.3:
            is_deepfake = False
            confidence_level = "HIGH"
        elif final_score < 0.45:
            is_deepfake = False
            confidence_level = "MEDIUM"
        else:
            # Grey area - needs more analysis
            is_deepfake = final_score > 0.5
            confidence_level = "LOW"

        # Add to response
        return {
            "success": True,
            "is_deepfake": bool(is_deepfake),
            "confidence": round(final_score * 100, 2),
            "confidence_level": confidence_level,
            "signals": {
                "blink_analysis": round(blink_score * 100, 2),
                "visual_artifacts": round(cnn_score * 100, 2)
            },
            "inference_time_ms": round(inference_time * 1000, 2),
            "device_used": str(device)
        }
        confidence = final_score * 100
        
        return {
            "success": True,
            "is_deepfake": bool(is_deepfake),
            "confidence": round(confidence, 2),
            "signals": {
                "blink_analysis": round(blink_score * 100, 2),
                "visual_artifacts": round(cnn_score * 100, 2)
            },
            "inference_time_ms": round(inference_time * 1000, 2),
            "device_used": str(device)
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

if __name__ == "__main__":
    print("🚀 Starting Deepfake Defender API...")
    print(f"Python path: {sys.path}")
    uvicorn.run(app, host="0.0.0.0", port=8000)