import tkinter as tk
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw
from viewer import Viewer

try:
    import augment_audio
except ImportError:  # scipy missing: the other data types still work
    augment_audio = None

MAX_SECONDS = 10

@lru_cache(maxsize=64)
def load(path):
    import soundfile
    x, sr = soundfile.read(path, dtype="float32", always_2d=True)
    x = x[:sr * MAX_SECONDS].mean(axis=1)
    if len(x) < 2048:
        raise ValueError("clip is too short")
    return x, sr

class AudioViewer(Viewer):
    TITLE, MIN_CELL = "Audio", 320
    AUGS = augment_audio.AUGS if augment_audio else []
    EXTENSIONS = {".wav", ".flac", ".ogg"}
    load = staticmethod(load)

    def augment(self, data, args):
        if augment_audio is None:
            raise ImportError("audio needs scipy: pip install -r requirements.txt")
        return augment_audio.apply(data, *args)

    def picture(self, original, result, width):
        """Waveform on top, spectrogram (0 to Nyquist) below."""
        x, wave_h, spec_h = result[0], int(width * 0.2), int(width * 0.4)
        total = max(len(x), len(original[0]))
        used = max(1, width * len(x) // total)
        img = Image.new("RGB", (width, wave_h + spec_h), "white")
        draw = ImageDraw.Draw(img)
        for col, part in enumerate(np.array_split(x, used)):
            if len(part):
                draw.line((col, (1 - part.max()) * wave_h / 2, col, (1 - part.min()) * wave_h / 2), fill="black")
        frames = np.lib.stride_tricks.sliding_window_view(x, 1024)[::256] * np.hanning(1024)
        db = 20 * np.log10(np.abs(np.fft.rfft(frames)) / 256 + 1e-6)
        shade = (np.clip((db + 80) / 80, 0, 1) * 255).astype(np.uint8)
        img.paste(Image.fromarray(255 - shade.T[::-1]).resize((used, spec_h)), (0, wave_h))
        return img

    def buttons(self, cell, data, result):
        row = tk.Frame(cell)
        row.pack(anchor="w")
        for text, clip in (("Play", result), ("Original", data)):
            tk.Button(row, text=text, command=lambda c=clip: self.play(c)).pack(side="left")

    def play(self, clip):
        try:
            import sounddevice
            sounddevice.play(np.asarray(clip[0], dtype=np.float32), clip[1])
        except Exception as err:  # missing library or no output device
            self.status.config(text=f"Cannot play audio: {err}")

    def hide(self):
        try:
            import sounddevice
            sounddevice.stop()
        except Exception:
            pass
        super().hide()
