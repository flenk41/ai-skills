"""
Derive game-ready PBR surface layers (Normal, Roughness, Gloss) from a
pixel-aligned grayscale Height map (and optional Albedo map).

Works in standalone Python (Pillow + NumPy) OR inside Blender Python (bpy + NumPy).
Supports both OpenGL (+Y, Blender/Godot/Unity) and DirectX (-Y, Unreal Engine 5).

Usage:
    python derive_pbr_maps.py \
        --height ./tex_work/height.png \
        --albedo ./tex_work/albedo.png \
        --out-dir ./tex_work \
        --normal-format opengl \
        --strength 2.5 \
        --material stone
"""

from __future__ import annotations

import argparse
import os

import numpy as np

MATERIAL_ROUGHNESS_PRESETS: dict[str, tuple[float, float]] = {
    "stone": (0.48, 0.90),
    "wood": (0.45, 0.85),
    "fabric": (0.68, 0.95),
    "skin": (0.38, 0.72),
    "metal": (0.16, 0.52),
    "armor": (0.20, 0.58),
    "plastic": (0.22, 0.55),
    "rubber": (0.35, 0.68),
    "foliage": (0.42, 0.78),
    "generic": (0.32, 0.85),
}


def _load_image_float(path: str) -> np.ndarray:
    try:
        from PIL import Image

        img = Image.open(path).convert("RGB")
        return np.asarray(img, dtype=np.float32) / 255.0
    except ImportError:
        import bpy

        bl_img = bpy.data.images.load(os.path.abspath(path), check_existing=False)
        w, h = bl_img.size[0], bl_img.size[1]
        arr = np.empty(w * h * 4, dtype=np.float32)
        bl_img.pixels.foreach_get(arr)
        bpy.data.images.remove(bl_img)
        # Flip vertically to standard top-down orientation for processing
        return np.flipud(arr.reshape((h, w, 4))[:, :, :3])


def _save_image_float(arr: np.ndarray, path: str, grayscale: bool = False) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    clipped = np.clip(arr, 0.0, 1.0)
    try:
        from PIL import Image

        if grayscale:
            u8 = (clipped * 255.0 + 0.5).astype(np.uint8)
            Image.fromarray(u8, mode="L").save(path)
        else:
            u8 = (clipped * 255.0 + 0.5).astype(np.uint8)
            Image.fromarray(u8, mode="RGB").save(path)
    except ImportError:
        import bpy

        if grayscale:
            h, w = clipped.shape
            rgb = np.repeat(clipped[:, :, None], 3, axis=2)
        else:
            h, w, _ = clipped.shape
            rgb = clipped
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, :3] = np.flipud(rgb)
        bl_img = bpy.data.images.new(name=os.path.basename(path), width=w, height=h, alpha=False)
        bl_img.colorspace_settings.name = "Non-Color"
        bl_img.pixels.foreach_set(rgba.ravel())
        bl_img.filepath_raw = os.path.abspath(path)
        bl_img.file_format = "PNG"
        bl_img.save()
        bpy.data.images.remove(bl_img)


def height_to_normal(height: np.ndarray, strength: float = 2.5, normal_format: str = "opengl") -> np.ndarray:
    """Compute tangent-space normal map from grayscale [0..1] height using Scharr operator."""
    p = np.pad(height.astype(np.float32), 1, mode="edge")
    # Scharr 3x3 kernels (normalized by 32)
    gx = (
        3.0 * p[:-2, 2:]
        + 10.0 * p[1:-1, 2:]
        + 3.0 * p[2:, 2:]
        - 3.0 * p[:-2, :-2]
        - 10.0 * p[1:-1, :-2]
        - 3.0 * p[2:, :-2]
    ) / 32.0
    gy = (
        3.0 * p[2:, :-2]
        + 10.0 * p[2:, 1:-1]
        + 3.0 * p[2:, 2:]
        - 3.0 * p[:-2, :-2]
        - 10.0 * p[:-2, 1:-1]
        - 3.0 * p[:-2, 2:]
    ) / 32.0

    nx = -gx * strength
    # OpenGL (+Y up): positive gy (downward in image space) points normal +Y; DirectX flips Y
    ny = (gy * strength) if normal_format == "opengl" else (-gy * strength)
    nz = np.ones_like(nx, dtype=np.float32)

    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-12)
    nx *= inv_len
    ny *= inv_len
    nz *= inv_len

    normal_rgb = np.stack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz * 0.5 + 0.5], axis=-1)
    return np.clip(normal_rgb, 0.0, 1.0)


def derive_roughness_and_gloss(
    height: np.ndarray,
    albedo: np.ndarray | None,
    rough_min: float,
    rough_max: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Derive physically plausible Roughness (and inverse Gloss) from height cavities + albedo."""
    # Recessed cracks/crevices collect dust & micro-shadow -> rougher; raised worn ridges -> slightly smoother
    cavity_rough = 1.0 - height

    # Local high-frequency micro-roughness (detail variance increases diffuse scattering)
    p = np.pad(height, 1, mode="edge")
    blur = (
        p[:-2, :-2] + p[:-2, 1:-1] + p[:-2, 2:]
        + p[1:-1, :-2] + p[1:-1, 1:-1] + p[1:-1, 2:]
        + p[2:, :-2] + p[2:, 1:-1] + p[2:, 2:]
    ) / 9.0
    micro_var = np.clip(np.abs(height - blur) * 6.0, 0.0, 1.0)

    if albedo is not None and albedo.shape[:2] == height.shape:
        luma = 0.2126 * albedo[:, :, 0] + 0.7152 * albedo[:, :, 1] + 0.0722 * albedo[:, :, 2]
        # Brighter worn edges / highlights tend to be slightly smoother than dark dirt/crevices
        albedo_rough = 1.0 - luma
        raw = 0.55 * cavity_rough + 0.30 * albedo_rough + 0.15 * micro_var
    else:
        raw = 0.78 * cavity_rough + 0.22 * micro_var

    # Normalize gently to preserve contrast without clipping
    lo, hi = float(np.percentile(raw, 2)), float(np.percentile(raw, 98))
    if hi - lo > 1e-5:
        norm = np.clip((raw - lo) / (hi - lo), 0.0, 1.0)
    else:
        norm = np.full_like(raw, 0.5)

    roughness = rough_min + norm * (rough_max - rough_min)
    gloss = 1.0 - roughness
    return roughness.astype(np.float32), gloss.astype(np.float32)


def main() -> None:
    parser = argparse.ArgumentParser(description="Derive Normal, Roughness, and Gloss maps from Height + Albedo.")
    parser.add_argument("--height", required=True, help="Input grayscale height map PNG.")
    parser.add_argument("--albedo", default="", help="Optional pixel-aligned albedo PNG for better roughness.")
    parser.add_argument("--out-dir", default="", help="Output directory (defaults to height map folder).")
    parser.add_argument("--strength", type=float, default=2.5, help="Normal map strength (default: 2.5).")
    parser.add_argument(
        "--normal-format",
        choices=("opengl", "directx"),
        default="opengl",
        help="opengl (+Y, Blender/Unity/Godot) or directx (-Y, Unreal Engine 5).",
    )
    parser.add_argument(
        "--material",
        choices=tuple(MATERIAL_ROUGHNESS_PRESETS.keys()),
        default="generic",
        help="Material preset for physically plausible roughness bounds.",
    )
    parser.add_argument("--rough-min", type=float, default=-1.0, help="Override minimum roughness [0..1].")
    parser.add_argument("--rough-max", type=float, default=-1.0, help="Override maximum roughness [0..1].")
    args = parser.parse_args()

    out_dir = args.out_dir or os.path.dirname(os.path.abspath(args.height))
    h_rgb = _load_image_float(args.height)
    height = 0.2126 * h_rgb[:, :, 0] + 0.7152 * h_rgb[:, :, 1] + 0.0722 * h_rgb[:, :, 2]

    albedo = _load_image_float(args.albedo) if args.albedo and os.path.exists(args.albedo) else None

    r_min, r_max = MATERIAL_ROUGHNESS_PRESETS[args.material]
    if args.rough_min >= 0.0:
        r_min = args.rough_min
    if args.rough_max >= 0.0:
        r_max = args.rough_max

    normal = height_to_normal(height, strength=args.strength, normal_format=args.normal_format)
    roughness, gloss = derive_roughness_and_gloss(height, albedo, rough_min=r_min, rough_max=r_max)

    normal_path = os.path.join(out_dir, "normal.png")
    rough_path = os.path.join(out_dir, "roughness.png")
    gloss_path = os.path.join(out_dir, "gloss.png")

    _save_image_float(normal, normal_path, grayscale=False)
    _save_image_float(roughness, rough_path, grayscale=True)
    _save_image_float(gloss, gloss_path, grayscale=True)

    print(f"[derive_pbr_maps] Saved Normal ({args.normal_format}): {normal_path}")
    print(f"[derive_pbr_maps] Saved Roughness [{r_min:.2f}..{r_max:.2f}]: {rough_path}")
    print(f"[derive_pbr_maps] Saved Gloss: {gloss_path}")


if __name__ == "__main__":
    main()
