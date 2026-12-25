# Midnight in Code · 2027

A single spark draws a spiral. As it unwinds, 50,933 characters settle into the branches of a fir tree. The spark lights 20 glass ornaments one by one. At 16.68 seconds the clock begins its ten-second countdown. At midnight 2027 appears above the tree amid fireworks, and the tree dissolves into the opening spiral.

The scrolling Python at the bottom comes from the actual `new_year` function. Its line numbers are real. The highlight follows the animation timeline.

## Render it yourself

Use 64-bit Python 3.13 and FFmpeg with libx264 and AAC on your PATH. The first run compiles `light.cpp` in the project directory. On Windows install Visual Studio Build Tools with Desktop development with C++ (x64). On Linux install a C++ compiler and DejaVu fonts. Font substitutions can change the lettering.

Download the repository ZIP and open a terminal in the extracted `new-year-2027` folder. In a fresh virtual environment run

```sh
python -m pip install -r requirements.txt
python new_year.py --check
python new_year.py --stills 3 19.4 27.6 30.8
python new_year.py
```

The check compares the frames at 0 and 35.5 seconds. The MP4 contains 1,065 frames at 30 fps (1080 × 1920), stopping one frame before the repeated endpoint. The default output is `New-Year-2027.mp4` with silent audio. Existing videos are protected. Use `--output Take-2.mp4` for another take or `--jobs 1` to reduce memory use.

## Sound and timing

The original Short uses “Jingle Bells Calm” by Relaxia Dawn. The recording is omitted. To use your own audio, supply at least 36.2 seconds with `python new_year.py --audio "my-track.wav" --output Music.mp4`. The program blends a short tail into the opening. The animation uses fixed cues, so align your main accent at 26.68 seconds.

## Explore the code

- Edit `score` to change the ornaments, their colors and ignition times.
- Edit `new_year` for the choreography. Keep the markers in `source` in sync with any renamed lines.
- See `light.cpp` for the C++ rendering engine shared with [Christmas in Code](https://github.com/vauldn/christmas-in-code/tree/b5d2e5ebe326d359a0081a341c7c2c78ae2dc820).

Created with Astra. Happy New Year!
