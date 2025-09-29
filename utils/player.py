import os
import logging
import tempfile

# Configurar logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Configurar directorio temporal para pydub
temp_dir = os.path.join(os.path.dirname(__file__), '..', 'temp')
os.makedirs(temp_dir, exist_ok=True)
tempfile.tempdir = temp_dir

# Configurar FFmpeg ANTES de importar pydub
ffmpeg_paths = [
    r'C:\ffmpeg\bin\ffmpeg.exe',
    r'C:\ffmpeg\bin\ffmpeg',  # Sin extensión
]

ffmpeg_found = False
for path in ffmpeg_paths:
    if os.path.exists(path):
        # Configurar variable de entorno para FFmpeg
        os.environ['FFMPEG_BINARY'] = path
        logging.info(f"FFmpeg configurado: {path}")
        ffmpeg_found = True
        break

if not ffmpeg_found:
    logging.warning("FFmpeg no encontrado en rutas esperadas")

import pygame
import threading
from pydub import AudioSegment
from pydub.playback import play as pydub_play

class Player:
    def __init__(self):
        pygame.mixer.init()
        self.playing = False
        self.volume = 0.5  # volumen inicial
        pygame.mixer.music.set_volume(self.volume)
        self.current_audio = None
        self.play_thread = None
        self.seek_position = 0

    def play(self, song_path):
        # Stop any current playback
        self.stop()

        # Always try pydub first for seek support
        try:
            self.current_audio = AudioSegment.from_file(song_path)

            # Apply volume adjustment
            if self.volume != 0.5:
                volume_adjust = (self.volume - 0.5) * 20  # Convert to dB
                self.current_audio = self.current_audio + volume_adjust

            # If seeking, cut the audio from seek position
            if self.seek_position > 0:
                seek_ms = int(self.seek_position * 1000)  # Convert to milliseconds
                if seek_ms < len(self.current_audio):
                    self.current_audio = self.current_audio[seek_ms:]
                self.seek_position = 0  # Reset after use

            # Play in thread
            self.play_thread = threading.Thread(target=self._play_pydub, daemon=True)
            self.play_thread.start()
            self.playing = True

        except Exception as e:
            logging.error(f"Error with pydub: {e}")
            # Try pygame as last resort
            try:
                pygame.mixer.music.load(song_path)
                pygame.mixer.music.play()
                self.playing = True
            except Exception as e2:
                logging.error(f"Error with pygame fallback: {e2}")
                self.playing = False

    def _play_pydub(self):
        try:
            pydub_play(self.current_audio)
        except Exception as e:
            logging.error(f"Pydub playback error: {e}")
        finally:
            self.playing = False

    def stop(self):
        pygame.mixer.music.stop()
        self.playing = False
        self.current_audio = None
        if self.play_thread and self.play_thread.is_alive():
            # Note: Can't actually stop pydub thread, but it will end naturally
            pass

    def pause(self):
        pygame.mixer.music.pause()
        self.playing = False
        # Note: pydub doesn't support pause, so this only works for pygame

    def unpause(self):
        pygame.mixer.music.unpause()
        self.playing = True

    def seek(self, position_seconds):
        """Seek to position in seconds"""
        if self.playing and self.current_audio:
            # For pydub: stop current playback and set seek position for next play
            self.stop()
            self.seek_position = position_seconds
            # The UI will handle showing the correct position
        elif self.playing:
            # Fallback for pygame - limited functionality
            try:
                pygame.mixer.music.stop()
                pygame.mixer.music.play()
                self.playing = True
            except:
                pass

    def set_volume(self, value):
        """Recibe un valor de 0.0 a 1.0"""
        self.volume = value
        pygame.mixer.music.set_volume(self.volume)
