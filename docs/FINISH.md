# Finish an existing MP4 on Windows

Choose **copy** for a soundtrack change or **auto** to burn captions into the picture. The helper uses Python 3.10+ and FFmpeg. It runs locally from the Astra root in PowerShell.

```powershell
py -3 scripts/finish.py "My film/video.mp4" --audio "My film/mix.wav" --encoder copy --out "My film/new mix.mp4"
py -3 scripts/finish.py "My film/video.mp4" --audio "My film/mix.wav" --subs "My film/captions.ass" --fonts "My film/fonts" --encoder auto --out "My film/final.mp4"
```

**Start with a clean picture.** Astra's default captions are already part of the pixels. To change their wording, style or timing later, add `--no-captions` when you make the film. Astra still writes `captions.srt`. The helper accepts that SRT directly. For styled ASS captions, convert the SRT once, then edit the ASS styles and events.

```powershell
python -m astra make --script examples/farm.txt --out renders/farm-clean --no-captions
ffmpeg -n -i renders/farm-clean/captions.srt renders/farm-clean/captions.ass
py -3 scripts/finish.py renders/farm-clean/video.mp4 --audio renders/farm-clean/mix.wav --subs renders/farm-clean/captions.ass --fonts astra/fonts --out renders/farm-clean/final.mp4
```

Use a Python environment with Astra installed for the first command. The other two steps work independently of the 3D engine.

## What each pass does

ModernGL or Blender draws the 3D frames. FFmpeg reads an existing video, optionally draws subtitles with libass, encodes the video and packages it with audio. AMD AMF accelerates the H.264 encoding step. Rendering the scene, drawing subtitles and encoding AAC have separate costs. Reuse the clean render when editing only audio or text.

| Option | Effect |
| --- | --- |
| `--encoder auto` | Default. Tests one frame with AMD AMF. Falls back to libx264 if the probe fails, times out or the real AMF encode fails. |
| `--encoder h264_amf` | Requires a compatible AMD GPU, driver and FFmpeg build. Targets 8 Mb/s. Fails if AMF cannot run. |
| `--encoder libx264` | CPU encoding at CRF 18 with the veryfast preset. File size depends on the picture. |
| `--encoder copy` | Keeps the original video packets. Requires an MP4-compatible video stream. Omit `--subs` because burning text changes pixels. |
| `--audio` | Replaces the soundtrack with the first audio stream from this file. Otherwise uses the source's first audio track if available. Audio is encoded to AAC at a 192 kb/s target. |
| `--shortest` | Stops when either track ends. By default an external mix is padded with silence or trimmed to follow the picture. |
| `--duration 10` | Caps the result at about ten seconds. Frame and packet boundaries can shift the endpoint, especially with stream copy. |
| `--out` | Chooses a new MP4. The default for `video.mp4` is `video-finished.mp4` in the same folder. Existing files are protected. |

With `--subs`, choose a font directory with `--fonts` or let the helper look for `fonts` beside the subtitle file, then in the current directory, then in `astra/fonts`. Use the font's family name in the ASS style. The helper stages the subtitles and font files under simple temporary names, so quoted absolute Windows paths and paths with spaces work.

## Direct FFmpeg commands in PowerShell

Install FFmpeg with `winget install Gyan.FFmpeg` if needed and open a new terminal. Run the following commands inside the folder containing `video.mp4`, `mix.wav`, `captions.ass` and the `fonts` directory. Relative filter paths avoid escaping Windows drive letters. Choose one export. Each command protects existing files with `-n`.

**Check the build and test the AMD driver**

```powershell
ffmpeg -hide_banner -filters | Select-String 'subtitles'
ffmpeg -hide_banner -encoders | Select-String 'h264_amf|libx264'
ffmpeg -hide_banner -f lavfi -i "color=black:s=1280x720:r=30" -frames:v 1 -c:v h264_amf -b:v 8M -pix_fmt yuv420p -f null -
```

**AMD with burned captions**

```powershell
ffmpeg -n -i video.mp4 -i mix.wav -map 0:v:0 -map 1:a:0 -vf "subtitles=captions.ass:fontsdir=fonts" -c:v h264_amf -b:v 8M -pix_fmt yuv420p -af apad -shortest -c:a aac -b:a 192k -movflags +faststart final-amd.mp4
```

**CPU fallback with burned captions**

```powershell
ffmpeg -n -i video.mp4 -i mix.wav -map 0:v:0 -map 1:a:0 -vf "subtitles=captions.ass:fontsdir=fonts" -c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p -af apad -shortest -c:a aac -b:a 192k -movflags +faststart final-cpu.mp4
```

**Soundtrack change only**

```powershell
ffmpeg -n -i video.mp4 -i mix.wav -map 0:v:0 -map 1:a:0 -c:v copy -af apad -shortest -c:a aac -b:a 192k -movflags +faststart final-mix.mp4
```

Check the saved file with `ffprobe -v error -show_entries stream=codec_name,duration -of csv final-cpu.mp4` and play the first and last spoken lines. Verify caption timing, glyphs and audio level before sharing.

## Verification

A Linux run with FFmpeg 7.1.5 used a 13-frame Astra farm render, a stereo mix and ASS captions. Auto selected libx264. A decoded frame showed the captions. The test suite also compares copied video packet hashes, checks replacement audio and silence padding, and simulates a failed AMF encode after a successful probe. Native Windows PowerShell and successful AMD hardware encoding still need a compatible machine.
