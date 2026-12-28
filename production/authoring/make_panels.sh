set -eu
for series in L01 L02 L03 L04 A01 A02 A03 B01 B02 B03 B04; do
 if [[ $series == L* ]]; then grid=2x3; id=L; offset=$(( (${series:2:1}-1)*6 )); else grid=3x2; id=$series; offset=0; fi
 path=book/04_stories/$id
 cp "$series.png" "$path/board-${series}.png"
 magick "$series.png" -crop "$grid@" +repage +adjoin tmp/board-%d.png
 for i in {0..5}; do
   target=$(printf 'K%02d' $((i+1+offset)))
   magick tmp/board-$i.png -shave 3x3 "$path/$target.png"
 done
done
for set in Alt Cover0 Cover1; do
 magick "$set.png" -crop 2x2@ +repage +adjoin tmp/"$set"%d.png
done
cutout(){ magick "tmp/$1.png" -shave 6x6 "book/05_thumbnails/$2.png"; }
cutout Cover00 L
cutout Cover01 A01
cutout Alt2 A02
cutout Cover03 A03
cutout Alt0 B01
cutout Cover11 B02
cutout Cover12 B03
cutout Cover13 B04
