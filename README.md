# CaptionShift

Move subtitles earlier or later by a signed number of milliseconds. CaptionShift reads a UTF-8 SubRip file, checks every cue, then writes a new file. It runs locally with Python 3.11 or later and the standard library.

## One-minute demo on macOS

Open Terminal in the project folder and run these commands. A fresh temporary directory lets you repeat the demo without overwriting a previous result.

```sh
demo_dir=$(mktemp -d)
python3 captionshift.py examples/crossing.srt "$demo_dir/synced.srt" --offset -1000
cat "$demo_dir/synced.srt"
```

The negative offset moves each cue one second earlier. The traffic cue originally ends at 900 ms and drops out. “Wait here.” originally runs from 400 to 1600 ms. Its shifted start falls before the clip, so CaptionShift starts it at zero and renumbers it as cue 1.

The run reported two cues written and one dropped. The resulting file contained:

```srt
1
00:00:00,000 --> 00:00:00,600
Wait here.

2
00:00:01,250 --> 00:00:03,050
The light changed.
Let's cross.
```

## Use your own subtitles

```sh
python3 captionshift.py original.srt adjusted.srt --offset +350
```

This moves captions 350 ms later. Choose a new output filename each time. CaptionShift preserves caption text and order, including multiline captions, and numbers surviving cues from 1. An optional positive multiplier, such as `--scale 1.01`, adjusts gradual drift before the offset is added.

**Limitation.** Timing adjustments apply to the whole file. A single misplaced cue needs an individual edit.

## Tests

```sh
python3 -m unittest -v
```

Verified with Python 3.14.2. All seven tests passed.

## Personal demonstration

Record a short clip and write three captions for it. Pick a sound or line with a clear start and compare its playback time with the corresponding subtitle start. Subtract the subtitle time from the playback time to get the signed offset in milliseconds. Run CaptionShift with that offset, then show one cue before and after and explain how you measured it.
