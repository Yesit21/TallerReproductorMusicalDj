import sys, os
import math
import threading
import random
import pygame
import tkinter as tk
from tkinter import filedialog
from PIL import Image, ImageTk

# --- Nota: Asegúrate de que FFmpeg esté instalado y en PATH para el ecualizador ---

# --- Ajuste de ruta para encontrar carpetas ---
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from models.song import Song
from structures.doubly_linked_list import DoublyLinkedList
from utils.player import Player
from utils.equalizer import RealEqualizer  # Importamos la clase desde el módulo

# ------------------- App principal -------------------
class MusicApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Dub Style DJ Player")
        self.root.geometry("800x600")
        self.root.configure(bg="#0a0a0a")  # Fondo negro profundo futurista

        self.playlist = DoublyLinkedList()
        self.player = Player()

        # --- Cargar imagen por defecto ---
        self.default_img_path = None
        imagenes_dir = os.path.join(os.path.dirname(__file__), "..", "imagenes")
        for ext in ("png", "jpg", "jpeg", "bmp", "gif"):
            files = [f for f in os.listdir(imagenes_dir) if f.lower().endswith(ext)]
            if files:
                self.default_img_path = os.path.join(imagenes_dir, files[0])
                break

        # Barra superior con pestañas
        self.create_top_bar()

        # Barra de progreso
        self.create_progress_bar()

        # Panel central con control de volumen
        self.create_volume_control()

        # Botones laterales
        self.create_side_buttons()

        # Controles inferiores
        self.create_bottom_controls()

    # ------------------- Funciones -------------------
    def create_top_bar(self):
        # Barra superior con pestañas futuristas
        top_frame = tk.Frame(self.root, bg="#1a0033", height=50)  # Violeta oscuro
        top_frame.pack(fill=tk.X, side=tk.TOP)

        tabs = ["ECU", "BAJO", "VIRT"]
        colors = ["#00ffff", "#ff00ff", "#8000ff"]  # Cian, magenta, violeta
        for i, tab in enumerate(tabs):
            btn = tk.Button(top_frame, text=tab, bg="#2a004d", fg=colors[i],
                           font=("Courier", 12, "bold"), relief=tk.RAISED, padx=20,
                           activebackground=colors[i], activeforeground="#000000")
            btn.pack(side=tk.LEFT, padx=5, pady=5)

    def create_progress_bar(self):
        # Barra de progreso horizontal futurista
        progress_frame = tk.Frame(self.root, bg="#0a0a0a", height=80)
        progress_frame.pack(fill=tk.X, pady=10)

        # Tiempo transcurrido
        self.elapsed_label = tk.Label(progress_frame, text="0:15", bg="#0a0a0a", fg="#00ffff",
                                     font=("Courier", 14, "bold"))
        self.elapsed_label.pack(side=tk.LEFT, padx=20)

        # Barra de progreso con glow
        self.progress_canvas = tk.Canvas(progress_frame, width=400, height=25, bg="#1a0033",
                                        highlightthickness=2, highlightbackground="#8000ff")
        self.progress_canvas.pack(side=tk.LEFT, padx=10)
        # Barra cian para progreso
        self.progress_bar = self.progress_canvas.create_rectangle(0, 0, 200, 25, fill="#00ffff", outline="#ff00ff")

        # Tiempo total
        self.total_label = tk.Label(progress_frame, text="2:12", bg="#0a0a0a", fg="#00ffff",
                                   font=("Courier", 14, "bold"))
        self.total_label.pack(side=tk.LEFT, padx=20)

        # Indicador de volumen neón
        self.volume_indicator = tk.Label(progress_frame, text="VOLUMEN 07", bg="#0a0a0a", fg="#ff00ff",
                                        font=("Courier", 12, "bold"))
        self.volume_indicator.pack(side=tk.RIGHT, padx=20)

        # Canción actual futurista
        self.current_song_label = tk.Label(progress_frame, text="No hay canción", bg="#0a0a0a", fg="#ffffff",
                                          font=("Courier", 12, "bold"))
        self.current_song_label.pack(side=tk.TOP, pady=5)

        # BPM neón
        self.bpm_label = tk.Label(progress_frame, text="BPM: --", bg="#0a0a0a", fg="#8000ff",
                                 font=("Courier", 10, "bold"))
        self.bpm_label.pack(side=tk.TOP, pady=2)

    def create_volume_control(self):
        # Panel central con control de volumen circular futurista
        center_frame = tk.Frame(self.root, bg="#0a0a0a")
        center_frame.pack(expand=True)

        # Canvas circular para volumen con glow
        self.volume_canvas = tk.Canvas(center_frame, width=220, height=220, bg="#0a0a0a",
                                      highlightthickness=3, highlightbackground="#8000ff")
        self.volume_canvas.pack()

        # Dibujar escala circular neón
        center_x, center_y = 110, 110
        radius = 90
        for i in range(12):
            angle = math.radians(i * 30 - 90)  # Empezar desde arriba
            x1 = center_x + (radius - 15) * math.cos(angle)
            y1 = center_y + (radius - 15) * math.sin(angle)
            x2 = center_x + radius * math.cos(angle)
            y2 = center_y + radius * math.sin(angle)
            color = "#00ffff" if i < 7 else "#333333"  # Cian para volumen activo
            self.volume_canvas.create_line(x1, y1, x2, y2, fill=color, width=4)

        # Número grande en el centro con glow
        self.volume_number = tk.Label(self.volume_canvas, text="7", bg="#0a0a0a", fg="#ff00ff",
                                     font=("Courier", 48, "bold"))
        self.volume_canvas.create_window(center_x, center_y, window=self.volume_number)

        # Etiquetas MIN y MAX neón
        self.volume_canvas.create_text(center_x - radius, center_y, text="MIN", fill="#00ffff",
                                      font=("Courier", 10, "bold"))
        self.volume_canvas.create_text(center_x + radius, center_y, text="MAX", fill="#00ffff",
                                      font=("Courier", 10, "bold"))

        # Texto "VOLUMEN" debajo futurista
        self.volume_canvas.create_text(center_x, center_y + radius + 25, text="VOLUMEN",
                                      fill="#8000ff", font=("Courier", 12, "bold"))

    def create_side_buttons(self):
        # Botones hexagonales laterales futuristas
        # Botón lista (izquierda) neón
        self.list_btn = tk.Button(self.root, text="≡", bg="#00ffff", fg="#000000",
                                 font=("Courier", 16, "bold"), width=3, height=2,
                                 activebackground="#8000ff", activeforeground="#ffffff",
                                 command=self.show_playlist)
        self.list_btn.place(x=20, y=250)

        # Botón EQ (derecha) neón
        self.eq_btn = tk.Button(self.root, text="EQ", bg="#ff00ff", fg="#000000",
                               font=("Courier", 12, "bold"), width=3, height=2,
                               activebackground="#00ffff", activeforeground="#000000",
                               command=self.open_equalizer)
        self.eq_btn.place(x=750, y=250)

        # Botones cuadrados pequeños neón
        # Repeat
        self.repeat_btn = tk.Button(self.root, text="🔄", bg="#8000ff", fg="#ffffff",
                                   font=("Courier", 10, "bold"), width=2, height=1,
                                   activebackground="#ff00ff", activeforeground="#000000",
                                   command=self.toggle_repeat)
        self.repeat_btn.place(x=20, y=350)

        # Cerrar
        self.close_btn = tk.Button(self.root, text="X", bg="#ff0000", fg="#ffffff",
                                  font=("Courier", 10, "bold"), width=2, height=1,
                                  activebackground="#00ffff", activeforeground="#000000",
                                  command=self.root.quit)
        self.close_btn.place(x=750, y=350)

    def create_bottom_controls(self):
        # Controles inferiores (reproductor) futuristas
        bottom_frame = tk.Frame(self.root, bg="#1a0033", height=80)  # Violeta oscuro
        bottom_frame.pack(fill=tk.X, side=tk.BOTTOM)

        # Botón retroceso neón
        self.prev_btn = tk.Button(bottom_frame, text="⏪", bg="#00ffff", fg="#000000",
                                 font=("Courier", 20, "bold"), activebackground="#ff00ff",
                                 activeforeground="#ffffff", command=self.prev_song)
        self.prev_btn.pack(side=tk.LEFT, padx=20, pady=10)

        # Botón pausa neón
        self.pause_btn = tk.Button(bottom_frame, text="⏸", bg="#ff00ff", fg="#000000",
                                  font=("Courier", 20, "bold"), activebackground="#00ffff",
                                  activeforeground="#ffffff", command=self.pause_song)
        self.pause_btn.pack(side=tk.LEFT, padx=20, pady=10)

        # Botón avance neón
        self.next_btn = tk.Button(bottom_frame, text="⏩", bg="#8000ff", fg="#ffffff",
                                 font=("Courier", 20, "bold"), activebackground="#00ffff",
                                 activeforeground="#000000", command=self.next_song)
        self.next_btn.pack(side=tk.LEFT, padx=20, pady=10)

        # Botón agregar canción futurista
        self.add_btn = tk.Button(bottom_frame, text="+", bg="#00ff00", fg="#000000",
                                font=("Courier", 16, "bold"), activebackground="#ff00ff",
                                activeforeground="#ffffff", command=self.add_song)
        self.add_btn.pack(side=tk.RIGHT, padx=20, pady=10)

    def create_buttons(self):
        btn_texts = ["+", "<<", "Play", "Pause", "Stop", ">>", "Shuffle", "Repeat", "EQ"]
        radius = 180
        center_x, center_y = 200, 200
        for i, text in enumerate(btn_texts):
            angle = math.radians(i * 360 / len(btn_texts))
            x = center_x + radius * math.cos(angle)
            y = center_y + radius * math.sin(angle)
            btn = tk.Button(self.canvas, text=text, bg="#ff0000", fg="#ffff00",
                            width=6, height=2, font=("Arial", 12, "bold"))
            self.canvas.create_window(x, y, window=btn)
            if text == "Play": btn.config(command=self.play_song)
            elif text == "Pause": btn.config(command=self.pause_song)
            elif text == "Stop": btn.config(command=self.stop_song)
            elif text == "<<": btn.config(command=self.prev_song)
            elif text == ">>": btn.config(command=self.next_song)
            elif text == "+": btn.config(command=self.add_song)
            elif text == "Shuffle": btn.config(command=self.shuffle_playlist)
            elif text == "Repeat": btn.config(command=self.toggle_repeat)
            elif text == "EQ": btn.config(command=self.open_equalizer)

    def animate_disc(self):
        if not self.img_original:
            return
        self.angle = (self.angle + 5) % 360
        rotated = self.img_original.rotate(self.angle)
        self.img = ImageTk.PhotoImage(rotated)
        self.canvas.itemconfig(self.disco, image=self.img)
        self.root.after(50, self.animate_disc)

    def update_cover(self, song):
        if song and hasattr(song, "cover_path") and song.cover_path and os.path.exists(song.cover_path):
            img_path = song.cover_path
        else:
            img_path = self.default_img_path

        if img_path:
            self.img_original = Image.open(img_path).resize((200, 200), Image.Resampling.LANCZOS)
            self.img = ImageTk.PhotoImage(self.img_original)
            self.canvas.itemconfig(self.disco, image=self.img)

    def adjust_volume(self):
        self.player.set_volume(self.volume.get())

    def add_song(self):
        file_path = filedialog.askopenfilename(filetypes=[("Archivos de música", "*.mp3")])
        if file_path:
            if not os.path.exists(file_path) or not file_path.lower().endswith('.mp3'):
                tk.messagebox.showerror("Error", "Archivo de música inválido")
                return
            title = os.path.basename(file_path)
            song = Song(title, "Desconocido", file_path)
            cover_path = filedialog.askopenfilename(title="Selecciona portada (opcional)",
                                                    filetypes=[("Imágenes", "*.png;*.jpg;*.jpeg;*.bmp;*.gif")])
            if cover_path:
                if not os.path.exists(cover_path) or not any(cover_path.lower().endswith(ext) for ext in ['.png', '.jpg', '.jpeg', '.bmp', '.gif']):
                    tk.messagebox.showerror("Error", "Archivo de imagen inválido")
                    return
                song.cover_path = cover_path
            self.playlist.add_song_end(song)
            # Actualizar ventana de playlist si está abierta
            if hasattr(self, 'list_window') and self.list_window.winfo_exists():
                self.playlist_listbox.insert(tk.END, str(song))

    def play_song(self):
        current = self.playlist.get_current()
        if current:
            if not os.path.exists(current.path):
                tk.messagebox.showerror("Error", "Archivo de música no encontrado")
                return
            self.player.play(current.path)
            self.current_song_label.config(text=f"Play {current.title}")
            self.update_cover(current)
            self.detect_bpm(current.path)

    def pause_song(self):
        if self.player.playing:
            self.player.pause()
        else:
            self.player.unpause()

    def stop_song(self):
        self.player.stop()
        self.current_song_label.config(text="No hay canción seleccionada")
        self.update_cover(None)

    def next_song(self):
        next_s = self.playlist.next_song()
        if next_s:
            self.player.play(next_s.path)
            self.current_song_label.config(text=f"Play {next_s.title}")
            self.update_cover(next_s)

    def prev_song(self):
        prev_s = self.playlist.prev_song()
        if prev_s:
            self.player.play(prev_s.path)
            self.current_song_label.config(text=f"Play {prev_s.title}")
            self.update_cover(prev_s)

    def open_equalizer(self):
        current = self.playlist.get_current()
        if current:
            RealEqualizer(self.root, current.path, x=500, y=100)

    def shuffle_playlist(self):
        self.playlist.shuffle()
        self.update_listbox()

    def toggle_repeat(self):
        self.playlist.toggle_repeat()
        status = "Activado" if self.playlist.repeat else "Desactivado"
        tk.messagebox.showinfo("Repeat", f"Modo repeat {status}")

    def update_listbox(self):
        # Actualizar ventana de playlist si está abierta
        if hasattr(self, 'list_window') and self.list_window.winfo_exists():
            self.playlist_listbox.delete(0, tk.END)
            node = self.playlist.head
            while node:
                self.playlist_listbox.insert(tk.END, str(node.song))
                node = node.next

    def apply_dub_preset(self):
        # Preset Dub: Boost bajos, cut mids (simulado con mensaje)
        tk.messagebox.showinfo("Preset Dub", "Preset 'Dub Bass Boost' aplicado:\n- Bajos +6dB\n- Mids -3dB\n\nNota: EQ real requiere procesamiento avanzado.")
        # Aquí se podría implementar EQ con pydub si se procesa el archivo

    def apply_dub_delay(self):
        # Efecto Dub Delay (simulado)
        tk.messagebox.showinfo("Efecto Dub", "Delay Dub aplicado:\n- Delay: 300ms\n- Feedback: Alto\n\nNota: Efectos reales requieren procesamiento de audio en tiempo real.")

    def detect_bpm(self, audio_path):
        # Simular BPM para Dub (generalmente 70-90 BPM)
        dub_bpms = [70, 75, 80, 85, 90, 95]
        simulated_bpm = random.choice(dub_bpms)
        self.bpm_label.config(text=f"BPM: {simulated_bpm}")

    def show_playlist(self):
        # Mostrar/ocultar lista de canciones
        if hasattr(self, 'list_window') and self.list_window.winfo_exists():
            self.list_window.destroy()
        else:
            self.list_window = tk.Toplevel(self.root)
            self.list_window.title("Playlist")
            self.list_window.geometry("300x400")

            list_frame = tk.Frame(self.list_window)
            list_frame.pack(fill=tk.BOTH, expand=True)

            scrollbar = tk.Scrollbar(list_frame)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

            self.playlist_listbox = tk.Listbox(list_frame, yscrollcommand=scrollbar.set)
            self.playlist_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            scrollbar.config(command=self.playlist_listbox.yview)

            # Llenar lista
            node = self.playlist.head
            while node:
                self.playlist_listbox.insert(tk.END, str(node.song))
                node = node.next

# ------------------- Bloque principal -------------------
if __name__ == "__main__":
    pygame.mixer.init()
    root = tk.Tk()
    app = MusicApp(root)
    root.mainloop()
