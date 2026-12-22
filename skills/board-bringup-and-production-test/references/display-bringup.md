# Display Bring-Up Reference

Applies the arduino-skill-contract physical-world gate to displays. Log
output proves code runs; it does not prove the panel received correct
signals. An agent cannot see the screen, so it optimises the log unless
given visual evidence. Build success is not display evidence.

## Evidence chain

1. **Board profile (JSON)** — panel, pins, resolution, offsets, invert,
   colour order, SPI frequency, touch controller and address. Agent cites
   the profile, never example defaults. Validate with
   `scripts/validate_display_profile.py`.
2. **Layered bring-up** — backlight, raw init, solid colours, bars and
   border, gradient, touch scan. Each layer photographed before the next.
   Generate the diagnostic sketch with `scripts/generate_display_diag.py`.
3. **Screenshot or photo** — framebuffer dump proves what code drew, not
   what the panel shows; offset, invert and backlight faults can leave a
   perfect dump on a black panel. Photo is the ground truth.
4. **Golden compare** — solid colour plus border/crosshair reference;
   re-photograph after driver changes.

## Symptom map

| Symptom | Layer | Check first |
|---|---|---|
| All black, no glow | Power / backlight | BL pin voltage, panel VCC 3.3 V, common ground |
| Uniform white or grey | Backlight on, not initialised | Wiring, CS/DC/RST pins, init sequence |
| Backlight on, black picture | SPI or init not landing | Pin map vs profile, SPI mode, frequency |
| Picture shifted or framed | Offset | x/y offset axis; 240x240 panels sit in 240x320 frame memory |
| Red and blue swapped | Colour order | MADCTL (0x36) BGR bit 0x08 |
| White shown as black | Invert | Inversion on (0x21) for IPS, off (0x20) for TN |
| Colours right, touch dead | Touch bus | I2C scan: FT6336 0x38, CST816 0x15, GT911 0x5D/0x14; touch power and reset |

## ST7789 parameter notes

- IPS panels usually need inversion on; TN panels do not.
- MADCTL controls rotation and RGB/BGR order; both come from the profile.
- Datasheet SPI write limit is about 15 MHz; 40 MHz is over-spec and
  depends on module and routing. Bring up at 10 MHz, raise after proof.
- Offset on the wrong axis pushes the whole image out of the visible area:
  backlight on, log normal, picture black.

## Test patterns

- Solid white/black/red/green/blue/grey: dead pixels, uniformity, tint.
- Colour bars: channel order and bleeding.
- Gradient ramp: banding and colour depth.
- 1-pixel grid or checkerboard: native resolution, scaling, offset.
- Border plus corner marks plus crosshair: overscan, offset, rotation.

## Hardware UI quality

Give the agent eyes, a system, and constraints; never free rein.

- **Screenshot loop**: simulator or framebuffer dump; agent screenshots its
  own UI and iterates visually. For LVGL projects, the lvgl-preview skill
  (wedsamuel1230/lvgl-preview-agent-skill) covers simulator preview; a
  passing desktop preview is not evidence the physical display works.
- **Design tokens**: colours, font sizes, spacing fixed in one JSON file;
  component code uses token names, never raw hex. Lint with
  `scripts/ui_lint.py`.
- **Constraints (240x320 TFT)**: touch target at least 44 px, gap at least
  8 px, font at least 14 px, at most 3 primary colours, contrast at least
  WCAG AA 4.5:1 with 7:1 as the TFT target.
- **Reference images**: 2-3 interfaces the owner likes, named as the taste
  anchor. AI-generated images are mood reference only, never UI assets
  with text.
- **Self-score rubric** after each screenshot, evidence per dimension:
  hierarchy (understandable in 3 seconds, main number largest), spacing
  and alignment, touch size and placement, colour and contrast,
  consistency with tokens and previous screens. Accept only revisions
  whose score strictly improves; at most three rounds, then hand to human.

## Limitations

Diagnostic sketch generation is host-validated only: not compiled, not
on-board verified. Serial screenshot capture and golden image compare
scripts are deferred; they need PNG handling beyond the current
standard-library whitelist.
