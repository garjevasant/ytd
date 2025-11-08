// Global variables
let currentVideoId = null;
let progressInterval = null;

// DOM Elements
const videoUrl = document.getElementById('videoUrl');
const searchBtn = document.getElementById('searchBtn');
const videoSection = document.getElementById('videoSection');
const closeBtn = document.getElementById('closeBtn');
const downloadBtn = document.getElementById('downloadBtn');
const loadingOverlay = document.getElementById('loadingOverlay');
const progressContainer = document.getElementById('progressContainer');
const downloadComplete = document.getElementById('downloadComplete');
const saveBtn = document.getElementById('saveBtn');

// Counter Animation
function animateCounter(element) {
    const target = parseInt(element.getAttribute('data-target'));
    const duration = 2000;
    const step = target / (duration / 16);
    let current = 0;
    
    const updateCounter = () => {
        current += step;
        if (current < target) {
            element.textContent = Math.floor(current).toLocaleString();
            requestAnimationFrame(updateCounter);
        } else {
            element.textContent = target.toLocaleString();
        }
    };
    
    updateCounter();
}

// Initialize counters
document.addEventListener('DOMContentLoaded', () => {
    const counters = document.querySelectorAll('.counter');
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                animateCounter(entry.target);
                observer.unobserve(entry.target);
            }
        });
    });
    
    counters.forEach(counter => observer.observe(counter));
});

// Format duration
function formatDuration(seconds) {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = seconds % 60;
    
    if (hours > 0) {
        return `${hours}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
    }
    return `${minutes}:${secs.toString().padStart(2, '0')}`;
}

// Format views
function formatViews(views) {
    if (views >= 1000000) {
        return (views / 1000000).toFixed(1) + 'M';
    } else if (views >= 1000) {
        return (views / 1000).toFixed(1) + 'K';
    }
    return views;
}

// Show loading
function showLoading() {
    loadingOverlay.style.display = 'flex';
}

// Hide loading
function hideLoading() {
    loadingOverlay.style.display = 'none';
}

// Show error message
function showError(message) {
    alert('Error: ' + message);
}

// Get video info
async function getVideoInfo(url) {
    showLoading();
    
    try {
        const response = await fetch('/api/video-info', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ url })
        });
        
        const data = await response.json();
        hideLoading();
        
        if (data.success) {
            displayVideoInfo(data.data);
        } else {
            showError(data.error || 'Failed to fetch video information');
        }
    } catch (error) {
        hideLoading();
        showError('Network error. Please try again.');
        console.error('Error:', error);
    }
}

// Display video info
function displayVideoInfo(data) {
    // Set video details
    document.getElementById('videoThumbnail').src = data.thumbnail;
    document.getElementById('videoTitle').textContent = data.title;
    document.getElementById('videoAuthor').textContent = data.author;
    document.getElementById('videoViews').textContent = formatViews(data.views) + ' views';
    document.getElementById('videoDuration').textContent = formatDuration(data.duration);
    
    // Populate quality options
    const qualitySelect = document.getElementById('qualitySelect');
    qualitySelect.innerHTML = '<option value="highest">Highest Available</option>';
    
    if (data.video_qualities && data.video_qualities.length > 0) {
        data.video_qualities.forEach(quality => {
            const option = document.createElement('option');
            option.value = quality;
            option.textContent = quality;
            qualitySelect.appendChild(option);
        });
    }
    
    // Show video section
    videoSection.style.display = 'block';
    videoSection.scrollIntoView({ behavior: 'smooth', block: 'center' });
    
    // Reset progress
    progressContainer.style.display = 'none';
    downloadComplete.style.display = 'none';
}

// Start download
async function startDownload() {
    const url = videoUrl.value.trim();
    const format = document.querySelector('input[name="format"]:checked').value;
    const quality = document.getElementById('qualitySelect').value;
    
    showLoading();
    
    try {
        const response = await fetch('/api/download', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ url, format, quality })
        });
        
        const data = await response.json();
        hideLoading();
        
        if (data.success) {
            currentVideoId = data.video_id;
            showProgressBar();
            startProgressPolling();
        } else {
            showError(data.error || 'Failed to start download');
        }
    } catch (error) {
        hideLoading();
        showError('Network error. Please try again.');
        console.error('Error:', error);
    }
}

// Show progress bar
function showProgressBar() {
    progressContainer.style.display = 'block';
    downloadComplete.style.display = 'none';
    document.getElementById('progressFill').style.width = '0%';
    document.getElementById('progressPercent').textContent = '0%';
    document.getElementById('progressText').textContent = 'Preparing download...';
}

// Start progress polling
function startProgressPolling() {
    if (progressInterval) {
        clearInterval(progressInterval);
    }
    
    progressInterval = setInterval(checkProgress, 1000);
}

// Check download progress
async function checkProgress() {
    if (!currentVideoId) return;
    
    try {
        const response = await fetch(`/api/progress/${currentVideoId}`);
        const data = await response.json();
        
        if (data.status === 'downloading') {
            updateProgress(data.progress || 0);
        } else if (data.status === 'completed') {
            clearInterval(progressInterval);
            showDownloadComplete();
        } else if (data.status === 'error') {
            clearInterval(progressInterval);
            showError(data.message || 'Download failed');
            progressContainer.style.display = 'none';
        }
    } catch (error) {
        console.error('Error checking progress:', error);
    }
}

// Update progress
function updateProgress(progress) {
    const progressFill = document.getElementById('progressFill');
    const progressPercent = document.getElementById('progressPercent');
    const progressText = document.getElementById('progressText');
    
    progressFill.style.width = progress + '%';
    progressPercent.textContent = Math.round(progress) + '%';
    
    if (progress < 30) {
        progressText.textContent = 'Preparing download...';
    } else if (progress < 70) {
        progressText.textContent = 'Downloading video...';
    } else {
        progressText.textContent = 'Almost done...';
    }
}

// Show download complete
function showDownloadComplete() {
    progressContainer.style.display = 'none';
    downloadComplete.style.display = 'block';
}

// Save file
function saveFile() {
    if (currentVideoId) {
        window.location.href = `/api/download-file/${currentVideoId}`;
    }
}

// Event listeners
searchBtn.addEventListener('click', () => {
    const url = videoUrl.value.trim();
    if (!url) {
        showError('Please enter a YouTube URL');
        return;
    }
    
    if (!url.includes('youtube.com') && !url.includes('youtu.be')) {
        showError('Please enter a valid YouTube URL');
        return;
    }
    
    getVideoInfo(url);
});

videoUrl.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
        searchBtn.click();
    }
});

closeBtn.addEventListener('click', () => {
    videoSection.style.display = 'none';
    if (progressInterval) {
        clearInterval(progressInterval);
    }
});

downloadBtn.addEventListener('click', startDownload);
saveBtn.addEventListener('click', saveFile);

// Format selection change
document.querySelectorAll('input[name="format"]').forEach(radio => {
    radio.addEventListener('change', (e) => {
        const qualityGroup = document.getElementById('qualityGroup');
        const qualitySelect = document.getElementById('qualitySelect');
        
        if (e.target.value === 'audio') {
            qualitySelect.innerHTML = '<option value="highest">Best Quality</option>';
        } else {
            // Re-populate video qualities (would need to store them)
            qualitySelect.innerHTML = '<option value="highest">Highest Available</option>';
        }
    });
});

// Smooth scroll for navigation
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
        e.preventDefault();
        const target = document.querySelector(this.getAttribute('href'));
        if (target) {
            target.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    });
});

// Add paste event listener
videoUrl.addEventListener('paste', (e) => {
    setTimeout(() => {
        const url = videoUrl.value.trim();
        if (url && (url.includes('youtube.com') || url.includes('youtu.be'))) {
            // Auto-trigger search after paste (optional)
            // searchBtn.click();
        }
    }, 100);
});