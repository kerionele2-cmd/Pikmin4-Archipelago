"""Build a small, reusable 3D version of the project's floral Archipelago logo.

Requires: Pillow, numpy, opencv-python-headless, shapely, trimesh, mapbox-earcut.
The generated GLB keeps the exact floral PNG on the front while extruding its
alpha silhouette, so both the lettering and flowers have real side walls.
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import trimesh
from PIL import Image
from shapely.geometry import Polygon


ROOT = Path(__file__).resolve().parents[1]
LOGO = ROOT / "assets" / "title" / "archipelago-floral-preview.png"
OUTPUT = ROOT / "assets" / "models" / "archipelago-floral-logo.glb"


def contours_to_meshes(alpha: np.ndarray, width: float, height: float) -> list[trimesh.Trimesh]:
    mask = np.where(alpha >= 128, 255, 0).astype(np.uint8)
    contours, hierarchy = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if hierarchy is None:
        raise RuntimeError("The logo PNG has no opaque pixels.")
    hierarchy = hierarchy[0]
    px_to_x = width / alpha.shape[1]
    px_to_y = height / alpha.shape[0]
    meshes: list[trimesh.Trimesh] = []

    for index, contour in enumerate(contours):
        if hierarchy[index][3] != -1:
            continue
        outer = cv2.approxPolyDP(contour, 0.55, True).reshape(-1, 2)
        shell = [(float(x) * px_to_x - width / 2, height / 2 - float(y) * px_to_y) for x, y in outer]
        holes = []
        child = hierarchy[index][2]
        while child != -1:
            hole = cv2.approxPolyDP(contours[child], 0.55, True).reshape(-1, 2)
            holes.append([(float(x) * px_to_x - width / 2, height / 2 - float(y) * px_to_y) for x, y in hole])
            child = hierarchy[child][0]
        polygon = Polygon(shell, holes)
        if polygon.is_valid and polygon.area > 1e-6:
            meshes.append(trimesh.creation.extrude_polygon(polygon, 0.11, engine="earcut"))
    return meshes


def main() -> None:
    image = Image.open(LOGO).convert("RGBA")
    rgba = np.asarray(image)
    source_width, source_height = image.size
    model_width = 8.94
    model_height = model_width * source_height / source_width

    scene = trimesh.Scene()
    side_material = trimesh.visual.material.PBRMaterial(
        name="Leaf green enamel sides",
        baseColorFactor=[0.19, 0.49, 0.055, 1.0],
        metallicFactor=0.12,
        roughnessFactor=0.29,
    )
    for index, mesh in enumerate(contours_to_meshes(rgba[:, :, 3], model_width, model_height)):
        mesh.visual = trimesh.visual.TextureVisuals(material=side_material)
        mesh.apply_translation([0, 0, -0.055])
        scene.add_geometry(mesh, node_name=f"Extruded floral logo {index:03d}")

    # A transparent, textured face preserves all gradients, highlights and fine flower details.
    vertices = np.array([
        [-model_width / 2, -model_height / 2, 0.057],
        [ model_width / 2, -model_height / 2, 0.057],
        [ model_width / 2,  model_height / 2, 0.057],
        [-model_width / 2,  model_height / 2, 0.057],
    ], dtype=np.float64)
    faces = np.array([[0, 1, 2], [0, 2, 3]], dtype=np.int64)
    uv = np.array([[0, 1], [1, 1], [1, 0], [0, 0]], dtype=np.float64)
    face_material = trimesh.visual.material.PBRMaterial(
        name="Original floral artwork",
        baseColorTexture=image,
        metallicFactor=0.06,
        roughnessFactor=0.24,
        alphaMode="BLEND",
        doubleSided=True,
    )
    face = trimesh.Trimesh(vertices=vertices, faces=faces, process=False)
    face.visual = trimesh.visual.TextureVisuals(uv=uv, material=face_material)
    scene.add_geometry(face, node_name="Textured floral front")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    scene.export(OUTPUT, file_type="glb")
    print(f"Created {OUTPUT}")
    print(f"Logo size: {model_width:.2f} x {model_height:.2f} units; depth: 0.11 units")
    print(f"Extruded components: {len(scene.geometry) - 1}")


if __name__ == "__main__":
    main()
