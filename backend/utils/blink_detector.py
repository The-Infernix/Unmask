import cv2
import numpy as np
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BlinkDetector:
    def __init__(self):
        # Initialize common attributes first
        self.ear_history = []
        self.eye_detected_history = []
        self.history_length = 30  # Define this at the class level
        self.use_fallback = False
        
        try:
            # Try to initialize MediaPipe
            import mediapipe as mp
            from mediapipe.python.solutions import face_mesh as mp_face_mesh
            
            self.face_mesh = mp_face_mesh.FaceMesh(
                static_image_mode=True,
                max_num_faces=1,
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5
            )
            
            # Eye landmark indices
            self.LEFT_EYE = [33, 160, 158, 133, 153, 144]
            self.RIGHT_EYE = [362, 385, 387, 263, 373, 380]
            
            logger.info(f"✅ BlinkDetector initialized with MediaPipe")
            self.use_fallback = False
            
        except Exception as e:
            logger.warning(f"MediaPipe initialization failed: {e}, using OpenCV fallback")
            self._init_fallback()
    
    def _init_fallback(self):
        """Initialize fallback detector using OpenCV"""
        self.use_fallback = True
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        self.eye_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_eye.xml'
        )
        # Reset history for fallback
        self.eye_detected_history = []
        logger.info("✅ Fallback detector initialized")
    
    def calculate_ear(self, landmarks, eye_indices, image_width, image_height):
        """Calculate Eye Aspect Ratio (EAR)"""
        try:
            eye_points = []
            for idx in eye_indices:
                landmark = landmarks.landmark[idx]
                x = int(landmark.x * image_width)
                y = int(landmark.y * image_height)
                eye_points.append((x, y))
            
            # Compute distances
            v1 = np.linalg.norm(np.array(eye_points[1]) - np.array(eye_points[5]))
            v2 = np.linalg.norm(np.array(eye_points[2]) - np.array(eye_points[4]))
            h = np.linalg.norm(np.array(eye_points[0]) - np.array(eye_points[3]))
            
            if h < 0.001:
                return 0.3
                
            ear = (v1 + v2) / (2.0 * h)
            return ear
        except Exception as e:
            logger.debug(f"EAR calculation error: {e}")
            return 0.3
    
    def analyze_frame_mediapipe(self, frame):
        """Analyze frame using MediaPipe"""
        try:
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w = frame.shape[:2]
            
            results = self.face_mesh.process(rgb_frame)
            
            if not results.multi_face_landmarks:
                logger.debug("No face detected")
                return 0.5
            
            landmarks = results.multi_face_landmarks[0]
            
            left_ear = self.calculate_ear(landmarks, self.LEFT_EYE, w, h)
            right_ear = self.calculate_ear(landmarks, self.RIGHT_EYE, w, h)
            avg_ear = (left_ear + right_ear) / 2.0
            
            # Use the class-level history_length
            self.ear_history.append(avg_ear)
            if len(self.ear_history) > self.history_length:
                self.ear_history.pop(0)
            
            if len(self.ear_history) < 10:
                return 0.5
            
            ear_variance = np.var(self.ear_history)
            optimal_variance = 0.01
            
            variance_score = 1.0 - min(abs(ear_variance - optimal_variance) / optimal_variance, 1.0)
            ear_normality = 1.0 - abs(avg_ear - 0.35) / 0.15
            ear_normality = max(0, min(1, ear_normality))
            
            blink_score = 1.0 - (0.5 * variance_score + 0.5 * ear_normality)
            blink_score = max(0, min(1, blink_score))
            
            return blink_score
            
        except Exception as e:
            logger.error(f"MediaPipe analysis error: {e}")
            return 0.5
    
    def analyze_frame_fallback(self, frame):
        """Fallback method using OpenCV"""
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Detect faces
            faces = self.face_cascade.detectMultiScale(gray, 1.3, 5)
            
            if len(faces) == 0:
                # No face detected - return neutral score
                return 0.5
            
            # Process first face
            x, y, w, h = faces[0]
            roi_gray = gray[y:y+h, x:x+w]
            
            # Detect eyes
            eyes = self.eye_cascade.detectMultiScale(roi_gray)
            eyes_detected = len(eyes)
            
            # Track eye detection (1 if eyes detected, 0 if not)
            self.eye_detected_history.append(1 if eyes_detected >= 2 else 0)
            
            # Use the class-level history_length
            if len(self.eye_detected_history) > self.history_length:
                self.eye_detected_history.pop(0)
            
            # Need minimum data
            if len(self.eye_detected_history) < 10:
                return 0.5
            
            # Calculate statistics
            detection_rate = np.mean(self.eye_detected_history)
            detection_variance = np.var(self.eye_detected_history)
            
            # Analyze patterns
            # Normal: detection_rate ~0.8-0.9 (eyes open most of the time)
            #        variance ~0.1-0.2 (natural variation)
            
            # Score based on multiple factors
            rate_score = 1.0 - abs(detection_rate - 0.85) / 0.85
            variance_score = 1.0 - min(abs(detection_variance - 0.15) / 0.15, 1.0)
            
            # Combine scores
            blink_score = 1.0 - (0.6 * rate_score + 0.4 * variance_score)
            
            # Ensure score is between 0 and 1
            blink_score = max(0, min(1, blink_score))
            
            logger.debug(f"Fallback analysis - Score: {blink_score:.3f}")
            return blink_score
            
        except Exception as e:
            logger.error(f"Fallback analysis error: {e}")
            return 0.5
    
    def analyze_frame(self, frame):
        """Main analyze method"""
        if self.use_fallback:
            return self.analyze_frame_fallback(frame)
        else:
            return self.analyze_frame_mediapipe(frame)