import requests
import cv2
import numpy as np

def test_image(image_path):
    # Load and send image
    img = cv2.imread(image_path)
    _, img_encoded = cv2.imencode('.jpg', img)
    
    files = {'file': ('test.jpg', img_encoded.tobytes(), 'image/jpeg')}
    response = requests.post('http://localhost:8000/analyze-frame', files=files)
    
    result = response.json()
    print(f"Image: {image_path}")
    print(f"Deepfake: {result['is_deepfake']}")
    print(f"Confidence: {result['confidence']}% ({result.get('confidence_level', 'N/A')})")
    print(f"Signals: {result['signals']}")
    print("-" * 50)

# Test with a real image
test_image('C:/Users/saisr/Downloads/Latest passport.jpg')  # Add a real photo

# Test with a screenshot
test_image('C:/Users/saisr/Downloads/Latest passport.jpg')  # Add a screenshot