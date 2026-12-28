set -eu
for id in A01 A02 A03 B01 B02 B03 B04 L; do
  test -s tmp/$id/frames.txt || { echo "Run proof.py first"; exit 1; }
  n=1488; [[ "$id" = L ]] && n=18720
  ffmpeg -v error -y -f concat -safe 0 -i tmp/$id/frames.txt -vf 'fps=24,format=yuv420p' -frames:v $n -pix_fmt yuv420p -an -c:v libx264 -threads 3 -crf 17 -tune stillimage -preset veryfast -movflags +faststart book/04_stories/$id/timing.mp4
  echo "$id done"
done
