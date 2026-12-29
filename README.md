# Augmentation Viewer

## TODO
Update Readme with setup instructions + intent and walkthough

## Run
    pip install -r requirements.txt
    python app.py /path/to/dataset

The path is optional: you can also type it in the Dataset box or click Browse.
Tkinter ships with most Python installs (on Ubuntu/Debian: `sudo apt install python3-tk`).

## Dataset layout
    dataset/<class name>/<files>

- Images: jpg, png, bmp, webp, gif, tif (center-cropped to 224x224)
- Audio: wav, flac, ogg (mixed to mono, first 10 s). Playback on Linux may need `libportaudio2`.
- Time series: one series per csv or npy file, one row per time step, one column per channel.
  CSV columns headed time, timestamp, date or index are ignored.

Source files are never modified.

## Files
- `app.py`: start menu
- `viewer.py`: interface shared by all data types
- `image_mode.py`, `audio_mode.py`, `series_mode.py`: loading and drawing per type
- `augment.py`, `augment_audio.py`, `augment_series.py`: augmentations
- `dataset.py`: folder scanning and image loading
