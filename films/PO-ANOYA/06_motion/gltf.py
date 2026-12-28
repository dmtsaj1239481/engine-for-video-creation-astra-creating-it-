"""Portable GLB 2.0 snapshots, with shared geometry and editable PBR materials."""

from pathlib import Path
import json
import struct

import numpy as np


def _geometry(vertices, bake):
    triangles = np.asarray(vertices, dtype=np.float64).reshape(-1, 3, 6).copy()
    if bake is not None:
        triangles[:, :, :3] = triangles[:, :, :3] @ bake.T
        triangles[:, :, 3:] = triangles[:, :, 3:] @ np.linalg.inv(bake)
    a, b, c = (triangles[:, j, :3] for j in range(3))
    cross = np.cross(b - a, c - a)
    wrong = (cross * triangles[:, :, 3:].mean(axis=1)).sum(axis=1) < 0
    triangles[wrong] = triangles[wrong, ::-1]
    array = triangles[np.linalg.norm(cross, axis=1) > 1e-14].reshape(-1, 6)
    if not array.size or not np.isfinite(array).all():
        raise ValueError("GLB needs finite, non-degenerate geometry")
    array[:, 3:] /= np.linalg.norm(array[:, 3:], axis=1, keepdims=True).clip(min=1e-15)
    return array.astype("<f4")


def export_glb(mesh, path: Path) -> Path:
    """Write one asset or a world, keeping +Y up, +Z forward and scene units."""
    doc = {
        "asset": {"generator": "Astra Studio", "version": "2.0"},
        "scene": 0,
        "scenes": [{"name": "Astra", "nodes": []}],
        "nodes": [],
        "meshes": [],
        "accessors": [],
        "bufferViews": [],
        "materials": [],
    }
    blob = bytearray()
    meshes, data, materials = {}, {}, {}
    for key, vertices, transform, rgb in mesh.batches:
        matrix = np.array(transform, dtype=np.float64)
        linear = matrix[:3, :3]
        scale = np.linalg.norm(linear, axis=0)
        if np.min(scale) < 1e-10:
            continue  # Collapsed instances from a growth animation are invisible.
        # glTF decomposes node matrices as translation, rotation and scale.
        # Bake only transforms with shear, e.g. a primitive triangle basis.
        axes = linear / scale
        bake = None
        shape = key
        if not np.allclose(axes.T @ axes, np.eye(3), atol=1e-6):
            bake = linear.copy()
            shape = (key, bake.tobytes())
            matrix[:3, :3] = np.eye(3)
        if shape not in data:
            packed = _geometry(vertices, bake)
            view_id = len(doc["bufferViews"])
            doc["bufferViews"].append(
                {
                    "buffer": 0,
                    "byteOffset": len(blob),
                    "byteLength": packed.nbytes,
                    "byteStride": 24,
                    "target": 34962,
                }
            )
            blob.extend(packed.tobytes())
            attrs = {}
            for attribute, offset in (("POSITION", 0), ("NORMAL", 12)):
                accessor = {
                    "bufferView": view_id,
                    "byteOffset": offset,
                    "componentType": 5126,
                    "count": len(packed),
                    "type": "VEC3",
                }
                if attribute == "POSITION":
                    accessor["min"] = packed[:, :3].min(axis=0).tolist()
                    accessor["max"] = packed[:, :3].max(axis=0).tolist()
                attrs[attribute] = len(doc["accessors"])
                doc["accessors"].append(accessor)
            data[shape] = attrs
        color = tuple(np.rint(np.clip(rgb, 0, 1) * 255).astype(int).tolist())
        if color not in materials:
            srgb = np.array(color) / 255.0
            albedo = np.where(
                srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4
            )
            materials[color] = len(doc["materials"])
            doc["materials"].append(
                {
                    "name": "#%02X%02X%02X" % color,
                    "doubleSided": True,
                    "pbrMetallicRoughness": {
                        "baseColorFactor": [*albedo.tolist(), 1.0],
                        "metallicFactor": 0,
                        "roughnessFactor": 0.56,
                    },
                }
            )
        if (shape, color) not in meshes:
            meshes[shape, color] = len(doc["meshes"])
            doc["meshes"].append(
                {
                    "name": str(key),
                    "primitives": [
                        {"attributes": data[shape], "material": materials[color]}
                    ],
                }
            )
        index = len(doc["nodes"])
        doc["nodes"].append(
            {
                "name": f"{key}.{index:03}",
                "mesh": meshes[shape, color],
                "matrix": matrix.T.ravel().tolist(),
            }
        )
        doc["scenes"][0]["nodes"].append(index)
    if not doc["nodes"]:
        raise ValueError("No visible objects to export")
    doc["buffers"] = [{"byteLength": len(blob)}]
    metadata = json.dumps(doc, separators=(",", ":"), allow_nan=False).encode()
    metadata += b" " * (-len(metadata) % 4)
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(metadata) + len(blob)))
        f.write(struct.pack("<I4s", len(metadata), b"JSON"))
        f.write(metadata)
        f.write(struct.pack("<I4s", len(blob), b"BIN\x00"))
        f.write(blob)
    return output
