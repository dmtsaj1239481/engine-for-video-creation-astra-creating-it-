# Small inputs

Use farm.txt for a spoken draft, space.srt for timed captions with silent narration or wind.txt and wind.json together for a custom scene.

```sh
python -m astra make --world farm --script examples/farm.txt --tts espeak --align estimate --out renders/first
python -m astra make --world space --transcript examples/space.srt --tts silent --out renders/second
python -m astra make --world custom --assets examples/wind.json --script examples/wind.txt --aspect 16:9 --out renders/third
```

The wind script places panels beside the lodge. The platform represents a small neighborhood. Scale and timing are chosen for a short demonstration.
