# How the page is made

Everything on the profile page is generated from this folder.

| File | What it does |
| --- | --- |
| `drive.c`, `layers.py` | the film at the top: a car passes behind the letters, its headlights are traced through them, and the street reflects the scene in digits |
| `learn.py`, `net.py`, `lines.c` | trains a network of 6,289 numbers to draw a name, then films every weight while it learns |
| `systems.py` | a section through a building under the street |
| `maze.py` | builds a maze, solves it with breadth-first search and animates both the flood and the way out |
| `city.py`, `map.py` | the city with a program on its roofs, and the full map of it |
| `gate.py` | the gate, and the lamp beside it |
| `mips_check.py` | runs the machine code written on the roofs in an emulator |
| `sheet.py`, `lettering.py` | the line, the colours, and type turned into outlines |
| `page.py` | the words, and `README.md` itself |

## Changing the words

Edit `page.py`, then run `python3 scripts/page.py`.

## Drawing again

```sh
pip install fonttools uharfbuzz brotli numpy cairocffi opencv-python-headless pillow capstone unicorn
cd scripts && mkdir -p fonts out && cd fonts
for f in ibm-plex-mono ibm-plex-sans-arabic big-shoulders-display; do
  npm pack @fontsource/$f && mkdir -p $f && tar -xzf fontsource-$f-*.tgz -C $f && rm fontsource-$f-*.tgz
done
cd ..
for f in systems maze city gate map page; do python3 $f.py; done
python3 mips_check.py     # prints Anas Shogdar
./films.sh                # needs gcc and an ffmpeg with SVT-AV1
```
