from flask import Flask, render_template, request, jsonify, send_from_directory
import os
import threading
import time
import logging
from werkzeug.utils import secure_filename
from mutagen.mp3 import MP3
from googleapiclient.discovery import build
import yt_dlp
from models.song import Song
from structures.doubly_linked_list import DoublyLinkedList

# Configurar logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Suprimir warnings de Flask
logging.getLogger('werkzeug').setLevel(logging.ERROR)

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max

# YouTube API Configuration
# Get your API key from: https://console.developers.google.com/
YOUTUBE_API_KEY = os.environ.get('YOUTUBE_API_KEY', 'AIzaSyDCqiDn0-H9zjnC3xw02bF931quai3ZBrU')
youtube = build('youtube', 'v3', developerKey=YOUTUBE_API_KEY)

# Create uploads directory if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize components
playlist = DoublyLinkedList()

# Load default image
default_img_path = None
imagenes_dir = os.path.join(os.path.dirname(__file__), "imagenes")
for ext in ("png", "jpg", "jpeg", "bmp", "gif"):
    files = [f for f in os.listdir(imagenes_dir) if f.lower().endswith(ext)]
    if files:
        default_img_path = os.path.join(imagenes_dir, files[0])
        break

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/playlist', methods=['GET'])
def get_playlist():
    songs = []
    node = playlist.head
    while node:
        songs.append({
            'title': node.song.title,
            'artist': node.song.artist,
            'path': node.song.path,
            'duration': node.song.duration
        })
        node = node.next
    return jsonify(songs)

@app.route('/api/play/<int:index>', methods=['POST'])
def play_song(index):
    # Find song by index
    node = playlist.head
    for i in range(index):
        if node:
            node = node.next
        else:
            return jsonify({'error': 'Song not found'}), 404

    if node:
        # Para app web, solo devolver info, no reproducir en servidor
        return jsonify({
            'title': node.song.title,
            'artist': node.song.artist,
            'duration': node.song.duration,
            'path': f'/uploads/{os.path.basename(node.song.path)}',
            'status': 'ready'
        })
    return jsonify({'error': 'Song not found'}), 404

@app.route('/api/pause', methods=['POST'])
def pause_song():
    # Para app web, pause/play se maneja en el cliente
    return jsonify({'status': 'client_handled'})

@app.route('/api/stop', methods=['POST'])
def stop_song():
    # Para app web, stop se maneja en el cliente
    return jsonify({'status': 'client_handled'})

@app.route('/api/next', methods=['POST'])
def next_song():
    next_s = playlist.next_song()
    if next_s:
        return jsonify({
            'title': next_s.title,
            'artist': next_s.artist,
            'duration': next_s.duration,
            'path': f'/uploads/{os.path.basename(next_s.path)}',
            'status': 'ready'
        })
    return jsonify({'error': 'No next song'}), 404

@app.route('/api/prev', methods=['POST'])
def prev_song():
    prev_s = playlist.prev_song()
    if prev_s:
        return jsonify({
            'title': prev_s.title,
            'artist': prev_s.artist,
            'duration': prev_s.duration,
            'path': f'/uploads/{os.path.basename(prev_s.path)}',
            'status': 'ready'
        })
    return jsonify({'error': 'No previous song'}), 404

@app.route('/api/volume', methods=['POST'])
def set_volume():
    volume = float(request.json.get('volume', 0.5))
    # Volume se maneja en el cliente
    return jsonify({'volume': volume})



@app.route('/api/seek', methods=['POST'])
def seek_position():
    data = request.get_json()
    position = data.get('position', 0)  # Position in seconds
    # Seek se maneja en el cliente con HTML5 audio
    return jsonify({
        'position': position,
        'status': 'client_handled'
    })

@app.route('/api/playback_status')
def get_playback_status():
    # Get current song duration from playlist
    current_song = playlist.get_current()
    if current_song and hasattr(current_song, 'duration'):
        total_time = current_song.duration or 180  # Default 3 minutes
    else:
        total_time = 180  # Default

    # For now, return placeholder - in a real implementation
    # you'd track actual playback position
    return jsonify({
        'current_time': 0,  # Placeholder - would need pygame.mixer.music.get_pos()
        'total_time': total_time
    })

@app.route('/api/shuffle', methods=['POST'])
def toggle_shuffle():
    playlist.shuffle()
    return jsonify({'message': 'Playlist shuffled', 'status': 'success'})

@app.route('/api/mode', methods=['POST'])
def change_mode():
    data = request.get_json()
    mode = data.get('mode', 'order')

    playlist.set_mode(mode)

    if mode == 'order':
        message = 'Modo orden normal activado'
    elif mode == 'shuffle':
        message = 'Modo aleatorio activado'
    elif mode == 'repeat_one':
        message = 'Modo repetir una canción activado'
    elif mode == 'repeat_all':
        message = 'Modo repetir lista activado'
    else:
        message = 'Modo desconocido'

    return jsonify({'message': message, 'mode': mode})

@app.route('/api/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400

    if file and file.filename.lower().endswith('.mp3'):
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)

        # Extract title from filename (remove .mp3)
        title = os.path.splitext(filename)[0]

        # Get duration
        duration = 0
        try:
            audio = MP3(file_path)
            duration = int(audio.info.length)
        except:
            duration = 0

        song = Song(title, "Desconocido", file_path, duration)
        playlist.add_song_end(song)

        return jsonify({'success': True, 'filename': filename, 'duration': duration})
    else:
        return jsonify({'error': 'Invalid file type'}), 400

@app.route('/api/download', methods=['POST'])
def download_song():
    data = request.get_json()
    url = data.get('url', '').strip()

    if not url:
        return jsonify({'error': 'URL requerida'}), 400

    try:
        # Generar nombre único para el archivo
        import uuid
        filename = f"{uuid.uuid4().hex}.mp3"
        output_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)

        # Rutas de FFmpeg - intenta múltiples ubicaciones
        possible_paths = [
            r'C:\ffmpeg\bin\ffmpeg.exe',  # Ruta estándar
            os.path.join(os.path.dirname(__file__), 'ffmpeg', 'ffmpeg-8.0-essentials_build', 'bin', 'ffmpeg.exe'),  # Ruta relativa
        ]

        ffmpeg_path = None
        ffprobe_path = None

        for path in possible_paths:
            if os.path.exists(path):
                ffmpeg_path = path
                ffprobe_path = path.replace('ffmpeg.exe', 'ffprobe.exe')
                break

        if not ffmpeg_path or not os.path.exists(ffmpeg_path):
            return jsonify({'error': 'FFmpeg no encontrado. Instala FFmpeg en C:\\ffmpeg\\bin\\ o agrega al PATH.'}), 500

        # Formato simple y efectivo para audio
        format_options = ['bestaudio/best']

        info = None
        last_error = None

        # Intentar cada formato hasta que uno funcione
        for fmt in format_options:
            try:
                ydl_opts = {
                    'format': fmt,
                    'postprocessors': [{
                        'key': 'FFmpegExtractAudio',
                        'preferredcodec': 'mp3',
                        'preferredquality': '160',
                    }],
                    'outtmpl': output_path.replace('.mp3', ''),
                    'noplaylist': True,
                    'quiet': True,
                    'no_warnings': True,
                    'ffmpeg_location': ffmpeg_path,
                    'ffprobe_location': ffprobe_path,
                    'concurrent_fragment_downloads': 1,
                    'buffersize': 1024*1024,
                    'http_chunk_size': 1048576,
                    'retries': 5,
                    'fragment_retries': 5,
                    'sleep_interval': 1,
                    'max_sleep_interval': 3,
                    'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'extractor_args': {
                        'youtube': {
                            'player_client': ['web', 'ios', 'android'],
                            'player_skip': ['js', 'configs'],
                        }
                    },
                    'http_headers': {
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                        'Accept-Language': 'en-us,en;q=0.5',
                        'Sec-Fetch-Mode': 'navigate',
                    },
                }

                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=True)
                    title = info.get('title', 'Canción descargada')
                    break  # Si llega aquí, funcionó

            except Exception as e:
                last_error = str(e)
                logging.warning(f"Formato {fmt} falló: {e}")
                continue

        if info is None:
            raise Exception(f"Todos los formatos fallaron. Último error: {last_error}")

        # Verificar que el archivo existe (yt-dlp puede cambiar el nombre)
        import glob
        pattern = output_path.replace('.mp3', '*.mp3')
        matching_files = glob.glob(pattern)
        if matching_files:
            actual_path = matching_files[0]  # Tomar el primer archivo que coincida
        else:
            return jsonify({'error': 'Archivo no encontrado después de descarga'}), 500

        # Obtener duración
        duration = 0
        try:
            audio = MP3(actual_path)
            duration = int(audio.info.length)
        except:
            duration = 0

        # Agregar a playlist
        song = Song(title, "YouTube/Spotify", actual_path, duration)
        playlist.add_song_end(song)

        return jsonify({
            'success': True,
            'filename': filename,
            'title': title,
            'duration': duration
        })

    except Exception as e:
        return jsonify({'error': f'Error al descargar: {str(e)}'}), 500

@app.route('/api/search', methods=['POST'])
def search_youtube():
    data = request.get_json()
    query = data.get('query', '').strip()

    if not query:
        return jsonify({'error': 'Query requerida'}), 400

    if YOUTUBE_API_KEY == 'YOUR_API_KEY_HERE':
        return jsonify({'error': 'YouTube API key no configurada. Obtén una en https://console.developers.google.com/'}), 500

    try:
        request_yt = youtube.search().list(
            part='snippet',
            q=query,
            type='video',
            maxResults=10,
            order='relevance'
        )
        response = request_yt.execute()

        results = []
        for item in response['items']:
            video_id = item['id']['videoId']
            title = item['snippet']['title']
            thumbnail = item['snippet']['thumbnails']['default']['url']
            channel = item['snippet']['channelTitle']

            results.append({
                'videoId': video_id,
                'title': title,
                'thumbnail': thumbnail,
                'channel': channel,
                'url': f'https://www.youtube.com/watch?v={video_id}'
            })

        return jsonify({'results': results})

    except Exception as e:
        return jsonify({'error': f'Error en búsqueda: {str(e)}'}), 500

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/api/add_song', methods=['POST'])
def add_song():
    # This would need file upload handling
    # For now, return success
    return jsonify({'status': 'Song added'})

if __name__ == '__main__':
    # Desactivar warnings de Flask
    os.environ['FLASK_ENV'] = 'production'
    app.run(debug=False, use_reloader=False, host='0.0.0.0', port=5000)