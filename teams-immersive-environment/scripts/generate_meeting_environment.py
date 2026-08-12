#!/usr/bin/env python3
"""
Generate a Teams Immersive Events–ready meeting environment as a .glb file.

Design: Team Harbor Plaza — a walkable amphitheater with a central stage,
tiered seating, perimeter columns, and a clean backdrop wall for runtime
Teams content (screens, images, 3D models).

Constraints (Microsoft Teams Immersive custom environments):
- Binary glTF (.glb)
- No cameras or baked lights
- Low draw-call count (meshes merged by material)
- Recommended under 100 MB / under 500 draw calls

Filename memo: 20260812-generate_meeting_environmentV002r002.py
"""

from __future__ import annotations

import argparse
import json
import math
import struct
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Sequence

import numpy as np
from pygltflib import (
    ARRAY_BUFFER,
    ELEMENT_ARRAY_BUFFER,
    FLOAT,
    GLTF2,
    UNSIGNED_INT,
    Accessor,
    Asset,
    Buffer,
    BufferView,
    Material,
    Mesh,
    Node,
    PbrMetallicRoughness,
    Primitive,
    Scene,
)

# File: 20260812-generate_meeting_environmentV002r002.py


@dataclass
class MeshData:
    name: str
    positions: list[tuple[float, float, float]] = field(default_factory=list)
    normals: list[tuple[float, float, float]] = field(default_factory=list)
    uvs: list[tuple[float, float]] = field(default_factory=list)
    indices: list[int] = field(default_factory=list)

    def add_vertex(
        self,
        position: Sequence[float],
        normal: Sequence[float],
        uv: Sequence[float],
    ) -> int:
        idx = len(self.positions)
        self.positions.append((float(position[0]), float(position[1]), float(position[2])))
        self.normals.append((float(normal[0]), float(normal[1]), float(normal[2])))
        self.uvs.append((float(uv[0]), float(uv[1])))
        return idx

    def add_triangle(self, a: int, b: int, c: int) -> None:
        self.indices.extend([a, b, c])

    def extend(self, other: "MeshData") -> None:
        base = len(self.positions)
        self.positions.extend(other.positions)
        self.normals.extend(other.normals)
        self.uvs.extend(other.uvs)
        self.indices.extend(i + base for i in other.indices)


def normalize(v: Sequence[float]) -> tuple[float, float, float]:
    x, y, z = float(v[0]), float(v[1]), float(v[2])
    length = math.sqrt(x * x + y * y + z * z)
    if length < 1e-8:
        return (0.0, 1.0, 0.0)
    return (x / length, y / length, z / length)


def rotate_y(point: Sequence[float], yaw: float) -> tuple[float, float, float]:
    x, y, z = float(point[0]), float(point[1]), float(point[2])
    c, s = math.cos(yaw), math.sin(yaw)
    return (x * c + z * s, y, -x * s + z * c)


def add_box(
    mesh: MeshData,
    center: Sequence[float],
    size: Sequence[float],
    uv_scale: float = 1.0,
    yaw: float = 0.0,
) -> None:
    """Box centered at `center` with full `size` extents; optional Y rotation in radians."""
    hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    local_faces = [
        # +Z
        ([(-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)], (0.0, 0.0, 1.0), (size[0], size[1])),
        # -Z
        ([(hx, -hy, -hz), (-hx, -hy, -hz), (-hx, hy, -hz), (hx, hy, -hz)], (0.0, 0.0, -1.0), (size[0], size[1])),
        # +X
        ([(hx, -hy, hz), (hx, -hy, -hz), (hx, hy, -hz), (hx, hy, hz)], (1.0, 0.0, 0.0), (size[2], size[1])),
        # -X
        ([(-hx, -hy, -hz), (-hx, -hy, hz), (-hx, hy, hz), (-hx, hy, -hz)], (-1.0, 0.0, 0.0), (size[2], size[1])),
        # +Y
        ([(-hx, hy, hz), (hx, hy, hz), (hx, hy, -hz), (-hx, hy, -hz)], (0.0, 1.0, 0.0), (size[0], size[2])),
        # -Y
        ([(-hx, -hy, -hz), (hx, -hy, -hz), (hx, -hy, hz), (-hx, -hy, hz)], (0.0, -1.0, 0.0), (size[0], size[2])),
    ]

    cx, cy, cz = center
    for corners, normal, dims in local_faces:
        u_span, v_span = dims
        uvs = [
            (0.0, 0.0),
            (u_span * uv_scale, 0.0),
            (u_span * uv_scale, v_span * uv_scale),
            (0.0, v_span * uv_scale),
        ]
        world_normal = rotate_y(normal, yaw)
        ids = []
        for (lx, ly, lz), uv in zip(corners, uvs):
            wx, wy, wz = rotate_y((lx, ly, lz), yaw)
            ids.append(mesh.add_vertex((cx + wx, cy + wy, cz + wz), world_normal, uv))
        mesh.add_triangle(ids[0], ids[1], ids[2])
        mesh.add_triangle(ids[0], ids[2], ids[3])

def add_cylinder(
    mesh: MeshData,
    center: Sequence[float],
    radius: float,
    height: float,
    segments: int = 16,
    cap_top: bool = True,
    cap_bottom: bool = True,
) -> None:
    cx, cy, cz = center
    y0 = cy - height * 0.5
    y1 = cy + height * 0.5
    side_bottom: list[int] = []
    side_top: list[int] = []

    for i in range(segments):
        angle = (2.0 * math.pi * i) / segments
        x = math.cos(angle)
        z = math.sin(angle)
        n = normalize((x, 0.0, z))
        u = i / segments
        side_bottom.append(mesh.add_vertex((cx + x * radius, y0, cz + z * radius), n, (u, 0.0)))
        side_top.append(mesh.add_vertex((cx + x * radius, y1, cz + z * radius), n, (u, 1.0)))

    for i in range(segments):
        j = (i + 1) % segments
        # Wrap U for last segment visually by duplicating would be nicer; keep simple.
        mesh.add_triangle(side_bottom[i], side_bottom[j], side_top[j])
        mesh.add_triangle(side_bottom[i], side_top[j], side_top[i])

    if cap_top:
        center_top = mesh.add_vertex((cx, y1, cz), (0.0, 1.0, 0.0), (0.5, 0.5))
        rim: list[int] = []
        for i in range(segments):
            angle = (2.0 * math.pi * i) / segments
            x = math.cos(angle)
            z = math.sin(angle)
            rim.append(
                mesh.add_vertex(
                    (cx + x * radius, y1, cz + z * radius),
                    (0.0, 1.0, 0.0),
                    (0.5 + 0.5 * x, 0.5 + 0.5 * z),
                )
            )
        for i in range(segments):
            j = (i + 1) % segments
            mesh.add_triangle(center_top, rim[i], rim[j])

    if cap_bottom:
        center_bottom = mesh.add_vertex((cx, y0, cz), (0.0, -1.0, 0.0), (0.5, 0.5))
        rim = []
        for i in range(segments):
            angle = (2.0 * math.pi * i) / segments
            x = math.cos(angle)
            z = math.sin(angle)
            rim.append(
                mesh.add_vertex(
                    (cx + x * radius, y0, cz + z * radius),
                    (0.0, -1.0, 0.0),
                    (0.5 + 0.5 * x, 0.5 + 0.5 * z),
                )
            )
        for i in range(segments):
            j = (i + 1) % segments
            mesh.add_triangle(center_bottom, rim[j], rim[i])


def add_annulus_floor(
    mesh: MeshData,
    y: float,
    inner_radius: float,
    outer_radius: float,
    segments: int,
    uv_scale: float = 0.08,
) -> None:
    """Horizontal ring (or disk when inner_radius == 0) facing up."""
    for i in range(segments):
        a0 = (2.0 * math.pi * i) / segments
        a1 = (2.0 * math.pi * (i + 1)) / segments
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)

        p0 = (c0 * inner_radius, y, s0 * inner_radius)
        p1 = (c1 * inner_radius, y, s1 * inner_radius)
        p2 = (c1 * outer_radius, y, s1 * outer_radius)
        p3 = (c0 * outer_radius, y, s0 * outer_radius)

        n = (0.0, 1.0, 0.0)
        ids = [
            mesh.add_vertex(p0, n, (p0[0] * uv_scale, p0[2] * uv_scale)),
            mesh.add_vertex(p1, n, (p1[0] * uv_scale, p1[2] * uv_scale)),
            mesh.add_vertex(p2, n, (p2[0] * uv_scale, p2[2] * uv_scale)),
            mesh.add_vertex(p3, n, (p3[0] * uv_scale, p3[2] * uv_scale)),
        ]
        mesh.add_triangle(ids[0], ids[1], ids[2])
        mesh.add_triangle(ids[0], ids[2], ids[3])


def add_arc_bench(
    mesh: MeshData,
    radius: float,
    y: float,
    height: float,
    depth: float,
    start_deg: float,
    end_deg: float,
    segments: int,
) -> None:
    """Curved seating block along an arc (seat + backrest oriented along the arc)."""
    start = math.radians(start_deg)
    end = math.radians(end_deg)
    for i in range(segments):
        t0 = start + (end - start) * (i / segments)
        t1 = start + (end - start) * ((i + 1) / segments)
        mid = 0.5 * (t0 + t1)
        span = abs(t1 - t0) * radius
        # Face inward toward stage; yaw aligns local +X with arc tangent.
        yaw = mid + math.pi * 0.5
        cx = math.cos(mid) * radius
        cz = math.sin(mid) * radius
        add_box(
            mesh,
            center=(cx, y + height * 0.5, cz),
            size=(max(span * 0.95, 0.4), height, depth),
            uv_scale=0.5,
            yaw=yaw,
        )
        br = radius + depth * 0.55
        bx = math.cos(mid) * br
        bz = math.sin(mid) * br
        add_box(
            mesh,
            center=(bx, y + height + 0.35, bz),
            size=(max(span * 0.9, 0.35), 0.7, 0.12),
            uv_scale=0.5,
            yaw=yaw,
        )

def build_environment() -> dict[str, MeshData]:
    floor = MeshData("Floor")
    stage = MeshData("Stage")
    seating = MeshData("Seating")
    architecture = MeshData("Architecture")
    accent = MeshData("Accent")
    backdrop = MeshData("Backdrop")

    segments = 48
    plaza_radius = 18.0

    # Main walkable plaza + outer apron
    add_annulus_floor(floor, y=0.0, inner_radius=0.0, outer_radius=plaza_radius, segments=segments)
    add_annulus_floor(floor, y=0.02, inner_radius=plaza_radius, outer_radius=plaza_radius + 3.5, segments=segments)

    # Slightly raised stage disk
    add_cylinder(stage, center=(0.0, 0.18, -2.0), radius=4.2, height=0.36, segments=32)
    # Stage front lip
    add_box(stage, center=(0.0, 0.12, 1.6), size=(6.5, 0.24, 1.2), uv_scale=0.3)
    # Lectern / focus block (not a Teams-managed object)
    add_box(stage, center=(0.0, 0.75, -0.4), size=(1.1, 1.1, 0.55), uv_scale=0.4)

    # Three seating arcs facing the stage (open toward +Z entrance)
    for ring_i, (radius, y, height, depth) in enumerate(
        [
            (7.5, 0.05, 0.45, 0.7),
            (10.2, 0.15, 0.48, 0.75),
            (12.9, 0.28, 0.5, 0.8),
        ]
    ):
        add_arc_bench(
            seating,
            radius=radius,
            y=y,
            height=height,
            depth=depth,
            start_deg=28,
            end_deg=152,
            segments=14 + ring_i * 2,
        )

    # Entrance path markers (flat runners)
    add_box(floor, center=(0.0, 0.03, 10.5), size=(3.2, 0.04, 8.0), uv_scale=0.2)

    # Perimeter columns
    for i in range(12):
        angle = (2.0 * math.pi * i) / 12.0
        x = math.cos(angle) * (plaza_radius + 0.8)
        z = math.sin(angle) * (plaza_radius + 0.8)
        add_cylinder(architecture, center=(x, 2.0, z), radius=0.28, height=4.0, segments=12)
        add_box(architecture, center=(x, 4.15, z), size=(0.85, 0.22, 0.85), uv_scale=0.4, yaw=angle)

    # Low outer ring wall (open at entrance +Z)
    for i in range(20):
        t0 = math.radians(-150 + i * 15)
        t1 = math.radians(-150 + (i + 1) * 15)
        mid = 0.5 * (t0 + t1)
        mid_deg = math.degrees(mid)
        if 55 <= mid_deg <= 125:
            continue
        span = abs(t1 - t0) * (plaza_radius + 1.6)
        cx = math.cos(mid) * (plaza_radius + 1.6)
        cz = math.sin(mid) * (plaza_radius + 1.6)
        yaw = mid + math.pi * 0.5
        add_box(
            architecture,
            center=(cx, 0.7, cz),
            size=(max(span * 0.92, 0.5), 1.4, 0.35),
            uv_scale=0.35,
            yaw=yaw,
        )

    # Partial canopy rings (visual ceiling without enclosing space)
    for radius, y in [(8.0, 5.2), (12.0, 5.6), (16.0, 6.0)]:
        for i in range(24):
            a0 = (2.0 * math.pi * i) / 24.0
            a1 = (2.0 * math.pi * (i + 1)) / 24.0
            mid = 0.5 * (a0 + a1)
            if 50 <= math.degrees(mid) <= 130:
                continue
            span = abs(a1 - a0) * radius
            cx = math.cos(mid) * radius
            cz = math.sin(mid) * radius
            yaw = mid + math.pi * 0.5
            add_box(
                architecture,
                center=(cx, y, cz),
                size=(max(span * 0.85, 0.4), 0.12, 0.55),
                uv_scale=0.3,
                yaw=yaw,
            )
    # Backdrop wall behind stage for Teams-added screens/content
    add_box(backdrop, center=(0.0, 2.4, -8.2), size=(12.0, 4.6, 0.35), uv_scale=0.15)
    # Side wings
    add_box(backdrop, center=(-7.2, 2.0, -6.5), size=(0.35, 4.0, 4.0), uv_scale=0.15)
    add_box(backdrop, center=(7.2, 2.0, -6.5), size=(0.35, 4.0, 4.0), uv_scale=0.15)
    # Soft header beam
    add_box(architecture, center=(0.0, 4.85, -8.0), size=(12.6, 0.3, 0.8), uv_scale=0.25)

    # Side gathering nooks with planter accents
    for side in (-1.0, 1.0):
        add_box(architecture, center=(side * 14.5, 0.05, 2.0), size=(4.5, 0.1, 4.5), uv_scale=0.25)
        add_box(architecture, center=(side * 16.5, 1.2, 2.0), size=(0.3, 2.4, 4.2), uv_scale=0.3)
        # Planters
        for oz in (-1.2, 1.2):
            add_box(accent, center=(side * 13.2, 0.35, 2.0 + oz), size=(1.1, 0.7, 1.1), uv_scale=0.5)
            add_cylinder(accent, center=(side * 13.2, 1.05, 2.0 + oz), radius=0.35, height=0.7, segments=10)

    # Soft accent rings on stage edge
    for i in range(16):
        angle = (2.0 * math.pi * i) / 16.0
        x = math.cos(angle) * 4.0
        z = -2.0 + math.sin(angle) * 4.0
        add_box(accent, center=(x, 0.4, z), size=(0.25, 0.12, 0.25), uv_scale=1.0)

    return {
        "Floor": floor,
        "Stage": stage,
        "Seating": seating,
        "Architecture": architecture,
        "Accent": accent,
        "Backdrop": backdrop,
    }


MATERIALS: dict[str, tuple[float, float, float, float, float]] = {
    # name: (r, g, b, metallic, roughness)
    "Floor": (0.42, 0.34, 0.26, 0.0, 0.82),
    "Stage": (0.18, 0.20, 0.24, 0.05, 0.55),
    "Seating": (0.22, 0.40, 0.44, 0.0, 0.78),
    "Architecture": (0.78, 0.76, 0.72, 0.0, 0.88),
    "Accent": (0.30, 0.52, 0.38, 0.0, 0.70),
    "Backdrop": (0.12, 0.13, 0.15, 0.1, 0.65),
}


def _align4(n: int) -> int:
    return (n + 3) & ~3


def mesh_to_arrays(mesh: MeshData) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    if not mesh.indices:
        raise ValueError(f"Mesh '{mesh.name}' has no geometry")
    positions = np.asarray(mesh.positions, dtype=np.float32)
    normals = np.asarray(mesh.normals, dtype=np.float32)
    uvs = np.asarray(mesh.uvs, dtype=np.float32)
    indices = np.asarray(mesh.indices, dtype=np.uint32)
    return positions, normals, uvs, indices


def build_glb(meshes: dict[str, MeshData], out_path: Path) -> dict:
    ordered_names = [n for n in MATERIALS if n in meshes and meshes[n].indices]
    blob = bytearray()
    buffer_views: list[BufferView] = []
    accessors: list[Accessor] = []
    materials: list[Material] = []
    gltf_meshes: list[Mesh] = []
    nodes: list[Node] = []

    def append_bytes(data: bytes, target: int) -> int:
        nonlocal blob
        offset = len(blob)
        blob.extend(data)
        pad = _align4(len(blob)) - len(blob)
        if pad:
            blob.extend(b"\x00" * pad)
        buffer_views.append(
            BufferView(buffer=0, byteOffset=offset, byteLength=len(data), target=target)
        )
        return len(buffer_views) - 1

    for name in ordered_names:
        mesh = meshes[name]
        positions, normals, uvs, indices = mesh_to_arrays(mesh)

        pos_view = append_bytes(positions.tobytes(), ARRAY_BUFFER)
        nrm_view = append_bytes(normals.tobytes(), ARRAY_BUFFER)
        uv_view = append_bytes(uvs.tobytes(), ARRAY_BUFFER)
        idx_view = append_bytes(indices.tobytes(), ELEMENT_ARRAY_BUFFER)

        pos_acc = len(accessors)
        accessors.append(
            Accessor(
                bufferView=pos_view,
                componentType=FLOAT,
                count=len(positions),
                type="VEC3",
                max=positions.max(axis=0).tolist(),
                min=positions.min(axis=0).tolist(),
            )
        )
        nrm_acc = len(accessors)
        accessors.append(
            Accessor(
                bufferView=nrm_view,
                componentType=FLOAT,
                count=len(normals),
                type="VEC3",
            )
        )
        uv_acc = len(accessors)
        accessors.append(
            Accessor(
                bufferView=uv_view,
                componentType=FLOAT,
                count=len(uvs),
                type="VEC2",
            )
        )
        idx_acc = len(accessors)
        accessors.append(
            Accessor(
                bufferView=idx_view,
                componentType=UNSIGNED_INT,
                count=len(indices),
                type="SCALAR",
            )
        )

        r, g, b, metallic, roughness = MATERIALS[name]
        mat_index = len(materials)
        materials.append(
            Material(
                name=name,
                pbrMetallicRoughness=PbrMetallicRoughness(
                    baseColorFactor=[r, g, b, 1.0],
                    metallicFactor=metallic,
                    roughnessFactor=roughness,
                ),
                doubleSided=False,
            )
        )

        mesh_index = len(gltf_meshes)
        gltf_meshes.append(
            Mesh(
                name=name,
                primitives=[
                    Primitive(
                        attributes={"POSITION": pos_acc, "NORMAL": nrm_acc, "TEXCOORD_0": uv_acc},
                        indices=idx_acc,
                        material=mat_index,
                    )
                ],
            )
        )
        nodes.append(Node(name=name, mesh=mesh_index))

    # Single root containing all environment parts (Teams-friendly hierarchy)
    root_index = len(nodes)
    nodes.append(Node(name="TeamHarborPlaza", children=list(range(root_index))))

    gltf = GLTF2(
        asset=Asset(version="2.0", generator="teams-immersive-environment-generator"),
        scene=0,
        scenes=[Scene(name="TeamHarborPlaza", nodes=[root_index])],
        nodes=nodes,
        meshes=gltf_meshes,
        materials=materials,
        accessors=accessors,
        bufferViews=buffer_views,
        buffers=[Buffer(byteLength=len(blob))],
    )

    # Embed binary via pygltflib set_binary_blob API
    gltf.set_binary_blob(bytes(blob))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    gltf.save_binary(str(out_path))

    stats = {
        "output": out_path.name,
        "file_size_bytes": out_path.stat().st_size,
        "file_size_mb": round(out_path.stat().st_size / (1024 * 1024), 3),
        "draw_calls": len(ordered_names),
        "meshes": {
            name: {
                "vertices": len(meshes[name].positions),
                "triangles": len(meshes[name].indices) // 3,
            }
            for name in ordered_names
        },
        "total_triangles": sum(len(meshes[n].indices) // 3 for n in ordered_names),
        "total_vertices": sum(len(meshes[n].positions) for n in ordered_names),
        "materials": ordered_names,
        "cameras": 0,
        "lights": 0,
    }
    return stats


def write_thumbnail(path: Path) -> None:
    """Simple brand-forward thumbnail for the Teams environment picker."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return

    w, h = 1280, 720
    img = Image.new("RGB", (w, h), (18, 24, 28))
    draw = ImageDraw.Draw(img)

    # Atmospheric gradient bands
    for y in range(h):
        t = y / h
        r = int(18 + (52 - 18) * t)
        g = int(28 + (78 - 28) * t)
        b = int(34 + (72 - 34) * t)
        draw.line([(0, y), (w, y)], fill=(r, g, b))

    # Plaza ellipse
    draw.ellipse([180, 220, 1100, 620], fill=(96, 78, 58), outline=(140, 118, 92), width=4)
    draw.ellipse([470, 300, 810, 500], fill=(40, 46, 54), outline=(70, 78, 90), width=3)

    # Seating arcs
    for inset, color in [(80, (48, 96, 104)), (150, (42, 88, 96)), (220, (36, 78, 86))]:
        draw.arc([260 + inset, 250 + inset // 2, 1020 - inset, 600 - inset // 3], start=200, end=340, fill=color, width=18)

    # Backdrop
    draw.rectangle([420, 120, 860, 280], fill=(28, 30, 34), outline=(60, 64, 72), width=3)

    # Columns
    for x in (220, 320, 960, 1060):
        draw.rectangle([x, 160, x + 28, 520], fill=(188, 182, 172))

    title = "Team Harbor Plaza"
    subtitle = "Teams Immersive meeting environment"
    try:
        font_lg = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 54)
        font_sm = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 28)
    except OSError:
        font_lg = ImageFont.load_default()
        font_sm = font_lg

    draw.text((64, 40), title, fill=(245, 240, 232), font=font_lg)
    draw.text((68, 108), subtitle, fill=(190, 210, 200), font=font_sm)

    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, format="PNG", optimize=True)


def write_manifest(path: Path, stats: dict) -> None:
    manifest = {
        "name": "Team Harbor Plaza",
        "description": (
            "Walkable amphitheater meeting plaza with central stage, tiered seating, "
            "perimeter columns, side gathering nooks, and a clean backdrop wall for "
            "Teams Immersive runtime content."
        ),
        "format": "glb",
        "teams_immersive": {
            "target": "Custom environment upload to Immersive Collections",
            "recommended_max_mb": 100,
            "hard_limit_mb": 250,
            "recommended_max_draw_calls": 500,
            "cameras_included": False,
            "baked_lights_included": False,
            "teams_managed_objects_included": False,
        },
        "stats": stats,
        "upload": {
            "steps": [
                "Open Teams desktop → Events → Manage → View Immersive Collections",
                "Open or create a Collection → Environments → Upload environment",
                "Upload assets/TeamHarborPlaza.glb and assets/TeamHarborPlaza_thumbnail.png",
                "Actions → Create template, then schedule an immersive event with that template",
            ],
            "docs": [
                "https://learn.microsoft.com/en-us/microsoftteams/teams-immersive-custom-environments",
                "https://learn.microsoft.com/en-us/microsoftteams/teams-immersive-collections",
            ],
        },
        "validate_in": "https://sandbox.babylonjs.com/",
    }
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate Teams Immersive meeting GLB environment")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "assets",
        help="Directory for .glb, thumbnail, and manifest",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    meshes = build_environment()
    glb_path = args.out_dir / "TeamHarborPlaza.glb"
    thumb_path = args.out_dir / "TeamHarborPlaza_thumbnail.png"
    manifest_path = args.out_dir / "TeamHarborPlaza_manifest.json"

    stats = build_glb(meshes, glb_path)
    write_thumbnail(thumb_path)
    write_manifest(manifest_path, stats)

    print(json.dumps(stats, indent=2))
    print(f"Wrote {glb_path}")
    print(f"Wrote {thumb_path}")
    print(f"Wrote {manifest_path}")

    if stats["file_size_mb"] > 100:
        print("WARNING: file exceeds Teams recommended 100 MB", file=sys.stderr)
    if stats["draw_calls"] > 500:
        print("WARNING: draw calls exceed Teams recommended 500", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
