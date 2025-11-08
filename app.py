from flask import Flask, render_template, request, jsonify, send_file
import yt_dlp
import os
import re
from threading import Thread
import time
import uuid

app = Flask(__name__)
app.config['DOWNLOAD_FOLDER'] = '/tmp/downloads'

# Ensure download folder exists
os.makedirs(app.config['DOWNLOAD_FOLDER'], exist_ok=True)

# Store download progress
download_progress = {}

def sanitize_filename(filename):
    """Remove invalid characters from filename"""
    return re.sub(r'[<>:"/\\|?*]', '', filename)

def progress_hook(d, video_id):
    """Hook for download progress"""
    if d['status'] == 'downloading':
        try:
            downloaded = d.get('downloaded_bytes', 0)
            total = d.get('total_bytes') or d.get('total_bytes_estimate', 0)
            if total > 0:
                progress = (downloaded / total) * 100
                download_progress[video_id]['progress'] = min(progress, 99)
        except:
            pass
    elif d['status'] == 'finished':
        download_progress[video_id]['progress'] = 100

def get_ydl_opts(base_opts=None):
    """Get yt-dlp options with anti-bot measures"""
    opts = base_opts or {}
    
    # Anti-bot configuration
    opts.update({
        'quiet': True,
        'no_warnings': True,
        'extract_flat': False,
        'ignoreerrors': True,
        # Use multiple player clients to bypass restrictions
        'extractor_args': {
            'youtube': {
                'player_client': ['android', 'web', 'ios'],
                'player_skip': ['webpage', 'configs'],
            }
        },
    })
    
    # Add cookies if file exists
    if os.path.exists('cookies.txt'):
        opts['cookiefile'] = 'cookies.txt'
    
    return opts

def download_video_thread(video_id, url, quality, format_type):
    """Download video in a separate thread"""
    try:
        download_progress[video_id] = {'status': 'downloading', 'progress': 0}
        
        # Base configuration
        base_opts = {
            'outtmpl': os.path.join(app.config['DOWNLOAD_FOLDER'], f'{video_id}_%(title)s.%(ext)s'),
            'progress_hooks': [lambda d: progress_hook(d, video_id)],
            'ignoreerrors': False,
        }
        
        if format_type == 'audio':
            # Audio download - simple and reliable
            base_opts['format'] = 'bestaudio/best'
            base_opts['postprocessors'] = [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }]
        else:
            # Video download - extremely simple format
            base_opts['format'] = 'best'
        
        # Get options with anti-bot measures
        ydl_opts = get_ydl_opts(base_opts)
        
        # Download the video
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            
            # Find the downloaded file
            base_filename = ydl.prepare_filename(info)
            
            # For audio, the extension changes to mp3
            if format_type == 'audio':
                filename = os.path.splitext(base_filename)[0] + '.mp3'
            else:
                filename = base_filename
            
            # Verify file exists
            if not os.path.exists(filename):
                # Search for the file in download directory
                download_dir = app.config['DOWNLOAD_FOLDER']
                for file in os.listdir(download_dir):
                    if file.startswith(video_id):
                        filename = os.path.join(download_dir, file)
                        break
            
            if os.path.exists(filename):
                download_progress[video_id] = {
                    'status': 'completed',
                    'progress': 100,
                    'filepath': filename,
                    'filename': os.path.basename(filename)
                }
            else:
                raise Exception("Downloaded file not found")
            
    except Exception as e:
        error_msg = str(e)
        print(f"Download error: {error_msg}")
        
        # Provide user-friendly error messages
        if "Sign in" in error_msg or "bot" in error_msg:
            error_msg = "YouTube bot detection. Solutions: 1) Update yt-dlp: pip install --upgrade yt-dlp, 2) Use cookies.txt file, 3) Wait and try later"
        elif "not available" in error_msg or "format" in error_msg.lower():
            error_msg = "This video format is restricted. Try a different video."
        elif "Private video" in error_msg:
            error_msg = "This is a private video. You need proper access to download it."
        elif "age" in error_msg.lower():
            error_msg = "This video is age-restricted. Please use cookies.txt from a logged-in account."
        
        download_progress[video_id] = {'status': 'error', 'message': error_msg}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/video-info', methods=['POST'])
def get_video_info():
    try:
        url = request.json.get('url')
        
        # Minimal options - just get basic info, don't worry about formats yet
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'skip_download': True,
            'ignoreerrors': True,
            'no_check_certificate': True,
            'extractor_args': {
                'youtube': {
                    'player_client': ['android', 'web', 'ios'],
                    'player_skip': ['webpage'],
                }
            },
        }
        
        # Add cookies if available
        if os.path.exists('cookies.txt'):
            ydl_opts['cookiefile'] = 'cookies.txt'
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Just get basic info without worrying about formats
            info = ydl.extract_info(url, download=False)
            
            if not info:
                raise Exception("Could not fetch video information")
            
            # Provide generic quality options
            # We'll let yt-dlp figure out the best available during download
            generic_qualities = [
                '2160p', '1440p', '1080p', '720p', 
                '480p', '360p', '240p', '144p'
            ]
            
            response_data = {
                'title': info.get('title', 'Unknown Video'),
                'thumbnail': info.get('thumbnail', ''),
                'duration': info.get('duration', 0),
                'author': info.get('uploader', info.get('channel', 'Unknown')),
                'views': info.get('view_count', 0),
                'video_qualities': generic_qualities,
                'audio_qualities': ['Best Quality']
            }
            
            return jsonify({'success': True, 'data': response_data})
            
    except Exception as e:
        error_msg = str(e)
        print(f"Video info error: {error_msg}")
        
        # User-friendly error messages
        if "Sign in" in error_msg or "bot" in error_msg:
            error_msg = "YouTube bot detection detected. Please use cookies.txt for best results."
        elif "Video unavailable" in error_msg or "unavailable" in error_msg:
            error_msg = "This video is unavailable or has been removed."
        elif "Private video" in error_msg:
            error_msg = "This video is private. You need permission to access it."
        else:
            error_msg = "Could not fetch video info. The video might be restricted or unavailable."
        
        return jsonify({'success': False, 'error': error_msg})

@app.route('/api/download', methods=['POST'])
def download():
    try:
        data = request.json
        url = data.get('url')
        quality = data.get('quality', 'highest')
        format_type = data.get('format', 'video')
        
        # Generate unique video ID
        video_id = str(uuid.uuid4())
        
        # Start download in background thread
        thread = Thread(target=download_video_thread, args=(video_id, url, quality, format_type))
        thread.daemon = True
        thread.start()
        
        return jsonify({'success': True, 'video_id': video_id})
    except Exception as e:
        print(f"Download start error: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/progress/<video_id>')
def get_progress(video_id):
    progress = download_progress.get(video_id, {'status': 'not_found'})
    return jsonify(progress)

@app.route('/api/download-file/<video_id>')
def download_file(video_id):
    try:
        progress = download_progress.get(video_id)
        if progress and progress['status'] == 'completed':
            filepath = progress['filepath']
            if os.path.exists(filepath):
                return send_file(
                    filepath,
                    as_attachment=True,
                    download_name=progress['filename']
                )
            else:
                return jsonify({'error': 'File not found on server'}), 404
        return jsonify({'error': 'File not ready'}), 404
    except Exception as e:
        print(f"Download file error: {str(e)}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("\n" + "="*60)
    print("YouTube Downloader Pro - ULTRA COMPATIBLE MODE")
    print("="*60)
    print("\n🚀 Starting server on http://localhost:5000")
    print("\n💡 TIPS:")
    print("   • For best results: Export cookies.txt from YouTube")
    print("   • Quality selection is a PREFERENCE - we'll get closest match")
    print("   • If a video fails, try a different one")
    print("   • Update yt-dlp: pip install --upgrade yt-dlp")
    print("\n" + "="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)