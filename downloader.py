import os
import yt_dlp

def download_video(url, output_path='downloads'):
    """Download video using yt-dlp (supports most platforms)"""
    
    os.makedirs(output_path, exist_ok=True)
    
    ydl_opts = {
        'outtmpl': os.path.join(output_path, '%(title)s.%(ext)s'),
        'quiet': False,
        'no_warnings': False,
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            print(f"Downloaded: {filename}")
            return True
    except Exception as e:
        print(f"Error downloading video: {e}")
        return False

if __name__ == "__main__":
    print("Universal Video Downloader")
    print("Supports: YouTube, Instagram, Facebook, Twitter, TikTok, etc.")
    
    while True:
        url = input("\nEnter video URL (or 'quit' to exit): ").strip()
        
        if url.lower() in ['quit', 'exit']:
            break
            
        if not url.startswith(('http://', 'https://')):
            print("Please enter a valid URL starting with http:// or https://")
            continue
            
        download_video(url)