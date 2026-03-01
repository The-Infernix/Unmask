// Deepfake Defender Background Service Worker

console.log('Deepfake Defender background service worker started');

// Handle extension installation
chrome.runtime.onInstalled.addListener((details) => {
    if (details.reason === 'install') {
        console.log('Deepfake Defender installed');
        
        // Open onboarding page
        chrome.tabs.create({
            url: 'https://github.com/yourusername/deepfake-defender'
        });
    }
});

// Handle toolbar icon clicks
chrome.action.onClicked.addListener((tab) => {
    // Toggle the popup
    chrome.action.openPopup();
});

// Listen for messages from content scripts
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.type === 'log') {
        console.log(`[Content Script]: ${request.message}`);
    }
    
    if (request.type === 'error') {
        console.error(`[Content Script]: ${request.message}`);
    }
    
    return true;
});