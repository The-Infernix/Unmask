// DOM Elements
const statusLed = document.getElementById('status-led');
const statusText = document.getElementById('status-text');
const currentSite = document.getElementById('current-site');
const startBtn = document.getElementById('start-btn');
const stopBtn = document.getElementById('stop-btn');
const frameCount = document.getElementById('frame-count');
const threatCount = document.getElementById('threat-count');
const confidenceScore = document.getElementById('confidence-score');
const apiStatus = document.getElementById('api-status');

// State
let isActive = false;
let stats = {
    framesAnalyzed: 0,
    threatsFound: 0,
    totalConfidence: 0
};

// Check if we're on a video call site
async function checkCurrentSite() {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    const url = tab.url || '';
    
    if (url.includes('meet.google.com') || url.includes('zoom.us') || url.includes('teams.microsoft.com')) {
        currentSite.textContent = '✓ Video call detected';
        currentSite.style.color = '#00ff88';
        return true;
    } else {
        currentSite.textContent = '✗ Not on video call';
        currentSite.style.color = '#888';
        return false;
    }
}

// Check API health
async function checkAPIHealth() {
    try {
        const response = await fetch('http://localhost:8000/health');
        if (response.ok) {
            apiStatus.textContent = '🟢 Connected';
            apiStatus.style.color = '#00ff88';
            return true;
        }
    } catch (error) {
        console.log('API not reachable:', error);
    }
    apiStatus.textContent = '🔴 Disconnected';
    apiStatus.style.color = '#ff4444';
    return false;
}

// Update UI based on state
function updateUI(active) {
    if (active) {
        statusLed.className = 'led active';
        statusText.textContent = 'Active';
        statusText.style.color = '#00ff88';
    } else {
        statusLed.className = 'led';
        statusText.textContent = 'Inactive';
        statusText.style.color = '#888';
    }
}

// Start protection
async function startProtection() {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    
    try {
        await chrome.tabs.sendMessage(tab.id, { action: 'start' });
        isActive = true;
        updateUI(true);
        
        // Start polling for stats
        startPollingStats();
    } catch (error) {
        console.error('Failed to start protection:', error);
        alert('Please refresh the video call page and try again.');
    }
}

// Stop protection
async function stopProtection() {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    
    try {
        await chrome.tabs.sendMessage(tab.id, { action: 'stop' });
        isActive = false;
        updateUI(false);
        stopPollingStats();
    } catch (error) {
        console.error('Failed to stop protection:', error);
    }
}

// Poll for stats from content script
let statsInterval;
function startPollingStats() {
    statsInterval = setInterval(async () => {
        const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
        
        try {
            const response = await chrome.tabs.sendMessage(tab.id, { action: 'getStats' });
            if (response) {
                frameCount.textContent = response.framesAnalyzed || 0;
                threatCount.textContent = response.threatsFound || 0;
                if (response.averageConfidence) {
                    confidenceScore.textContent = response.averageConfidence + '%';
                }
            }
        } catch (error) {
            console.log('Stats polling error:', error);
        }
    }, 1000);
}

function stopPollingStats() {
    if (statsInterval) {
        clearInterval(statsInterval);
    }
}

// Event listeners
startBtn.addEventListener('click', startProtection);
stopBtn.addEventListener('click', stopProtection);

// Initialize
document.addEventListener('DOMContentLoaded', async () => {
    await checkCurrentSite();
    await checkAPIHealth();
    
    // Check current state from content script
    try {
        const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
        const response = await chrome.tabs.sendMessage(tab.id, { action: 'getState' });
        if (response && response.active) {
            isActive = true;
            updateUI(true);
            startPollingStats();
        }
    } catch (error) {
        // Content script not loaded yet
        console.log('Content script not ready');
    }
});