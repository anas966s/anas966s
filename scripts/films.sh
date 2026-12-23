#!/bin/bash
# the two films of the page: the car behind the name, and the network that learns to write it
set -e; cd "$(dirname "$0")"; A=../assets; mkdir -p out
gcc -O3 -march=native -ffast-math -fopenmp drive.c -o drive -lm; gcc -O3 -march=native -ffast-math -shared -fPIC lines.c -o lines.so -lm
python3 layers.py; python3 learn.py
for k in wide: tall:-m; do d=${k%%:*}; m=${k#*:}; read -r W H _ <<< "$(cat out/$d/meta.txt)"
  ./drive out/$d 30 12 | ./enc.sh $W $H 30 $A/header$m.avif $([ $d = wide ] && echo 28 || echo 30)
  STILL=1 ./drive out/$d 30 12 104 | ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb48le -s ${W}x$H -i - -frames:v 1 -quality 90 $A/header$m.webp
  python3 net.py $d $A/network$m.avif $([ $d = wide ] && echo 42 || echo 45)
  python3 net.py $d t=9.3 out/network$m.png; ffmpeg -y -loglevel error -i out/network$m.png -quality 90 $A/network$m.webp
done
