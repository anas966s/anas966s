# How the page is made

Everything on the profile page is generated from this folder.

| File | What it does |
| --- | --- |
| `film.py`, `city.c` | the city: lays out the streets so they spell the name, flies the camera and ray traces the frames |
| `rooms.py`, `vox.c` | the street and the floors under it: voxel models lit by a path tracer that keeps the light of every switch in its own picture |
| `facts.py` | what the screens in the rooms show: trains the small network, solves the maze, lists the program |
| `mips_check.py` | runs the machine code written on the roofs in an emulator |
| `loops.py` | plays the switches: mixes the light of every lamp over time and films each room |
| `page.py` | the words, the switch timing, the SVG files and `README.md` |

## Changing the words

Edit `WORDS` in `page.py`, then:

```sh
pip install fonttools uharfbuzz brotli numpy opencv-python-headless
cd scripts && mkdir -p fonts && cd fonts
for f in @fontsource-variable/handjet @fontsource/ibm-plex-sans @fontsource/ibm-plex-sans-arabic @fontsource/tiny5; do
  npm pack $f && mkdir -p $(basename $f) && tar -xzf *$(basename $f)-[0-9]*.tgz -C $(basename $f) && rm *.tgz
done
cd ../.. && python3 scripts/page.py
```

## Rendering again

```sh
pip install pillow scipy capstone unicorn
cd scripts
gcc -O3 -march=native -ffast-math -fno-finite-math-only -fopenmp city.c -o city -lm
gcc -O3 -march=native -ffast-math -fopenmp vox.c -o vox -lm
python3 mips_check.py                 # prints Anas Shogdar
python3 film.py wide 1200x676         # needs ffmpeg with SVT-AV1 and libwebp
python3 film.py tall 600x750
python3 film.py map 3000x1690
python3 rooms.py street,ai,systems,algorithms,machine,root 1500 96
python3 loops.py street ai systems algorithms machine root
python3 page.py
```
