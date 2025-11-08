#!/bin/bash

echo "YouTube Downloader Setup"
echo "========================"
echo ""

# Update yt-dlp to latest version
echo "Updating yt-dlp to latest version..."
pip install --upgrade yt-dlp

# Install requirements
echo "Installing dependencies..."
pip install -r requirements.txt

echo ""
echo "Setup complete!"
echo ""
echo "To run the application:"
echo "  python app.py"
echo ""
echo "Then open: http://localhost:5000"
echo ""