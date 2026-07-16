# Davinci Resolve Silence Cutter

Inspired by a tool that I saw on Instagram, I wanted to recreate a tool that scans clips on a DaVinci Resolve timeline track, detects silent regions in
the audio using ffmpeg's `silencedetect` filter and splits each clip at those detected points

## Requirements

- DaVinci Resolve **Studio** (paid, for some reason the free version doesn't let this program run at all)
- ffmpeg installed on computer root

**macOS**

```bash
export RESOLVE_SCRIPT_API="/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting"
export RESOLVE_SCRIPT_LIB="/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/Libraries/Fusion/fusionscript.so"
export PYTHONPATH="$PYTHONPATH:$RESOLVE_SCRIPT_API/Modules/"
```

**Windows (PowerShell)**

```powershell
$env:RESOLVE_SCRIPT_API="$env:PROGRAMDATA\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting"
$env:RESOLVE_SCRIPT_LIB="C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll"
$env:PYTHONPATH="$env:PYTHONPATH;$env:RESOLVE_SCRIPT_API\Modules\"
```

## Configuration

For custom values,

- `TRACK_INDEX` — which video track to process (default `1`)
- `NOISE_THRESHOLD_DB` — threshold of silence to be considered silent (default `-35` dBFS)
- `MIN_SILENCE_DURATION` — shortest silence worth cutting at (default `0.5`s)
- `SILENCE_CLIP_COLOR` — defaults to `"Red"`, any clip color works

## Important notes

Still under development, currently an MVP. To prevent file or data loss and corruption, back your project up. (File > Project Timelines > Duplicate
Project, or export the timeline)
