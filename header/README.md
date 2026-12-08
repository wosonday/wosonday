# Profile header

Builds `assets/lighthouse-storm.webp`. Run from the repository root (PowerShell):

```powershell
node header/capture_frames.js header/lighthouse-wide.html $env:TEMP\lh-frames 16 12
python header/build_header.py $env:TEMP\lh-frames
```

- `lighthouse-wide.html`: the scene used for the header
- `lighthouse.html`: the original portrait scene, kept for reference
- `capture_frames.js`: screenshots the scene frame by frame (Node 22+, Edge)
- `build_header.py`: crop, brightness, border and WebP encoding (Pillow)
