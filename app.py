"""Augmentation Viewer.  Usage: python app.py [dataset_path]"""
import sys
import tkinter as tk
from image_mode import ImageViewer
from audio_mode import AudioViewer
from series_mode import SeriesViewer

def main():
    root = tk.Tk()
    root.title("Augmentation Viewer")
    root.geometry("1200x750")
    root.option_add("*Font", ("Courier", 10))
    path = sys.argv[1] if len(sys.argv) > 1 else None
    menu, viewers = tk.Frame(root), {}  # viewers are kept, so settings survive a trip to the menu

    def back(viewer_class):
        viewers[viewer_class].hide()
        root.title("Augmentation Viewer")
        menu.pack(expand=True)

    def choose(viewer_class):
        menu.pack_forget()
        if viewer_class not in viewers:
            viewers[viewer_class] = viewer_class(root, lambda: back(viewer_class), path)
        viewers[viewer_class].show()

    tk.Label(menu, text="Data type").pack(pady=8)
    for c in (ImageViewer, AudioViewer, SeriesViewer):
        tk.Button(menu, text=c.TITLE, width=24, command=lambda c=c: choose(c)).pack(pady=2)
    menu.pack(expand=True)
    root.mainloop()

if __name__ == "__main__":
    main()
