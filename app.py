from flask import Flask, request, after_this_request, jsonify, send_from_directory
import os
import logging
import yt_dlp
import uuid
import requests
from werkzeug.utils import secure_filename

app = Flask(__name__)

# Configuration
DOWNLOAD_FOLDER = 'downloads'
ALLOWED_EXTENSIONS = {'mp4', 'webm', 'mkv', 'flv', 'mov', 'mp3'}
os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/test_network")
def test_network():
    try:
        r = requests.get('https://www.youtube.com', timeout=5)
        return {"status": "ok", "code": r.status_code}
    except Exception as e:
        return {"status": "fail", "error": str(e)}

@app.route('/', methods=['GET'])
def index():
    return "Hare Krishna"

@app.route('/api/info', methods=['GET'])
def get_video_info():
    """Get information about available formats for a video"""
    url = request.args.get('url')
    if not url:
        return jsonify({'error': 'URL parameter is required'}), 400

    try:
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'simulate': True,
            'skip_download': True,
            'geo_bypass': True,
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0.0.0 Safari/537.36',
            'cookiefile': 'cookies.txt',
            'nocheckcertificate': True,  # Ignore cert errors
            'source_address': '0.0.0.0',  # Force IPv4 (sometimes fixes Render issues)
            'extract_flat': 'in_playlist',  # Faster info extraction
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)

            excluded_exts = {'3gp', 'flv'}
            formats = []

            for fmt in info.get('formats', []):
                has_video = fmt.get('vcodec') != 'none'
                has_audio = fmt.get('acodec') != 'none'
                # Skip formats without both audio and video
                # if fmt.get('vcodec') == 'none' or fmt.get('acodec') == 'none':
                #     continue

                # Skip formats with unwanted extensions
                if fmt.get('ext') in excluded_exts:
                    continue

                # Skip formats labeled as 'dash' or 'DASH'
                if 'dash' in fmt.get('format_note', '').lower():
                    continue

                # Optional: Skip tiny resolutions
                height = fmt.get('height') or 0
                if height < 240:
                    continue

                formats.append({
                    'format_id': fmt.get('format_id'),
                    'resolution': fmt.get('resolution', 'unknown'),
                    'ext': fmt.get('ext', 'unknown'),
                    'filesize': fmt.get('filesize', 0),
                    'format_note': fmt.get('format_note', ''),
                    'fps': fmt.get('fps', 0),
                    'has_video': has_video,
                    'has_audio': has_audio
                })

            response = {
                'title': info.get('title'),
                'duration': info.get('duration'),
                'thumbnail': info.get('thumbnail'),
                'formats': formats,
                'url': url
            }
            return jsonify(response)

    except yt_dlp.utils.DownloadError as e:
        logging.error("DownloadError: %s", str(e))
        return jsonify({'error': 'Failed to extract video info. This video may be unavailable or restricted.', 'details': str(e)}), 400

    except yt_dlp.utils.ExtractorError as e:
        logging.error("ExtractorError: %s", str(e))
        return jsonify({'error': 'An extractor error occurred.', 'details': str(e)}), 400

    except yt_dlp.utils.YoutubeDLError as e:
        logging.error("YoutubeDLError: %s", str(e))
        return jsonify({'error': 'A general yt-dlp error occurred.', 'details': str(e)}), 500

    except Exception as e:
        logging.exception("Unexpected error")
        return jsonify({'error': 'An unexpected error occurred.', 'details': str(e)}), 500


@app.route('/api/download', methods=['POST'])
def download_video():
    """Download a video in the specified format"""
    data = request.json
    url = data.get('url')
    format_id = data.get('format_id')
    
    if not url or not format_id:
        return jsonify({'error': 'URL and format_id are required'}), 400

    try:
        # Generate a unique filename
        filename = f"{str(uuid.uuid4())}.mp4"
        filepath = os.path.join(DOWNLOAD_FOLDER, filename)
        
        ydl_opts = {
            'outtmpl': filepath,
            'format': format_id,
            'quiet': True,
            'no_warnings': True,
            'geo_bypass': True,
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0.0.0 Safari/537.36',
            'cookiefile': 'cookies.txt',
            'nocheckcertificate': True,  # Ignore cert errors
            'source_address': '0.0.0.0',  # Force IPv4 (sometimes fixes Render issues)
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            actual_filename = ydl.prepare_filename(info)
            
            # Rename to include original title if possible
            if info.get('title'):
                safe_title = secure_filename(info['title'])[:100]
                new_filename = f"{safe_title}-{filename}"
                new_filepath = os.path.join(DOWNLOAD_FOLDER, new_filename)
                os.rename(filepath, new_filepath)
                filename = new_filename
            
            return jsonify({
                'status': 'success',
                'filename': filename,
                'title': info.get('title'),
                'duration': info.get('duration'),
                'download_url': f"/api/files/{filename}"
            })
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/files/<filename>', methods=['GET'])
def download_file(filename):
    """Serve the downloaded file"""
    if not allowed_file(filename):
        return jsonify({'error': 'File type not allowed'}), 400
        
    try:
        filepath = os.path.join('downloads', filename)

        @after_this_request
        def remove_file(response):
            try:
                os.remove(filepath)
            except Exception as e:
                app.logger.error(f'Error deleting file: {e}')
            return response

        return send_from_directory(DOWNLOAD_FOLDER, filename, as_attachment=True)
    except FileNotFoundError:
        return jsonify({'error': 'File not found'}), 404

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)