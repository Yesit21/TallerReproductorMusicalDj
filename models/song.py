class Song:
    def __init__(self, title, artist, path, duration=0):
        self.title = title
        self.artist = artist
        self.path = path
        self.duration = duration  # in seconds

    def __str__(self):
        return f"{self.title} - {self.artist}"
