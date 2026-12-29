# Augmentation Viewer

## Run
    pip install -r requirements.txt
    python app.py /path/to/dataset

The path is optional: you can also type it in the Dataset box or click Browse.
Tkinter ships with most Python installs (on Ubuntu/Debian: `sudo apt install python3-tk`).

## Dataset layout
    dataset/
      class_a/  img1.jpg ...
      class_b/  img1.jpg ...

Images are center-cropped to 224x224 for preview. Source files are never modified.

## Files
- `app.py`: interface
- `augment.py`: augmentations, applied in the order listed
- `dataset.py`: folder scanning and image loading
