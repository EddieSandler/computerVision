# ComputerVision UI Automation
*GIMP SVG paths + ORB/TM anchor detection for robust UI automation*

## Overview

This project enables robust UI automation by turning GIMP-annotated screenshots into runnable automation scripts:

1. **Mark elements** as Paths in GIMP (including one named `grid_anchor`)
2. **Export paths** to an SVG (vector only)
3. **Convert** the SVG into Python data (element offsets relative to grid_anchor)
4. **At runtime**, the app finds the anchor on your screen and computes each element's live coordinates to click/type

### Why This Approach?

- **Robust and explainable**: Actions are anchored to real visual features
- **Flexible positioning**: Window can move; anchor re-localizes positions
- **Visual editing**: Edit targets visually (SVG paths), not by fragile selectors

### How It Works

1. In GIMP, create one path on a screen feature as reference (`grid_anchor`), and one path per interactive element (e.g., `quest_love`)
2. The converter computes offsets from the anchor to each element in screenshot pixels
3. At runtime, we find where the anchor appears on your live screen (using ORB feature matching with multi-scale template matching fallback)
4. For each element: `live position = anchor_position + offset`, then we click/type there

## Repository Structure

```
computerVision/
├── run_automation.py           # CLI entrypoint to run a profile
├── profiles/
│   └── demo_login.py          # Example profile (anchor-only or click elements)
├── generated_classes/
│   └── elements.py            # Generated from SVG by the converter
├── templates/
│   ├── annotated.svg          # GIMP-exported paths (vectors only)
│   ├── anchor.png             # Anchor template (RGB PNG crop)
│   ├── anchor_orb_debug.png   # ORB debug overlay (when debug=True)
│   └── anchor_tm_ms_debug.png # Multiscale TM debug overlay
├── tools/
│   └── convert_paths.py       # Converts SVG paths → Python ELEMENTS
├── runtime/
│   └── pipeline.py            # Runs steps with context
├── actions/
│   ├── mouse.py               # Click/move helpers (pyautogui)
│   └── keyboard.py            # Typing helper
├── cv/
│   ├── anchor.py              # ORB-first anchor detection, TM-multiscale fallback
│   └── match.py               # Transforms (Ax,Ay)+(dx,dy)
└── tests/
    └── test_convert_paths.py  # Example converter test
```

## Prerequisites

- **Python 3.11+**
- **GIMP** (for creating/naming paths)
- **OS permissions** for automation (macOS: Privacy & Security → Accessibility)

### Installation

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Usage Guide

### Step 1: Create and Export Paths in GIMP

1. **Open your screenshot** in GIMP
2. **Open Paths dock**: Windows → Dockable Dialogs → Paths
3. **Use Paths Tool (B)**:
   - Click once on a distinctive feature and rename that path to `grid_anchor`
   - Click once at each target element and rename paths (e.g., `quest_love`)
   - Use simple names: letters, digits, underscores
4. **Ensure visibility**: The "eye" icon should be on for each path
5. **Export paths to SVG**:
   - File → Export As…
   - Name: `annotated.svg`
   - Folder: `computerVision/templates`
   - Click Export → ensure "Export Paths" is checked → Export

### Step 2: Create Anchor Template

From the same screenshot:
1. **Crop** a tight but context-rich region of the anchor (include surrounding edges/letters/background)
2. **Save** as RGB PNG to `computerVision/templates/anchor.png`

### Step 3: Convert SVG to Python Elements

```bash
cd computerVision
python tools/convert_paths.py \
    --paths templates/annotated.svg \
    --anchor grid_anchor \
    --out generated_classes/elements.py
```

Open `generated_classes/elements.py` to confirm your element names are present in `ELEMENTS`.

### Step 4: Run the Automation

**Dry run** (no clicks; saves debug overlays):
```bash
python run_automation.py --dry-run --debug
```

**Live run** (moves/clicks—be careful):
```bash
python run_automation.py --debug
```

### Expected Output

- Logs indicating the detector used:
  - **ORB**: `good matches = N` (aim for N ≥ 8–12)
  - **TM fallback**: best score should be ≥ ~0.5
- `"Anchor located at: (Ax, Ay)"`
- `"Available elements: [...]"`
- For click steps: coordinates and `[dry-run]` or `[real]` click log

## Detection Details

### Anchor Detection Strategy

1. **ORB first** (robust): Finds keypoints in `anchor.png` and on screen, matches them, estimates homography, and projects anchor's top-left onto screen
2. **Multi-scale Template Matching (TM) fallback**: Searches `anchor.png` at several scales (0.8–1.2×) using normalized cross-correlation

### Debug Overlays

- `anchor_orb_debug.png`: Green quadrilateral shows where ORB believes the anchor maps
- `anchor_tm_ms_debug.png`: Green rectangle shows TM best match at chosen scale

### Creating Good Anchor Templates

- Include distinctive edges or text (logos/wordmarks work well)
- Add small margin of surrounding background for context
- Keep moderate size (roughly 80–150 px high)
- Save as RGB PNG (no alpha channel)
- Recreate from screenshot at current display scaling

### Tunable Parameters

Located in `cv/anchor.py`:

**ORB Parameters:**
- `nfeatures`: 3000–4000
- Lowe's ratio: 0.75–0.8
- Minimum good matches: 8–12

**TM Multi-scale:**
- Scales: (0.8, 0.9, 1.0, 1.1, 1.2)
- Acceptance threshold: ~0.50

## Troubleshooting

### Anchor Not Found
- Recreate `anchor.png` with more context
- Ensure current UI matches scale/zoom
- Check debug overlays to see matching attempts
- Relax ORB parameters (ratio 0.8, min matches 8) or rely on TM

### Low TM Score (~0.39)
- Use grayscale TM (already in code) and multi-scale
- Improve crop context and size

### Wrong Click Position
- Ensure SVG was annotated at same scale as current UI
- If scale changed, either re-export SVG or apply SCALE factor to offsets

### No Real Clicks
- **macOS**: Allow Terminal/IDE/Python under Privacy & Security → Accessibility
- Try `move_to(x, y)` before `click(x, y)` to visually confirm target

### Multi-Monitor Notes
- macOS coordinates are global across displays
- Origin (0,0) is usually top-left of primary monitor
- Coordinates can be negative for monitors to left/above—that's okay

## Extending the Automation

### Add More Elements

1. In GIMP, create additional paths (one click per target)
2. Rename them (e.g., `btn_play`, `input_search`)
3. Re-export `templates/annotated.svg` with "Export Paths"
4. Re-run converter:
   ```bash
   python tools/convert_paths.py \
       --paths templates/annotated.svg \
       --anchor grid_anchor \
       --out generated_classes/elements.py
   ```
5. Reference in your profile via `ELEMENTS["name"]`

### Anchor-Only Profile (CV Testing)

Keep only `wait_for_anchor` in `profiles/demo_login.py`:
- Returns when anchor is found and logs position
- Useful for validating ORB/TM without clicking

### Visual Confirmation of Target

```python
from PIL import Image, ImageDraw, ImageGrab
img = ImageGrab.grab()
d = ImageDraw.Draw(img)
d.ellipse((x-5, y-5, x+5, y+5), outline="red", width=3)
img.save("templates/click_debug.png")
```

### Scale Factor (UI Zoom Changes)

Quick fix in your profile before `transform_point`:
```python
SCALE = 1.0  # tune if needed
x, y = transform_point(ctx.anchor_pos, 
                      (el.offset[0]*SCALE, el.offset[1]*SCALE))
```
Better approach: re-annotate/re-export at current scale

### CLI Flags (Optional)

Add flags in `run_automation.py`:
- `--anchor templates/anchor.png`
- `--profile profiles/your_profile.py`
- `--scale 1.0`
- `--threshold 0.5`

## Testing

Run all tests:
```bash
pytest -q
```

### Example Tests
- `tests/test_convert_paths.py`: Ensures SVG paths parse and offsets compute relative to `grid_anchor`
- `tests/test_elements_generation.py` (optional): Writes temp `elements.py` and asserts element transforms correctly

## Useful Probes

Check anchor detection quickly:
```bash
python - << 'PY'
from pathlib import Path
from cv.anchor import locate_anchor_on_screen
print("pos:", locate_anchor_on_screen(Path("templates")/"anchor.png", debug=True))
PY
```

Inspect overlays in `templates/`: `anchor_orb_debug.png`, `anchor_tm_ms_debug.png`

## FAQ

**Q: Do I need the full screenshot saved?**
A: Optional. Runtime uses `anchor.png` and `annotated.svg`. Keeping the full screenshot in `assets/screenshot.png` helps for versioning and re-annotation.

**Q: What is ORB, and why use it?**
A: ORB (Oriented FAST and Rotated BRIEF) detects and matches distinctive points. It tolerates moderate zoom/rotation and minor appearance changes. We try ORB first, then fall back to multi-scale template matching.

**Q: Why does template matching sometimes fail?**
A: Color or scale/zoom changes, or a crop with too little texture. Using grayscale, adding context to `anchor.png`, and multi-scale search improves robustness.

**Q: Can coordinates be negative?**
A: Yes, on multi-monitor setups. The global origin can be on another display. As long as the target is visible, clicks can land correctly.

**Q: My element key is missing from ELEMENTS**
A: Rename the path in GIMP (Paths dock), re-export `annotated.svg` with "Export Paths," re-run the converter, and verify in `generated_classes/elements.py`.

**Q: macOS won't click**
A: Grant Accessibility permission (Privacy & Security → Accessibility) to Terminal/IDE/Python. Consider adding `move_to` before `click` to confirm motion.

## License

[Add your license here]

## Contributing

[Add contributing guidelines here]
