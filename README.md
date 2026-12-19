# Look What AI Coded for Christmas 🎄

A 35-second Christmas animation built from 52,132 tiny characters. Three lanterns light up in turn, a golden garland climbs the branches, and the tree dissolves into the spiral that opens the loop.

The code scrolling below the tree comes straight from the Python function `carol(t)`. Its highlight follows the music. Python animates the scene and a small C++ renderer draws the individual characters with subpixel precision.

## Make your own copy

Download **Code → Download ZIP**, extract the folder and open a terminal there. You need Python 3.10 or later, a C++ compiler and FFmpeg with libx264 on your PATH. On Windows, install the **Desktop development with C++** workload in Visual Studio Build Tools. The first run compiles the helper automatically.

```sh
python -m pip install -r requirements.txt
python carol.py --stills 0 7.5 18 31.8
python carol.py --silent
```

The second command saves preview frames as PNG files. The last renders **Christmas.mp4** at 1080 × 1920, 30 fps. Choose a new output name if the file already exists. The original used Consolas and Garamond Italic on Windows. The script also looks for substitute fonts, including DejaVu Sans Mono and DejaVu Serif Italic.

## Music

The animation was timed to *Carol of the Bells* performed by the Choir of Canterbury Cathedral. The recording is not included. To add your own music, provide a prepared 35-second WAV file or use the MP3 option for a recording with the original timing.

```sh
python carol.py mix.wav with-music.mp4
python carol.py recording.mp3 from-recording.mp4
```

The MP3 option starts at 1.307 seconds, adjusts the volume and carries a short echo across the loop. Use music you have permission to publish.

## Explore the animation

In [carol.py](carol.py), try changing the RGB values of `ruby`, `blue` and `amber` in `carol(t)`. Change `greeting()` to customize the message. The tree geometry lives in `fir()` and the bronze lanterns in `construct()`. [light.cpp](light.cpp) handles glyph rendering and brightness.
