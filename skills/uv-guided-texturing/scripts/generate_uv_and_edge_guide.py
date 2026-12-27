"""
Blender 4.x / 5.x script: Generate clean non-overlapping UV layout and
Convex/Concave Edge Guide PNGs for UV-Guided AI Texturing.

Zero external pip dependencies (uses Blender's built-in bpy, bmesh, mathutils, numpy).

Usage (headless CLI):
    blender --background model.blend --python generate_uv_and_edge_guide.py -- \
        --object "MyAsset" --out-dir "./tex_work" --size 2048 --edge-style match

Or import and call `generate_guides(obj, out_dir, ...)` from Blender MCP.
"""

from __future__ import annotations

import argparse
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector


def _parse_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser(
        description="Export UV layout and Convex/Concave Edge Guide PNGs from Blender."
    )
    parser.add_argument("--object", default="", help="Target mesh object name (defaults to active mesh).")
    parser.add_argument("--out-dir", default="./tex_work", help="Output directory for uv_layout.png and edge_guide.png.")
    parser.add_argument("--size", type=int, default=2048, help="Square texture resolution (1024, 2048, 4096).")
    parser.add_argument(
        "--unwrap",
        action="store_true",
        help="Force fresh seam-aware non-overlapping UV unwrap (keeps shallow bevels connected).",
    )
    parser.add_argument(
        "--seam-angle",
        type=float,
        default=58.0,
        help="Hard dihedral angle (degrees) for auto-seams when unwrapping (keeps bevels connected).",
    )
    parser.add_argument(
        "--min-edge-angle",
        type=float,
        default=14.0,
        help="Minimum dihedral angle (degrees) to mark on the Edge Guide.",
    )
    parser.add_argument(
        "--edge-style",
        choices=("match", "thick-worn", "none"),
        default="match",
        help="Edge guide stroke weight preset.",
    )
    parser.add_argument("--margin", type=float, default=0.014, help="UV island packing margin.")
    return parser.parse_args(argv)


def _get_target_mesh(name: str) -> bpy.types.Object:
    if name:
        obj = bpy.data.objects.get(name)
        if obj is None or obj.type != "MESH":
            raise ValueError(f"Mesh object not found: {name!r}")
        return obj
    if bpy.context.active_object and bpy.context.active_object.type == "MESH":
        return bpy.context.active_object
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if len(meshes) == 1:
        return meshes[0]
    raise ValueError(
        f"Specify --object <name>. Found {len(meshes)} meshes: {[m.name for m in meshes[:10]]}"
    )


def _ensure_connected_uv_unwrap(
    obj: bpy.types.Object, force_unwrap: bool, seam_angle_deg: float, margin: float
) -> None:
    """Create a clean non-overlapping UV map while keeping shallow bevels connected to planes."""
    mesh = obj.data
    has_uv = bool(mesh.uv_layers) and len(mesh.uv_layers.active.data) > 0
    if has_uv and not force_unwrap:
        return

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")

    bpy.ops.object.mode_set(mode="EDIT")
    bm = bmesh.from_edit_mesh(mesh)
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    seam_rad = math.radians(seam_angle_deg)
    seam_count = 0
    for edge in bm.edges:
        edge.seam = False
        if len(edge.link_faces) == 2:
            n1 = edge.link_faces[0].normal
            n2 = edge.link_faces[1].normal
            if n1.length > 1e-6 and n2.length > 1e-6:
                if n1.angle(n2) >= seam_rad:
                    edge.seam = True
                    seam_count += 1
        elif edge.is_boundary:
            edge.seam = True
            seam_count += 1

    bmesh.update_edit_mesh(mesh)
    bpy.ops.mesh.select_all(action="SELECT")

    if seam_count > 0:
        bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=margin)
    else:
        bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=margin)

    bpy.ops.uv.pack_islands(margin=margin)
    bpy.ops.object.mode_set(mode="OBJECT")


def _rasterize_triangle(
    img: np.ndarray,
    mask: np.ndarray,
    p0: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    color: tuple[float, float, float],
) -> None:
    h, w, _ = img.shape
    x0, y0 = p0[0] * (w - 1), p0[1] * (h - 1)
    x1, y1 = p1[0] * (w - 1), p1[1] * (h - 1)
    x2, y2 = p2[0] * (w - 1), p2[1] * (h - 1)

    min_x = max(0, int(math.floor(min(x0, x1, x2))))
    max_x = min(w - 1, int(math.ceil(max(x0, x1, x2))))
    min_y = max(0, int(math.floor(min(y0, y1, y2))))
    max_y = min(h - 1, int(math.ceil(max(y0, y1, y2))))
    if max_x < min_x or max_y < min_y:
        return

    denom = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    if abs(denom) < 1e-8:
        return

    xs = np.arange(min_x, max_x + 1, dtype=np.float32) + 0.5
    ys = np.arange(min_y, max_y + 1, dtype=np.float32) + 0.5
    gx, gy = np.meshgrid(xs, ys)

    w0 = ((y1 - y2) * (gx - x2) + (x2 - x1) * (gy - y2)) / denom
    w1 = ((y2 - y0) * (gx - x2) + (x0 - x2) * (gy - y2)) / denom
    w2 = 1.0 - w0 - w1

    inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
    sub_img = img[min_y : max_y + 1, min_x : max_x + 1]
    sub_mask = mask[min_y : max_y + 1, min_x : max_x + 1]
    sub_img[inside] = color
    sub_mask[inside] = True


def _draw_organic_uv_edge(
    img: np.ndarray,
    uv0: tuple[float, float],
    uv1: tuple[float, float],
    base_radius_px: float,
    core_color: tuple[float, float, float],
    halo_color: tuple[float, float, float] | None,
    seed: int,
    organic_jitter: float = 0.35,
) -> None:
    """Draw a painterly, non-ruler edge stroke in UV space with organic width jitter."""
    h, w, _ = img.shape
    x0, y0 = uv0[0] * (w - 1), uv0[1] * (h - 1)
    x1, y1 = uv1[0] * (w - 1), uv1[1] * (h - 1)
    dist = math.hypot(x1 - x0, y1 - y0)
    if dist < 0.5:
        return

    steps = max(2, int(math.ceil(dist * 1.25)))
    ts = np.linspace(0.0, 1.0, steps, dtype=np.float32)

    for i, t in enumerate(ts):
        # Smooth multi-frequency organic brush pressure variation (avoids ruler-straight lines)
        wave = (
            0.55 * math.sin(t * math.pi * 3.0 + (seed % 17) * 0.7)
            + 0.30 * math.sin(t * math.pi * 9.0 + (seed % 31) * 1.3)
            + 0.15 * math.cos(t * math.pi * 17.0 + (seed % 13))
        )
        r = max(1.0, base_radius_px * (1.0 + organic_jitter * wave))
        cx = x0 + (x1 - x0) * float(t)
        cy = y0 + (y1 - y0) * float(t)

        outer_r = r * 1.45 if halo_color is not None else r
        ri = int(math.ceil(outer_r))
        min_x = max(0, int(cx) - ri)
        max_x = min(w - 1, int(cx) + ri)
        min_y = max(0, int(cy) - ri)
        max_y = min(h - 1, int(cy) + ri)
        if max_x < min_x or max_y < min_y:
            continue

        xs = np.arange(min_x, max_x + 1, dtype=np.float32) - cx
        ys = np.arange(min_y, max_y + 1, dtype=np.float32) - cy
        d2 = xs[None, :] ** 2 + ys[:, None] ** 2

        sub = img[min_y : max_y + 1, min_x : max_x + 1]
        if halo_color is not None:
            halo_mask = (d2 <= outer_r * outer_r) & (d2 > r * r)
            if np.any(halo_mask):
                sub[halo_mask] = 0.45 * sub[halo_mask] + 0.55 * np.array(halo_color, dtype=np.float32)
        core_mask = d2 <= r * r
        if np.any(core_mask):
            sub[core_mask] = core_color


def _dilate_islands(img: np.ndarray, mask: np.ndarray, iterations: int = 4) -> np.ndarray:
    """Pad island colors outward by a few pixels to eliminate UV border seams."""
    out = img.copy()
    cur_mask = mask.copy()
    for _ in range(iterations):
        padded_img = np.pad(out, ((1, 1), (1, 1), (0, 0)), mode="edge")
        padded_mask = np.pad(cur_mask, ((1, 1), (1, 1)), mode="constant", constant_values=False)

        accum = np.zeros_like(out)
        count = np.zeros(mask.shape, dtype=np.float32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            sl_y = slice(1 + dy, 1 + dy + img.shape[0])
            sl_x = slice(1 + dx, 1 + dx + img.shape[1])
            m = padded_mask[sl_y, sl_x]
            accum[m] += padded_img[sl_y, sl_x][m]
            count[m] += 1.0

        fill = (~cur_mask) & (count > 0)
        if not np.any(fill):
            break
        out[fill] = accum[fill] / count[fill, None]
        cur_mask[fill] = True
    return out


def _save_png(img_rgb: np.ndarray, filepath: str) -> None:
    h, w, _ = img_rgb.shape
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(img_rgb, 0.0, 1.0)

    bl_img = bpy.data.images.new(name=os.path.basename(filepath), width=w, height=h, alpha=False)
    bl_img.colorspace_settings.name = "sRGB"
    bl_img.pixels.foreach_set(rgba.ravel())
    bl_img.filepath_raw = os.path.abspath(filepath)
    bl_img.file_format = "PNG"
    bl_img.save()
    bpy.data.images.remove(bl_img)


def generate_guides(
    obj: bpy.types.Object,
    out_dir: str,
    size: int = 2048,
    force_unwrap: bool = False,
    seam_angle_deg: float = 58.0,
    min_edge_angle_deg: float = 14.0,
    edge_style: str = "match",
    margin: float = 0.014,
) -> tuple[str, str]:
    os.makedirs(out_dir, exist_ok=True)
    _ensure_connected_uv_unwrap(obj, force_unwrap, seam_angle_deg, margin)

    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(depsgraph)
    mesh = eval_obj.to_mesh()
    try:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        uv_layer = bm.loops.layers.uv.active
        if uv_layer is None:
            raise RuntimeError(f"Object {obj.name!r} has no active UV map.")

        normal_mat = obj.matrix_world.to_3x3().inverted_safe().transposed()
        bm.faces.ensure_lookup_table()
        bm.edges.ensure_lookup_table()

        bg_color = np.array([0.48, 0.45, 0.47], dtype=np.float32)  # neutral mid-gray #7A7278
        uv_img = np.broadcast_to(bg_color, (size, size, 3)).copy()
        edge_img = np.broadcast_to(bg_color, (size, size, 3)).copy()
        island_mask = np.zeros((size, size), dtype=bool)

        # 1. Rasterize face interiors onto uv_layout and edge_guide
        face_centers: dict[int, Vector] = {}
        face_normals: dict[int, Vector] = {}
        for f in bm.faces:
            n_w = (normal_mat @ f.normal).normalized()
            face_normals[f.index] = n_w
            face_centers[f.index] = obj.matrix_world @ f.calc_center_median()

            # Flat directional shading so adjacent planes are visually legible
            shade = 0.44 + 0.22 * max(-1.0, min(1.0, 0.55 * n_w.z + 0.30 * n_w.x + 0.15 * n_w.y))
            uv_col = (shade, shade, shade)
            # Cool blue-slate face tones for Edge Guide (high contrast against ivory & red)
            eg_col = (shade * 0.55, shade * 0.78, shade * 0.86)

            loops = list(f.loops)
            if len(loops) < 3:
                continue
            uv0 = (loops[0][uv_layer].uv.x, loops[0][uv_layer].uv.y)
            for k in range(1, len(loops) - 1):
                uv1 = (loops[k][uv_layer].uv.x, loops[k][uv_layer].uv.y)
                uv2 = (loops[k + 1][uv_layer].uv.x, loops[k + 1][uv_layer].uv.y)
                _rasterize_triangle(uv_img, island_mask, uv0, uv1, uv2, uv_col)
                _rasterize_triangle(edge_img, island_mask, uv0, uv1, uv2, eg_col)

        # 2. Mark convex (ivory + ochre halo) and concave (red) edges onto edge_guide
        if edge_style != "none":
            min_rad = math.radians(min_edge_angle_deg)
            base_px = (size / 170.0) if edge_style == "match" else (size / 100.0)
            ivory = (1.00, 0.97, 0.84)      # Outward convex edges (catches light)
            ochre_halo = (0.85, 0.63, 0.25) # Warm transition fringe
            crimson = (0.85, 0.24, 0.30)    # Inward concave folds (shadow)

            # Collect edge curvature including subtle bevel wraps around corners
            for edge in bm.edges:
                if len(edge.link_faces) != 2:
                    continue
                f1, f2 = edge.link_faces[0], edge.link_faces[1]
                n1, n2 = face_normals[f1.index], face_normals[f2.index]
                angle = n1.angle(n2)
                if angle < min_rad:
                    continue

                # Signed convexity test: vector from f1 center to f2 center vs n1
                delta = face_centers[f2.index] - face_centers[f1.index]
                if delta.length < 1e-7:
                    continue
                is_convex = n1.dot(delta.normalized()) < 0.0

                # Scale stroke slightly by turn sharpness so primary corners wrap stronger
                strength = min(1.35, max(0.65, angle / math.radians(65.0)))
                radius_px = base_px * strength

                # Draw edge on BOTH adjacent UV faces (handles UV seams cleanly so wear wraps corners!)
                for face in (f1, f2):
                    uv_pair = []
                    for lp in face.loops:
                        if lp.vert in edge.verts:
                            uv_pair.append((lp[uv_layer].uv.x, lp[uv_layer].uv.y))
                    if len(uv_pair) >= 2:
                        if is_convex:
                            _draw_organic_uv_edge(
                                edge_img,
                                uv_pair[0],
                                uv_pair[1],
                                radius_px,
                                ivory,
                                ochre_halo,
                                seed=edge.index * 7 + face.index,
                            )
                        else:
                            _draw_organic_uv_edge(
                                edge_img,
                                uv_pair[0],
                                uv_pair[1],
                                radius_px * 0.85,
                                crimson,
                                None,
                                seed=edge.index * 11 + face.index,
                                organic_jitter=0.20,
                            )

        # Keep strokes clipped cleanly to UV islands + 3 px bleed padding
        uv_img = _dilate_islands(uv_img, island_mask, iterations=4)
        clipped_edge = np.where(island_mask[:, :, None], edge_img, bg_color)
        clipped_edge = _dilate_islands(clipped_edge, island_mask, iterations=3)

        uv_path = os.path.join(out_dir, "uv_layout.png")
        edge_path = os.path.join(out_dir, "edge_guide.png")
        _save_png(uv_img, uv_path)
        _save_png(clipped_edge, edge_path)
        bm.free()
        return uv_path, edge_path
    finally:
        eval_obj.to_mesh_clear()


def main() -> None:
    args = _parse_args()
    obj = _get_target_mesh(args.object)
    uv_path, edge_path = generate_guides(
        obj=obj,
        out_dir=args.out_dir,
        size=args.size,
        force_unwrap=args.unwrap,
        seam_angle_deg=args.seam_angle,
        min_edge_angle_deg=args.min_edge_angle,
        edge_style=args.edge_style,
        margin=args.margin,
    )
    print(f"[uv-guided-texturing] Exported UV layout:  {uv_path}")
    print(f"[uv-guided-texturing] Exported Edge guide: {edge_path}")


if __name__ == "__main__":
    main()
