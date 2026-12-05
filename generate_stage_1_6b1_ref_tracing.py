"""
Stage 1.6B.1 — Reference Silhouette, Ridge, Spur, Shoulder, Cliff & Terrace Tracing Generator.
Outputs:
  1) renders/stage_1_6b1/LocalOnly_Ref_ContourTracing_Overlay.png (local-only, gitignored)
  2) renders/stage_1_6b1/Stage16B1_Ref_Contour_Tracing.png (clean public schematic, zero copyrighted pixels)
  3) renders/stage_1_6b1/stage_1_6b1_contour_data.json (structured traced coordinates & modeling basis)
Run via:
  blender --background --python D:\\Projects\\SkyfrostNail\\generate_stage_1_6b1_ref_tracing.py
"""
import os
import json
import math
import numpy as np
import bpy

ROOT = r"D:\Projects\SkyfrostNail"
REF_IMG_PATH = os.path.join(ROOT, "references", "v6", "landmarks", "Snow-Covered_Path.png")
OUT_DIR = os.path.join(ROOT, "renders", "stage_1_6b1")
os.makedirs(OUT_DIR, exist_ok=True)

# Traced normalized (u, v) coordinates on Snow-Covered_Path.png (u: 0=left..1=right, v: 0=top..1=bottom)
CONTOURS = {
    "outer_silhouettes": {
        "color": (0.95, 0.16, 0.16),
        "thickness": 4,
        "label": "OUTER SILHOUETTE",
        "items": {
            "L_OUTER_SILHOUETTE": [
                [0.275, 0.000], [0.312, 0.048], [0.335, 0.072], [0.352, 0.125],
                [0.382, 0.165], [0.402, 0.195], [0.408, 0.160], [0.432, 0.155],
                [0.452, 0.195], [0.468, 0.220], [0.492, 0.270], [0.510, 0.325],
                [0.532, 0.378]
            ],
            "R_OUTER_SILHOUETTE": [
                [1.000, 0.015], [0.975, 0.042], [0.935, 0.082], [0.918, 0.135],
                [0.892, 0.220], [0.872, 0.245], [0.858, 0.315], [0.842, 0.425],
                [0.798, 0.515], [0.758, 0.595]
            ],
            "BG1_ESCARPMENT": [
                [0.478, 0.248], [0.525, 0.245], [0.542, 0.268], [0.618, 0.285],
                [0.688, 0.295], [0.745, 0.250], [0.818, 0.282], [0.855, 0.305]
            ],
            "BG2_TILTED_MASSIF": [
                [0.555, 0.255], [0.612, 0.145], [0.652, 0.152], [0.715, 0.188],
                [0.742, 0.248]
            ],
            "BG3_FAR_RIGHT_PEAK": [
                [0.718, 0.190], [0.725, 0.155], [0.785, 0.178], [0.855, 0.235],
                [0.885, 0.260]
            ]
        }
    },
    "primary_ridges": {
        "color": (1.00, 0.52, 0.05),
        "thickness": 3,
        "label": "PRIMARY RIDGE",
        "items": {
            "L_RIDGE_MAIN": [[0.135, 0.000], [0.195, 0.085], [0.265, 0.180], [0.335, 0.275], [0.415, 0.345]],
            "L_RIDGE_SPUR_PEAK": [[0.425, 0.160], [0.455, 0.235], [0.488, 0.315], [0.520, 0.395]],
            "R_RIDGE_MAIN": [[0.990, 0.045], [0.942, 0.155], [0.905, 0.285], [0.875, 0.435], [0.835, 0.575]]
        }
    },
    "secondary_spurs": {
        "color": (0.98, 0.86, 0.10),
        "thickness": 2,
        "label": "SECONDARY SPUR",
        "items": {
            "L_SPUR_1": [[0.175, 0.030], [0.215, 0.145], [0.250, 0.275]],
            "L_SPUR_2": [[0.250, 0.040], [0.295, 0.155], [0.340, 0.275]],
            "L_SPUR_3": [[0.320, 0.095], [0.365, 0.205], [0.415, 0.305]],
            "R_SPUR_1": [[0.960, 0.260], [0.915, 0.415], [0.885, 0.565]],
            "R_SPUR_2": [[0.990, 0.355], [0.945, 0.520], [0.905, 0.680]]
        }
    },
    "shoulders": {
        "color": (0.92, 0.20, 0.82),
        "thickness": 3,
        "label": "SHOULDER / NOTCH",
        "items": {
            "L_SHOULDER_TOP": [[0.095, 0.035], [0.175, 0.045], [0.215, 0.090]],
            "L_SHOULDER_NOTCH": [[0.382, 0.165], [0.402, 0.195], [0.432, 0.155]],
            "R_SHOULDER_UPPER": [[0.892, 0.220], [0.872, 0.245], [0.858, 0.315]]
        }
    },
    "cliffs_scarps": {
        "color": (0.08, 0.82, 0.96),
        "thickness": 3,
        "label": "CLIFF / SCARP",
        "items": {
            "L_CLIFF_BASE": [[0.150, 0.275], [0.245, 0.310], [0.345, 0.345], [0.460, 0.405]],
            "R_CLIFF_SCARP": [[0.842, 0.425], [0.885, 0.460], [0.935, 0.475], [0.995, 0.440]],
            "R_CLIFF_BASE": [[0.758, 0.595], [0.825, 0.665], [0.915, 0.725], [0.995, 0.745]]
        }
    },
    "rock_ledges_terraces": {
        "color": (0.20, 0.92, 0.34),
        "thickness": 3,
        "label": "ROCK LEDGE / TERRACE",
        "items": {
            "FG_LEDGE_EDGE": [[0.000, 0.560], [0.150, 0.775], [0.170, 0.818], [0.345, 0.865], [0.515, 1.000]],
            "LEFT_TRAIL_BENCH": [[0.000, 0.435], [0.135, 0.438], [0.230, 0.475], [0.265, 0.620]],
            "MID_OUTCROP_DOME": [
                [0.515, 0.485], [0.525, 0.415], [0.585, 0.382], [0.612, 0.335],
                [0.648, 0.352], [0.672, 0.415], [0.748, 0.445], [0.758, 0.510]
            ],
            "LOWER_RIGHT_TERRACE": [[0.585, 0.645], [0.675, 0.635], [0.755, 0.665], [0.785, 0.725]]
        }
    },
    "landmarks_trail": {
        "color": (0.30, 0.56, 1.00),
        "thickness": 3,
        "label": "ARCHWAY & TRAIL",
        "items": {
            "RUIN_ARCH_FRAME": [[0.242, 0.345], [0.375, 0.325], [0.382, 0.795], [0.292, 0.835], [0.242, 0.345]],
            "VALLEY_TRAIL_FLOW": [[0.125, 0.545], [0.215, 0.685], [0.455, 0.755], [0.585, 0.745], [0.505, 0.595], [0.475, 0.485]]
        }
    }
}

# Minimal 5x7 uppercase bitmap font for clean crisp labels
FONT_5X7 = {
    'A': ["01110","10001","10001","11111","10001","10001","10001"],
    'B': ["11110","10001","10001","11110","10001","10001","11110"],
    'C': ["01110","10001","10000","10000","10000","10001","01110"],
    'D': ["11100","10010","10001","10001","10001","10010","11100"],
    'E': ["11111","10000","10000","11110","10000","10000","11111"],
    'F': ["11111","10000","10000","11110","10000","10000","10000"],
    'G': ["01110","10001","10000","10111","10001","10001","01110"],
    'H': ["10001","10001","10001","11111","10001","10001","10001"],
    'I': ["01110","00100","00100","00100","00100","00100","01110"],
    'J': ["00111","00010","00010","00010","10010","10010","01100"],
    'K': ["10001","10010","10100","11000","10100","10010","10001"],
    'L': ["10000","10000","10000","10000","10000","10000","11111"],
    'M': ["10001","11011","10101","10101","10001","10001","10001"],
    'N': ["10001","11001","10101","10011","10001","10001","10001"],
    'O': ["01110","10001","10001","10001","10001","10001","01110"],
    'P': ["11110","10001","10001","11110","10000","10000","10000"],
    'Q': ["01110","10001","10001","10001","10101","10010","01101"],
    'R': ["11110","10001","10001","11110","10100","10010","10001"],
    'S': ["01111","10000","10000","01110","00001","00001","11110"],
    'T': ["11111","00100","00100","00100","00100","00100","00100"],
    'U': ["10001","10001","10001","10001","10001","10001","01110"],
    'V': ["10001","10001","10001","10001","10001","01010","00100"],
    'W': ["10001","10001","10001","10101","10101","11011","10001"],
    'X': ["10001","10001","01010","00100","01010","10001","10001"],
    'Y': ["10001","10001","01010","00100","00100","00100","00100"],
    'Z': ["11111","00001","00010","00100","01000","10000","11111"],
    '0': ["01110","10011","10101","10101","11001","10001","01110"],
    '1': ["00100","01100","00100","00100","00100","00100","01110"],
    '2': ["01110","10001","00001","00110","01000","10000","11111"],
    '3': ["11110","00001","00001","01110","00001","00001","11110"],
    '4': ["00010","00110","01010","10010","11111","00010","00010"],
    '5': ["11111","10000","11110","00001","00001","10001","01110"],
    '6': ["01110","10000","11110","10001","10001","10001","01110"],
    '7': ["11111","00001","00010","00100","01000","01000","01000"],
    '8': ["01110","10001","10001","01110","10001","10001","01110"],
    '9': ["01110","10001","10001","01111","00001","00001","01110"],
    ' ': ["00000","00000","00000","00000","00000","00000","00000"],
    '-': ["00000","00000","00000","11111","00000","00000","00000"],
    '/': ["00001","00010","00010","00100","01000","01000","10000"],
    '.': ["00000","00000","00000","00000","00000","01100","01100"],
    '_': ["00000","00000","00000","00000","00000","00000","11111"],
    ':': ["00000","00100","00100","00000","00100","00100","00000"],
    '&': ["01100","10010","10100","01000","10101","10010","01101"],
    '(': ["00010","00100","01000","01000","01000","00100","00010"],
    ')': ["01000","00100","00010","00010","00010","00100","01000"],
}


def draw_line(buf, x0, y0, x1, y1, color, thickness=2, dashed=False):
    h, w, _ = buf.shape
    dist = max(1, int(math.hypot(x1 - x0, y1 - y0)))
    xs = np.linspace(x0, x1, dist + 1)
    ys = np.linspace(y0, y1, dist + 1)
    r = max(1, thickness // 2)
    for i, (fx, fy) in enumerate(zip(xs, ys)):
        if dashed and ((i // 10) % 2 == 1):
            continue
        ix, iy = int(round(fx)), int(round(fy))
        y_min = max(0, iy - r)
        y_max = min(h, iy + r + 1)
        x_min = max(0, ix - r)
        x_max = min(w, ix + r + 1)
        if y_min < y_max and x_min < x_max:
            buf[y_min:y_max, x_min:x_max, 0] = color[0]
            buf[y_min:y_max, x_min:x_max, 1] = color[1]
            buf[y_min:y_max, x_min:x_max, 2] = color[2]


def draw_circle(buf, cx, cy, radius, color):
    h, w, _ = buf.shape
    y0, y1 = max(0, cy - radius), min(h, cy + radius + 1)
    x0, x1 = max(0, cx - radius), min(w, cx + radius + 1)
    for y in range(y0, y1):
        for x in range(x0, x1):
            if (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2:
                buf[y, x, :3] = color


def draw_text(buf, x, y, text, color, scale=2, bg=(0.06, 0.08, 0.12)):
    h, w, _ = buf.shape
    text = text.upper()
    tw = len(text) * 6 * scale + 8
    th = 7 * scale + 8
    if bg is not None:
        y0, y1 = max(0, y - 4), min(h, y - 4 + th)
        x0, x1 = max(0, x - 4), min(w, x - 4 + tw)
        if y0 < y1 and x0 < x1:
            buf[y0:y1, x0:x1, :3] = buf[y0:y1, x0:x1, :3] * 0.25 + np.array(bg) * 0.75
    cx = x
    for ch in text:
        glyph = FONT_5X7.get(ch, FONT_5X7[' '])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    py0 = max(0, y + gy * scale)
                    py1 = min(h, y + (gy + 1) * scale)
                    px0 = max(0, cx + gx * scale)
                    px1 = min(w, cx + (gx + 1) * scale)
                    if py0 < py1 and px0 < px1:
                        buf[py0:py1, px0:px1, :3] = color
        cx += 6 * scale


def render_contours(buf, is_clean_bg=False):
    h, w, _ = buf.shape
    # Subtle coordinate grid on clean schematic
    if is_clean_bg:
        for i in range(1, 10):
            gx = int(w * i / 10.0)
            gy = int(h * i / 10.0)
            buf[:, max(0, gx - 1):min(w, gx + 1), :3] = (0.14, 0.17, 0.22)
            buf[max(0, gy - 1):min(h, gy + 1), :, :3] = (0.14, 0.17, 0.22)

    for cat_key, cat in CONTOURS.items():
        color = cat["color"]
        thick = cat["thickness"]
        dashed = (cat_key in ("secondary_spurs", "landmarks_trail"))
        for name, pts in cat["items"].items():
            for i in range(len(pts) - 1):
                x0, y0 = pts[i][0] * (w - 1), pts[i][1] * (h - 1)
                x1, y1 = pts[i + 1][0] * (w - 1), pts[i + 1][1] * (h - 1)
                draw_line(buf, x0, y0, x1, y1, color, thickness=thick, dashed=dashed)
            for p in pts:
                draw_circle(buf, int(p[0] * (w - 1)), int(p[1] * (h - 1)), thick + 1, color)

    # Key feature annotations
    labels = [
        (0.05, 0.06, "L1: LEFT MAIN RIDGE & DIAGONAL SPURS", (1.00, 0.55, 0.15)),
        (0.36, 0.11, "L2: NOTCHED SHOULDER PEAK", (0.95, 0.25, 0.85)),
        (0.56, 0.10, "BG2/BG3: 3D TILTED FAR MASSIFS", (0.95, 0.25, 0.25)),
        (0.50, 0.29, "BG1: MID-FAR ESCARPMENT", (0.95, 0.35, 0.35)),
        (0.54, 0.36, "MID: STEPPED ROCK OUTCROP", (0.25, 0.95, 0.40)),
        (0.75, 0.15, "R1: STEPPED RIGHT CLIFF", (0.95, 0.20, 0.20)),
        (0.77, 0.49, "R2: CONCAVE SCARP & BENCH", (0.15, 0.85, 0.98)),
        (0.03, 0.40, "UPPER LEFT TRAIL BENCH", (0.25, 0.95, 0.40)),
        (0.22, 0.86, "FG LEDGE + ARCHWAY", (0.35, 0.62, 1.00)),
    ]
    for u, v, txt, col in labels:
        draw_text(buf, int(u * w), int(v * h), txt, col, scale=2)

    # Legend bar at top-left / bottom-left
    lx, ly = 24, h - 190
    draw_text(buf, lx, ly - 24, "STAGE 1.6B.1 CONTOUR TRACING LEGEND", (1.0, 1.0, 1.0), scale=2)
    for idx, (cat_key, cat) in enumerate(CONTOURS.items()):
        cy = ly + idx * 24
        draw_line(buf, lx, cy + 7, lx + 34, cy + 7, cat["color"], thickness=4, dashed=(cat_key in ("secondary_spurs", "landmarks_trail")))
        draw_text(buf, lx + 44, cy, cat["label"], cat["color"], scale=2)


def save_np_image(arr_top_down, filepath):
    h, w, _ = arr_top_down.shape
    img = bpy.data.images.new("TempOut", width=w, height=h, alpha=False)
    # Blender stores pixels bottom-up RGBA
    flipped = np.flipud(arr_top_down)
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(flipped[:, :, :3], 0.0, 1.0)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = filepath
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)


def main():
    # 1. Load reference image for local-only overlay
    ref_img = bpy.data.images.load(REF_IMG_PATH)
    _ = ref_img.pixels[0]
    w, h = ref_img.size[0], ref_img.size[1]
    pix = np.empty(w * h * 4, dtype=np.float32)
    ref_img.pixels.foreach_get(pix)
    arr = pix.reshape((h, w, 4))[:, :, :3]
    arr_top = np.flipud(arr).copy()
    bpy.data.images.remove(ref_img)

    # Slightly dim background so traced contours pop clearly
    overlay = arr_top * 0.72
    render_contours(overlay, is_clean_bg=False)
    overlay_path = os.path.join(OUT_DIR, "LocalOnly_Ref_ContourTracing_Overlay.png")
    save_np_image(overlay, overlay_path)

    # 2. Clean public schematic (1920x1080, dark blueprint background, zero copyrighted pixels)
    cw, ch = 1920, 1080
    clean = np.zeros((ch, cw, 3), dtype=np.float32)
    clean[:, :, 0] = 0.07
    clean[:, :, 1] = 0.09
    clean[:, :, 2] = 0.13
    render_contours(clean, is_clean_bg=True)
    draw_text(clean, 24, 18, "SNOW-COVERED PATH - TRACED GEOLOGICAL CONTOURS (PUBLIC SCHEMATIC)", (0.95, 0.97, 1.0), scale=2)
    clean_path = os.path.join(OUT_DIR, "Stage16B1_Ref_Contour_Tracing.png")
    save_np_image(clean, clean_path)

    # 3. Export structured JSON
    data = {
        "stage": "1.6B.1",
        "source_reference_local_only": "references/v6/landmarks/Snow-Covered_Path.png",
        "source_resolution": [w, h],
        "coordinate_system": "Normalized (u: 0=left..1=right, v: 0=top..1=bottom)",
        "observation_vs_inference_policy": (
            "All 2D contour coordinates below are DIRECTLY OBSERVED from Snow-Covered_Path.png. "
            "All 3D metric coordinates (meters), depths, and elevations used in build_terrain_blockout_v16_b1.py "
            "are INFERRED/MODEL_DESIGN_PARAMETERS based on the 1.75m human scale anchor, NOT official measured game values."
        ),
        "traced_contours_observed": {
            k: {
                "label": v["label"],
                "polylines": v["items"]
            } for k, v in CONTOURS.items()
        }
    }
    json_path = os.path.join(OUT_DIR, "stage_1_6b1_contour_data.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print("GENERATED:", overlay_path)
    print("GENERATED:", clean_path)
    print("GENERATED:", json_path)


if __name__ == "__main__":
    main()
