// Deepfake Defender Content Script

let detectionActive = false;
let frameCaptureInterval = null;
let apiEndpoint = "http://localhost:8000/analyze-frame";
let stats = {
    framesAnalyzed: 0,
    threatsFound: 0,
    confidenceHistory: []
};

// Create overlay UI
function createOverlay() {
    const overlay = document.createElement('div');
    overlay.id = 'deepfake-defender-overlay';
    overlay.innerHTML = `
        <div class="dfd-container">
            <div class="dfd-header">
                <div class="dfd-title">
                    <span class="dfd-icon">🛡️</span>
                    <span>Deepfake Defender</span>
                </div>
                <button class="dfd-close" id="dfd-close">×</button>
            </div>
            <div class="dfd-content">
                <div class="dfd-status-row">
                    <span class="dfd-label">Status:</span>
                    <span class="dfd-status" id="dfd-status">Analyzing...</span>
                </div>
                <div class="dfd-meter-container">
                    <div class="dfd-meter">
                        <div class="dfd-meter-fill" id="dfd-meter-fill"></div>
                    </div>
                    <div class="dfd-score" id="dfd-score">0%</div>
                </div>
                <div class="dfd-signals">
                    <div class="dfd-signal">
                        <span>Blink Analysis:</span>
                        <span class="dfd-signal-value" id="dfd-blink">0%</span>
                    </div>
                    <div class="dfd-signal">
                        <span>Visual Artifacts:</span>
                        <span class="dfd-signal-value" id="dfd-visual">0%</span>
                    </div>
                </div>
                <div class="dfd-footer">
                    <span class="dfd-time" id="dfd-time"></span>
                    <span class="dfd-badge">⚡ AMD</span>
                </div>
            </div>
        </div>
    `;
    
    document.body.appendChild(overlay);
    
    // Add close button handler
    document.getElementById('dfd-close').onclick = () => {
        overlay.style.display = 'none';
    };
    
    return overlay;
}

// Capture video frame
async function captureFrame() {
    const videos = document.querySelectorAll('video');
    if (videos.length === 0) return null;
    
    // Find the largest video (likely the active speaker)
    let targetVideo = null;
    let maxArea = 0;
    
    videos.forEach(video => {
        if (video.videoWidth && video.videoHeight && video.readyState >= 2) {
            const area = video.videoWidth * video.videoHeight;
            if (area > maxArea) {
                maxArea = area;
                targetVideo = video;
            }
        }
    });
    
    if (!targetVideo) return null;
    
    // Create canvas and capture frame
    const canvas = document.createElement('canvas');
    canvas.width = targetVideo.videoWidth;
    canvas.height = targetVideo.videoHeight;
    
    const ctx = canvas.getContext('2d');
    ctx.drawImage(targetVideo, 0, 0, canvas.width, canvas.height);
    
    // Convert to blob
    return new Promise(resolve => {
        canvas.toBlob(blob => {
            resolve(blob);
        }, 'image/jpeg', 0.7);
    });
}

// Send frame to API
async function analyzeFrame(frameBlob) {
    const formData = new FormData();
    formData.append('file', frameBlob, 'frame.jpg');
    
    try {
        const response = await fetch(apiEndpoint, {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            throw new Error(`API error: ${response.status}`);
        }
        
        const result = await response.json();
        return result;
        
    } catch (error) {
        console.error('Analysis failed:', error);
        return null;
    }
}

// Update overlay with results
function updateUI(result) {
    let overlay = document.getElementById('deepfake-defender-overlay');
    if (!overlay) {
        overlay = createOverlay();
    }
    overlay.style.display = 'block';
    
    const statusEl = document.getElementById('dfd-status');
    const meterFill = document.getElementById('dfd-meter-fill');
    const scoreEl = document.getElementById('dfd-score');
    const blinkEl = document.getElementById('dfd-blink');
    const visualEl = document.getElementById('dfd-visual');
    const timeEl = document.getElementById('dfd-time');
    
    if (result.error) {
        statusEl.textContent = 'Error: ' + result.error;
        statusEl.style.color = 'orange';
        return;
    }
    
    // Update stats
    stats.framesAnalyzed++;
    if (result.is_deepfake) {
        stats.threatsFound++;
    }
    stats.confidenceHistory.push(result.confidence);
    if (stats.confidenceHistory.length > 10) {
        stats.confidenceHistory.shift();
    }
    
    // Update UI elements
    const confidence = result.confidence;
    scoreEl.textContent = confidence + '%';
    meterFill.style.width = confidence + '%';
    
    // Color based on confidence
    if (result.is_deepfake) {
        statusEl.textContent = '⚠️ DEEPFAKE DETECTED!';
        statusEl.style.color = '#ff4444';
        meterFill.style.background = 'linear-gradient(90deg, #ff4444, #ff0000)';
        
        // Play warning sound
        try {
            const audio = new Audio(chrome.runtime.getURL('warning.mp3'));
            audio.volume = 0.5;
            audio.play();
        } catch (e) {
            console.log('Audio play failed:', e);
        }
    } else {
        statusEl.textContent = '✅ Real person detected';
        statusEl.style.color = '#00ff88';
        meterFill.style.background = 'linear-gradient(90deg, #00ff88, #00cc88)';
    }
    
    // Update signal scores
    if (result.signals) {
        blinkEl.textContent = result.signals.blink_analysis + '%';
        visualEl.textContent = result.signals.visual_artifacts + '%';
    }
    
    // Update time
    timeEl.textContent = `${result.inference_time_ms}ms on ${result.device_used}`;
}

// Detection loop
async function detectionLoop() {
    if (!detectionActive) return;
    
    try {
        const frame = await captureFrame();
        if (frame) {
            const result = await analyzeFrame(frame);
            if (result && result.success) {
                updateUI(result);
            }
        }
    } catch (error) {
        console.error('Detection loop error:', error);
    }
    
    // Schedule next analysis
    setTimeout(detectionLoop, 2000);
}

// Start detection
function startDetection() {
    if (detectionActive) return;
    
    detectionActive = true;
    console.log('Deepfake Defender: Detection started');
    
    // Start the detection loop
    detectionLoop();
}

// Stop detection
function stopDetection() {
    detectionActive = false;
    
    const overlay = document.getElementById('deepfake-defender-overlay');
    if (overlay) {
        overlay.style.display = 'none';
    }
    
    console.log('Deepfake Defender: Detection stopped');
}

// Get average confidence
function getAverageConfidence() {
    if (stats.confidenceHistory.length === 0) return 0;
    const sum = stats.confidenceHistory.reduce((a, b) => a + b, 0);
    return Math.round(sum / stats.confidenceHistory.length);
}

// Listen for messages from popup
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.action === 'start') {
        startDetection();
        sendResponse({ status: 'started' });
    } else if (request.action === 'stop') {
        stopDetection();
        sendResponse({ status: 'stopped' });
    } else if (request.action === 'getState') {
        sendResponse({ active: detectionActive });
    } else if (request.action === 'getStats') {
        sendResponse({
            framesAnalyzed: stats.framesAnalyzed,
            threatsFound: stats.threatsFound,
            averageConfidence: getAverageConfidence()
        });
    }
    return true;
});

// Auto-start if we're on a video call page
if (window.location.href.includes('meet.google.com') || 
    window.location.href.includes('zoom.us') ||
    window.location.href.includes('teams.microsoft.com')) {
    // Wait a bit for videos to load
    setTimeout(startDetection, 3000);
}