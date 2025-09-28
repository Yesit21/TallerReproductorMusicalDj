import threading
import random
import tkinter as tk
import pygame

class RealEqualizer:
    def __init__(self, root, audio_path, x=500, y=100, num_bars=30, bar_width=12, max_height=200):
        self.root = root
        self.audio_path = audio_path
        self.num_bars = num_bars
        self.bar_width = bar_width
        self.max_height = max_height
        self.colors = ["#0B3D91", "#4B0082", "#1F305E", "#3A0071", "#2C2C54", "#2A2A72"]

        self.eq_canvas = tk.Canvas(root, width=num_bars*bar_width, height=max_height, bg="#1a1a1a", highlightthickness=0)
        self.eq_canvas.place(x=x, y=y)

        self.eq_bars = [self.eq_canvas.create_rectangle(
                            i*bar_width, max_height, i*bar_width+bar_width-2, max_height,
                            fill=random.choice(self.colors))
                        for i in range(num_bars)]

        self.last_values = [0]*num_bars
        # Simular ecualizador sin FFmpeg
        threading.Thread(target=self.simulate_equalizer, daemon=True).start()

    def simulate_equalizer(self):
        while True:
            if not pygame.mixer.music.get_busy():
                # Reset bars when not playing
                for i in range(self.num_bars):
                    self.eq_canvas.coords(self.eq_bars[i],
                                          i*self.bar_width,
                                          self.max_height,
                                          i*self.bar_width+self.bar_width-2,
                                          self.max_height)
                self.root.after(100, self.simulate_equalizer)
                break

            for i in range(self.num_bars):
                # Simular valores: bajos más altos, con variación Dub
                base_height = random.randint(20, self.max_height//2)
                if i < 10:  # Bajos Dub: más prominentes
                    base_height = random.randint(self.max_height//3, self.max_height)
                self.last_values[i] = 0.7*self.last_values[i] + 0.3*base_height

                self.eq_canvas.coords(self.eq_bars[i],
                                      i*self.bar_width,
                                      self.max_height-self.last_values[i],
                                      i*self.bar_width+self.bar_width-2,
                                      self.max_height)

                # Énfasis Dub en bajos
                if i < 10:  # Bajos
                    color = "#00FF00" if self.last_values[i] > self.max_height*0.6 else "#FFFF00"  # Verde para bajos Dub
                else:
                    color = random.choice(self.colors)
                self.eq_canvas.itemconfig(self.eq_bars[i], fill=color)

            self.root.update()
            pygame.time.wait(50)  # 20 FPS
