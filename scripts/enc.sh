#!/bin/bash
# raw rgb48 frames on stdin -> a looping avif: width height fps out quality.  The small shifts of y and v keep #0d1117 the colour of the page in browsers.
ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb48le -s $1x$2 -r $3 -i - -vf "scale=out_color_matrix=bt709:out_range=pc,format=yuv420p10le,lutyuv=y='val-1':v='val+2'" -c:v libsvtav1 -crf $5 -preset 4 -g 240 -pix_fmt yuv420p10le -colorspace bt709 -color_primaries bt709 -color_trc iec61966-2-1 -color_range pc -svtav1-params "tune=0:enable-variance-boost=1" -loop 0 -f avif $4
