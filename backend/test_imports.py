import sys
import os

print("Current directory:", os.getcwd())
print("Python path:", sys.path)

try:
    from utils.blink_detector import BlinkDetector
    print("✓ Successfully imported BlinkDetector")
except Exception as e:
    print("✗ Failed to import BlinkDetector:", e)

try:
    from utils.deepfake_cnn import DeepfakeCNN
    print("✓ Successfully imported DeepfakeCNN")
except Exception as e:
    print("✗ Failed to import DeepfakeCNN:", e)

print("\nTesting file structure:")
print("Contents of utils directory:")
if os.path.exists("utils"):
    print(os.listdir("utils"))
else:
    print("utils directory not found!")