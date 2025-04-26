import os
import logging
import yt_dlp
from urllib.parse import urlparse

def get_video_info(url):
    """Get available formats for a video"""
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'simulate': True,
        'skip_download': True,
    }
    
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        try:
            info = ydl.extract_info(url, download=False)
            return info
        except Exception as e:
            print(f"Error getting video info: {e}")
            return None

def display_formats(info):
    """Display available formats to user"""
    if not info:
        return None
        
    print(f"\nVideo Title: {info.get('title', 'Unknown')}")
    print(f"Duration: {info.get('duration', 0)} seconds")
    print("\nAvailable formats:")
    
    formats = []
    if 'formats' in info:
        # Process each available format
        for i, fmt in enumerate(info['formats']):
            if fmt.get('vcodec') != 'none':  # Only video formats
                resolution = fmt.get('resolution', 'unknown')
                ext = fmt.get('ext', 'unknown')
                filesize = fmt.get('filesize', 0)
                mb_size = f"{filesize / (1024*1024):.2f}MB" if filesize else "unknown size"
                format_note = fmt.get('format_note', '')
                
                print(f"{i+1}. {resolution} ({ext}), {mb_size}, {format_note}")
                formats.append(fmt)
    
    return formats

def download_selected_format(url, selected_format, output_path='downloads'):
    """Download the selected format"""
    os.makedirs(output_path, exist_ok=True)
    
    ydl_opts = {
        'outtmpl': os.path.join(output_path, '%(title)s.%(ext)s'),
        'format': f"{selected_format['format_id']}",
        'quiet': False,
        'no_warnings': False,
        'progress_hooks': [lambda d: print_progress(d)],
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        return True
    except Exception as e:
        print(f"Error downloading video: {e}")
        return False

def print_progress(d):
    """Display download progress"""
    if d['status'] == 'downloading':
        percent = d.get('_percent_str', '?')
        speed = d.get('_speed_str', '?')
        eta = d.get('_eta_str', '?')
        print(f"\rDownloading: {percent} at {speed}, ETA: {eta}", end='', flush=True)
    elif d['status'] == 'finished':
        print("\nDownload complete!")

def main():
    print("Configurable Video Downloader")
    print("Supports: YouTube, Instagram, Facebook, Twitter, TikTok, etc.")
    
    while True:
        url = input("\nEnter video URL (or 'quit' to exit): ").strip()
        
        if url.lower() in ['quit', 'exit']:
            break
            
        if not url.startswith(('http://', 'https://')):
            print("Please enter a valid URL starting with http:// or https://")
            continue
            
        # Get video information
        info = get_video_info(url)
        if not info:
            print("Could not retrieve video information")
            continue
            
        # Display available formats
        formats = display_formats(info)
        if not formats:
            print("No downloadable formats found")
            continue
            
        # Let user select format
        while True:
            try:
                choice = input("\nEnter format number to download (0 to cancel): ").strip()
                if choice == '0':
                    break
                    
                choice_idx = int(choice) - 1
                if 0 <= choice_idx < len(formats):
                    selected_format = formats[choice_idx]
                    print(f"\nSelected: {selected_format.get('resolution', 'unknown')} "
                          f"({selected_format.get('ext', 'unknown')})")
                    
                    # Confirm download
                    confirm = input("Start download? (y/n): ").lower()
                    if confirm == 'y':
                        download_selected_format(url, selected_format)
                    break
                else:
                    print("Invalid selection. Please try again.")
            except ValueError:
                print("Please enter a valid number.")

if __name__ == "__main__":
    main()