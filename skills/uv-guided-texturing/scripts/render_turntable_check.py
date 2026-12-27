"""
Blender 4.x / 5.x script: Render a 6-angle studio verification contact sheet
(front, back, left, right, top, 3/4 hero) around a textured 3D asset so an AI
agent can visually catch missed UV spots, seams, or lighting issues in Step 8.

Usage:
    blender --background model.blend --python render_turntable_check.py -- \
        --object "MyAsset" --out "./tex_work/check_sheet.png" --tile-size 512
"""

from __future__ import annotations

import argparse
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector


def _parse_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser(description="Render 6-angle verification contact sheet.")
    parser.add_argument("--object", default="", help="Target mesh name (defaults to active/only mesh).")
    parser.add_argument("--out", default="./tex_work/check_sheet.png", help="Output 3x2 contact sheet PNG.")
    parser.add_argument("--tile-size", type=int, default=512, help="Per-view square render size.")
    return parser.parse_args(argv)


def _find_target(name: str) -> bpy.types.Object:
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
    raise ValueError(f"Specify --object <name>. Found meshes: {[m.name for m in meshes[:10]]}")


def _world_bounds(obj: bpy.types.Object) -> tuple[Vector, float]:
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    min_v = Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
    max_v = Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
    center = (min_v + max_v) * 0.5
    radius = max(0.05, (max_v - min_v).length * 0.5)
    return center, radius


def _look_at(cam_obj: bpy.types.Object, location: Vector, target: Vector) -> None:
    cam_obj.location = location
    direction = target - location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _ensure_studio_lights(center: Vector, radius: float) -> list[bpy.types.Object]:
    created = []
    specs = [
        ("UVCheck_Key", "AREA", center + Vector((radius * 2.4, -radius * 2.2, radius * 2.4)), 240.0 * radius * radius, (1.0, 0.98, 0.94)),
        ("UVCheck_Fill", "AREA", center + Vector((-radius * 2.5, -radius * 1.5, radius * 1.2)), 90.0 * radius * radius, (0.86, 0.92, 1.0)),
        ("UVCheck_Rim", "AREA", center + Vector((0.0, radius * 2.8, radius * 2.0)), 140.0 * radius * radius, (1.0, 0.96, 0.90)),
    ]
    for name, ltype, loc, energy, color in specs:
        ldata = bpy.data.lights.new(name=name, type=ltype)
        ldata.energy = energy
        ldata.color = color
        if hasattr(ldata, "size"):
            ldata.size = radius * 1.6
        lobj = bpy.data.objects.new(name=name, object_data=ldata)
        bpy.context.scene.collection.objects.link(lobj)
        _look_at(lobj, loc, center)
        created.append(lobj)
    return created


def render_contact_sheet(obj: bpy.types.Object, out_path: str, tile_size: int = 512) -> str:
    scene = bpy.context.scene
    center, radius = _world_bounds(obj)
    dist = radius * 2.85

    # Prefer EEVEE Next / EEVEE for fast clean viewport check
    for engine in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        try:
            scene.render.engine = engine
            break
        except Exception:
            continue

    scene.render.resolution_x = tile_size
    scene.render.resolution_y = tile_size
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    if scene.world is None:
        scene.world = bpy.data.worlds.new("UVCheckWorld")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.18, 0.19, 0.21, 1.0)
        bg.inputs[1].default_value = 0.8

    cam_data = bpy.data.cameras.new("UVCheck_Camera")
    cam_data.lens = 50.0
    cam_obj = bpy.data.objects.new("UVCheck_Camera", cam_data)
    scene.collection.objects.link(cam_obj)
    prev_cam = scene.camera
    scene.camera = cam_obj

    lights = _ensure_studio_lights(center, radius)

    views = [
        ("hero", Vector((0.72, -0.78, 0.42)).normalized()),
        ("front", Vector((0.0, -1.0, 0.14)).normalized()),
        ("right", Vector((1.0, 0.0, 0.14)).normalized()),
        ("back", Vector((0.0, 1.0, 0.14)).normalized()),
        ("left", Vector((-1.0, 0.0, 0.14)).normalized()),
        ("top", Vector((0.0, -0.25, 0.97)).normalized()),
    ]

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    tmp_dir = os.path.dirname(os.path.abspath(out_path))
    sheet = np.zeros((tile_size * 2, tile_size * 3, 4), dtype=np.float32)

    try:
        for idx, (label, vec) in enumerate(views):
            _look_at(cam_obj, center + vec * dist, center)
            tmp_file = os.path.join(tmp_dir, f"_tmp_check_{label}.png")
            scene.render.filepath = tmp_file
            bpy.ops.render.render(write_still=True)

            bl_img = bpy.data.images.load(tmp_file, check_existing=False)
            arr = np.empty(tile_size * tile_size * 4, dtype=np.float32)
            bl_img.pixels.foreach_get(arr)
            bpy.data.images.remove(bl_img)
            os.remove(tmp_file)

            tile = arr.reshape((tile_size, tile_size, 4))
            # Blender image origin is bottom-left: row 0 -> top row in composite (y = tile_size..2*tile_size)
            row = 1 - (idx // 3)
            col = idx % 3
            sheet[row * tile_size : (row + 1) * tile_size, col * tile_size : (col + 1) * tile_size] = tile

        out_img = bpy.data.images.new("UVCheckSheet", width=tile_size * 3, height=tile_size * 2, alpha=False)
        out_img.colorspace_settings.name = "sRGB"
        out_img.pixels.foreach_set(sheet.ravel())
        out_img.filepath_raw = os.path.abspath(out_path)
        out_img.file_format = "PNG"
        out_img.save()
        bpy.data.images.remove(out_img)
    finally:
        scene.camera = prev_cam
        bpy.data.objects.remove(cam_obj, do_unlink=True)
        bpy.data.cameras.remove(cam_data, do_unlink=True)
        for lobj in lights:
            ldata = lobj.data
            bpy.data.objects.remove(lobj, do_unlink=True)
            bpy.data.lights.remove(ldata, do_unlink=True)

    return out_path


def main() -> None:
    args = _parse_args()
    obj = _find_target(args.object)
    saved = render_contact_sheet(obj, args.out, tile_size=args.tile_size)
    print(f"[render_turntable_check] Saved 6-angle check sheet: {saved}")


if __name__ == "__main__":
    main()
