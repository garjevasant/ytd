#!/usr/bin/env python3
"""
YouTube Downloader - Quick Fix Script
Run this if you're having issues
"""

import subprocess
import sys
import os

def run_command(cmd, description):
    """Run a command and show output"""
    print(f"\n{'='*50}")
    print(f"🔧 {description}")
    print('='*50)
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ Success!")
            if result.stdout:
                print(result.stdout)
        else:
            print("❌ Error:")
            print(result.stderr)
        return result.returncode == 0
    except Exception as e:
        print(f"❌ Failed: {e}")
        return False

def main():
    print("""
╔════════════════════════════════════════════════╗
║   YouTube Downloader - Quick Fix Script       ║
╚════════════════════════════════════════════════╝
    """)
    
    # Step 1: Update yt-dlp
    run_command(
        "pip install --upgrade yt-dlp",
        "Updating yt-dlp to latest version"
    )
    
    # Step 2: Check yt-dlp version
    run_command(
        "yt-dlp --version",
        "Checking yt-dlp version"
    )
    
    # Step 3: Test download capability
    print(f"\n{'='*50}")
    print("🧪 Testing download capability")
    print('='*50)
    test_url = "https://www.youtube.com/watch?v=jNQXAC9IVRw"  # Short test video
    result = run_command(
        f'yt-dlp --skip-download --extractor-args "youtube:player_client=android,web" "{test_url}"',
        "Testing with sample video"
    )
    
    # Step 4: Check FFmpeg
    run_command(
        "ffmpeg -version",
        "Checking FFmpeg installation"
    )
    
    # Summary
    print(f"\n{'='*50}")
    print("📋 SUMMARY")
    print('='*50)
    
    if result:
        print("✅ Your setup looks good!")
        print("\nYou can now run: python app.py")
    else:
        print("⚠️  There might be issues. Here are solutions:\n")
        print("1️⃣  For bot errors:")
        print("   - Export YouTube cookies to cookies.txt")
        print("   - Place cookies.txt in same folder as app.py")
        print("   - Get extension: 'Get cookies.txt LOCALLY'\n")
        
        print("2️⃣  For format errors:")
        print("   - Try different videos")
        print("   - Use 'best' quality option\n")
        
        print("3️⃣  For FFmpeg errors:")
        print("   - Ubuntu: sudo apt-get install ffmpeg")
        print("   - macOS: brew install ffmpeg")
        print("   - Windows: Download from ffmpeg.org\n")
    
    print("\n🚀 Ready to start? Run: python app.py")
    print("="*50 + "\n")

if __name__ == "__main__":
    main()