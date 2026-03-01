
import cv2
import numpy as np
import logging

logger = logging.getLogger(__name__)

class BlinkDetector:
    def __init__(self):
        try:
            # Initialize face cascade classifier
            self.face_cascade = cv2.CascadeClassifier(
                cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            )
            self.eye_cascade = cv2.CascadeClassifier(
                cv2.data.haarcascades + 'haarcascade_eye.xml'
            )
            
            # Store history
            self.eye_detected_history = []
            self.history_length = 30
            
            logger.info("Simple BlinkDetector initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize BlinkDetector: {e}")
            raise
    
    def analyze_frame(self, frame):
        """
        Simple blink detection using Haar cascades
        """
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Detect faces
            faces = self.face_cascade.detectMultiScale(gray, 1.3, 5)
            
            if len(faces) == 0:
                return 0.5
            
            eyes_detected = 0
            for (x, y, w, h) in faces:
                roi_gray = gray[y:y+h, x:x+w]
                
                # Detect eyes in face region
                eyes = self.eye_cascade.detectMultiScale(roi_gray)
                eyes_detected = len(eyes)
                
                # If we detected eyes, break after first face
                break
            
            # Track eye detection over time
            # 0 = no eyes (possibly blinking), 1 = eyes detected
            self.eye_detected_history.append(1 if eyes_detected >= 2 else 0)
            
            if len(self.eye_detected_history) > self.history_length:
                self.eye_detected_history.pop(0)
            
            if len(self.eye_detected_history) < 10:
                return 0.5
            
            # Calculate blink patterns
            # Deepfakes often have:
            # 1. Too regular eye detection (always detecting eyes or never)
            # 2. Unnatural blink frequency
            
            # Calculate variance in eye detection
            detection_rate = np.mean(self.eye_detected_history)
            
            # Normal should have some blinks (detection rate around 0.8-0.9)
            # Too high (always detecting eyes) or too low (never detecting eyes) is suspicious
            if detection_rate > 0.95:  # Almost always detecting eyes - suspicious
                return 0.8
            elif detection_rate < 0.5:  # Rarely detecting eyes - suspicious
                return 0.7
            else:
                # Normal range
                return 0.3
            
        except Exception as e:
            logger.error(f"Blink detection error: {e}")
            return 0.5