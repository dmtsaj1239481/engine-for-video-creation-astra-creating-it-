set -eu
names=(crossing lane house tatami konbini school car cabin)
for i in 0 1 2 3; do
 magick Place$i.png -crop 2x2@ +repage +adjoin tmp/set%d.png
 for j in 0 1; do
  for tod in 0 1; do
   name=${names[$((2*i+j))]}; time=day; if ((tod)); then time=night; fi
   magick tmp/set$((2*j+tod)).png -shave 4x4 book/02_places/"$name-$time.png"
  done
 done
done
cp Props?.png book/03_props
cutrow(){ magick "Props$1.png" -crop "1536x$3+0+$2" +repage book/03_props/"$4.png"; }
cutrow 0 0 255 umbrella
cutrow 0 255 225 car
cutrow 0 480 258 bicycle
cutrow 0 738 286 randoseru
cutrow 1 0 255 intercom
cutrow 1 255 255 futon
cutrow 1 510 237 cake
cutrow 1 747 277 recorder
