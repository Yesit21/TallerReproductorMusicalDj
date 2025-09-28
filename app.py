from flask import Flask, render_template, request, jsonify
import os
import pygame
from werkzeug.utils import secure_filename
from models.song import Song
from structures.doubly_linked_list import DoublyLinkedList
from utils.player import Player

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max

# Create uploads directory if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize components
playlist = DoublyLinkedList()
player = Player()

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
            'path': node.song.path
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
        player.play(node.song.path)
        return jsonify({
            'title': node.song.title,
            'artist': node.song.artist,
            'status': 'playing'
        })
    return jsonify({'error': 'Song not found'}), 404

@app.route('/api/pause', methods=['POST'])
def pause_song():
    if player.playing:
        player.pause()
        return jsonify({'status': 'paused'})
    else:
        player.unpause()
        return jsonify({'status': 'playing'})

@app.route('/api/stop', methods=['POST'])
def stop_song():
    player.stop()
    return jsonify({'status': 'stopped'})

@app.route('/api/next', methods=['POST'])
def next_song():
    next_s = playlist.next_song()
    if next_s:
        player.play(next_s.path)
        return jsonify({
            'title': next_s.title,
            'artist': next_s.artist,
            'status': 'playing'
        })
    return jsonify({'error': 'No next song'}), 404

@app.route('/api/prev', methods=['POST'])
def prev_song():
    prev_s = playlist.prev_song()
    if prev_s:
        player.play(prev_s.path)
        return jsonify({
            'title': prev_s.title,
            'artist': prev_s.artist,
            'status': 'playing'
        })
    return jsonify({'error': 'No previous song'}), 404

@app.route('/api/volume', methods=['POST'])
def set_volume():
    volume = float(request.json.get('volume', 0.5))
    player.set_volume(volume)
    return jsonify({'volume': volume})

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
        song = Song(title, "Desconocido", file_path)
        playlist.add_song_end(song)

        return jsonify({'success': True, 'filename': filename})
    else:
        return jsonify({'error': 'Invalid file type'}), 400

@app.route('/api/add_song', methods=['POST'])
def add_song():
    # This would need file upload handling
    # For now, return success
    return jsonify({'status': 'Song added'})

if __name__ == '__main__':
    pygame.mixer.init()
    app.run(debug=True, host='0.0.0.0', port=5000)