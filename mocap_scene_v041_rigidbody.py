import json
import math
import os

import unreal


# ===============================
# Config
# ===============================

OUTPUT_ROOT = r"D:\bupt\P2\Camera\output"
DATASET_NAME = "dataset_helmet_0001"
OUTPUT_DIR = os.path.join(OUTPUT_ROOT, DATASET_NAME)
IMAGE_DIR = os.path.join(OUTPUT_DIR, "images")
LEGACY_IMAGE_DIR = os.path.join(OUTPUT_ROOT, "images")

IMAGE_WIDTH = 1280
IMAGE_HEIGHT = 720
CAMERA_FOV_DEG = 60.0
FRAME_COUNT = 30
FPS = 30

RIGIDBODY_POS = unreal.Vector(0, 0, 100)
RIGIDBODY_START_POS = unreal.Vector(0, 0, 100)
MARKER_SCALE = 0.075
MARKER_RADIUS_CM = 50.0 * MARKER_SCALE

MARKERS = [
    {"id": 0, "pos": (-40, -28, 73), "role": "front_left"},
    {"id": 1, "pos": (0, -40, 74), "role": "front_center"},
    {"id": 2, "pos": (40, -28, 73), "role": "front_right"},
    {"id": 3, "pos": (-38, 18, 78), "role": "rear_left_top"},
    {"id": 4, "pos": (0, 28, 82), "role": "top_center"},
    {"id": 5, "pos": (38, 18, 78), "role": "rear_right_top"},
]

HELMET_PARTS = [
    {
        "name": "Helmet_Shell",
        "mesh": "/Engine/BasicShapes/Sphere",
        "local_pos": (0, 0, 48),
        "scale": (1.35, 1.05, 0.72),
    },
    {
        "name": "Helmet_Front_Visor",
        "mesh": "/Engine/BasicShapes/Cube",
        "local_pos": (0, -62, 43),
        "scale": (0.95, 0.08, 0.18),
    },
    {
        "name": "Helmet_Back_Rim",
        "mesh": "/Engine/BasicShapes/Cube",
        "local_pos": (0, 54, 34),
        "scale": (1.05, 0.06, 0.12),
    },
    {
        "name": "Helmet_Left_Rim",
        "mesh": "/Engine/BasicShapes/Cube",
        "local_pos": (-62, 0, 34),
        "scale": (0.06, 0.95, 0.12),
    },
    {
        "name": "Helmet_Right_Rim",
        "mesh": "/Engine/BasicShapes/Cube",
        "local_pos": (62, 0, 34),
        "scale": (0.06, 0.95, 0.12),
    },
]

CAMERAS = [
    {"name": "Camera_1", "pos": unreal.Vector(480, -260, 260)},
    {"name": "Camera_2", "pos": unreal.Vector(-260, 480, 260)},
]


# ===============================
# Math / JSON helpers
# ===============================

def mkdir(path):
    if not os.path.exists(path):
        os.makedirs(path)


def vec_to_list(v):
    return [float(v.x), float(v.y), float(v.z)]


def rot_to_list(r):
    return [float(r.pitch), float(r.yaw), float(r.roll)]


def get_intrinsics():
    fov_rad = math.radians(CAMERA_FOV_DEG)
    fx = IMAGE_WIDTH / (2.0 * math.tan(fov_rad / 2.0))
    fy = fx
    cx = IMAGE_WIDTH / 2.0
    cy = IMAGE_HEIGHT / 2.0

    return {
        "width": IMAGE_WIDTH,
        "height": IMAGE_HEIGHT,
        "fov_deg": CAMERA_FOV_DEG,
        "fx": fx,
        "fy": fy,
        "cx": cx,
        "cy": cy,
        "K": [
            [fx, 0.0, cx],
            [0.0, fy, cy],
            [0.0, 0.0, 1.0],
        ],
    }


def camera_basis(rot):
    pitch = math.radians(rot.pitch)
    yaw = math.radians(rot.yaw)

    cp = math.cos(pitch)
    sp = math.sin(pitch)
    cy = math.cos(yaw)
    sy = math.sin(yaw)

    forward = (cp * cy, cp * sy, sp)
    right = (-sy, cy, 0.0)
    up = (
        -sp * cy,
        -sp * sy,
        cp,
    )

    return forward, right, up


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def world_to_camera(point, camera_pos, camera_rot):
    delta = (
        point[0] - camera_pos.x,
        point[1] - camera_pos.y,
        point[2] - camera_pos.z,
    )
    forward, right, up = camera_basis(camera_rot)

    return {
        "x": dot(delta, forward),
        "y": dot(delta, right),
        "z": dot(delta, up),
    }


def project_point(point, camera_pos, camera_rot, intrinsics):
    cam = world_to_camera(point, camera_pos, camera_rot)

    if cam["x"] <= 0.0:
        return None

    u = intrinsics["fx"] * (cam["y"] / cam["x"]) + intrinsics["cx"]
    v = intrinsics["cy"] - intrinsics["fy"] * (cam["z"] / cam["x"])

    if u < 0 or u >= IMAGE_WIDTH or v < 0 or v >= IMAGE_HEIGHT:
        return None

    return [round(u, 3), round(v, 3)]


def get_rigidbody_position(frame_index):
    if FRAME_COUNT <= 1:
        return RIGIDBODY_START_POS

    progress = frame_index / float(FRAME_COUNT - 1)

    x = RIGIDBODY_START_POS.x - 60.0 + 120.0 * progress
    y = RIGIDBODY_START_POS.y + 35.0 * math.sin(progress * math.pi * 2.0)
    z = RIGIDBODY_START_POS.z + 15.0 * math.sin(progress * math.pi)

    return unreal.Vector(x, y, z)


def get_trajectory_center():
    return RIGIDBODY_START_POS + unreal.Vector(0, 0, 70)


# ===============================
# Scene creation
# ===============================

def clear_scene():
    actors = unreal.EditorLevelLibrary.get_all_level_actors()

    for actor in actors:
        unreal.EditorLevelLibrary.destroy_actor(actor)

    print("Scene cleared")


def create_mesh(name, mesh_path, location, scale):
    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.StaticMeshActor,
        location,
        unreal.Rotator(),
    )
    actor.set_actor_label(name)

    mesh = unreal.EditorAssetLibrary.load_asset(mesh_path)
    actor.static_mesh_component.set_static_mesh(mesh)
    actor.set_actor_scale3d(scale)

    return actor


def create_marker_material():
    package_path = "/Game/MocapMaterials"
    asset_name = "M_RedMarker"
    asset_path = package_path + "/" + asset_name

    existing = unreal.EditorAssetLibrary.load_asset(asset_path)
    if existing:
        return existing

    unreal.EditorAssetLibrary.make_directory(package_path)

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    material = asset_tools.create_asset(
        asset_name,
        package_path,
        unreal.Material,
        unreal.MaterialFactoryNew(),
    )

    color_node = unreal.MaterialEditingLibrary.create_material_expression(
        material,
        unreal.MaterialExpressionConstant3Vector,
        -300,
        0,
    )
    color_node.set_editor_property("constant", unreal.LinearColor(1.0, 0.0, 0.0, 1.0))

    unreal.MaterialEditingLibrary.connect_material_property(
        color_node,
        "",
        unreal.MaterialProperty.MP_BASE_COLOR,
    )
    unreal.MaterialEditingLibrary.connect_material_property(
        color_node,
        "",
        unreal.MaterialProperty.MP_EMISSIVE_COLOR,
    )

    unreal.MaterialEditingLibrary.recompile_material(material)
    unreal.EditorAssetLibrary.save_asset(asset_path)

    return material


def create_rigidbody_material():
    package_path = "/Game/MocapMaterials"
    asset_name = "M_RigidBody_Dark"
    asset_path = package_path + "/" + asset_name

    existing = unreal.EditorAssetLibrary.load_asset(asset_path)
    if existing:
        return existing

    unreal.EditorAssetLibrary.make_directory(package_path)

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    material = asset_tools.create_asset(
        asset_name,
        package_path,
        unreal.Material,
        unreal.MaterialFactoryNew(),
    )

    color_node = unreal.MaterialEditingLibrary.create_material_expression(
        material,
        unreal.MaterialExpressionConstant3Vector,
        -300,
        0,
    )
    color_node.set_editor_property("constant", unreal.LinearColor(0.02, 0.025, 0.03, 1.0))

    unreal.MaterialEditingLibrary.connect_material_property(
        color_node,
        "",
        unreal.MaterialProperty.MP_BASE_COLOR,
    )

    unreal.MaterialEditingLibrary.recompile_material(material)
    unreal.EditorAssetLibrary.save_asset(asset_path)

    return material


def create_floor():
    return create_mesh(
        "Floor",
        "/Engine/BasicShapes/Cube",
        unreal.Vector(0, 0, -10),
        unreal.Vector(10, 10, 0.1),
    )


def create_light():
    light = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.DirectionalLight,
        unreal.Vector(0, 0, 500),
        unreal.Rotator(-45, -45, 0),
    )
    light.set_actor_label("Main_Light")

    sky = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.SkyLight,
        unreal.Vector(0, 0, 300),
    )
    sky.set_actor_label("SkyLight")


def create_rigidbody():
    rigidbody_material = create_rigidbody_material()

    root = create_mesh(
        "Helmet_RigidBody_Root",
        "/Engine/BasicShapes/Cube",
        RIGIDBODY_START_POS,
        unreal.Vector(1.0, 1.0, 1.0),
    )
    root.static_mesh_component.set_material(0, rigidbody_material)
    root.set_actor_hidden_in_game(True)
    root.static_mesh_component.set_visibility(False)

    for part in HELMET_PARTS:
        local_pos = part["local_pos"]
        scale = part["scale"]
        part_actor = create_mesh(
            part["name"],
            part["mesh"],
            RIGIDBODY_START_POS,
            unreal.Vector(scale[0], scale[1], scale[2]),
        )
        part_actor.static_mesh_component.set_material(0, rigidbody_material)
        part_actor.attach_to_actor(
            root,
            "",
            unreal.AttachmentRule.KEEP_WORLD,
            unreal.AttachmentRule.KEEP_WORLD,
            unreal.AttachmentRule.KEEP_WORLD,
        )
        part_actor.set_actor_relative_location(
            unreal.Vector(local_pos[0], local_pos[1], local_pos[2]),
            False,
            False,
        )

    print("Helmet rigidbody prototype created:", len(HELMET_PARTS), "parts")

    return root


def create_markers(body):
    marker_material = create_marker_material()

    for marker_data in MARKERS:
        local_pos = marker_data["pos"]
        marker = create_mesh(
            "Marker_" + str(marker_data["id"]),
            "/Engine/BasicShapes/Cylinder",
            RIGIDBODY_START_POS,
            unreal.Vector(MARKER_SCALE, MARKER_SCALE, 0.018),
        )
        marker.static_mesh_component.set_material(0, marker_material)

        marker.attach_to_actor(
            body,
            "",
            unreal.AttachmentRule.KEEP_WORLD,
            unreal.AttachmentRule.KEEP_WORLD,
            unreal.AttachmentRule.KEEP_WORLD,
        )
        marker.set_actor_relative_location(
            unreal.Vector(local_pos[0], local_pos[1], local_pos[2]),
            False,
            False,
        )

    print("Markers created:", len(MARKERS))


def create_camera_actor(config):
    rot = unreal.MathLibrary.find_look_at_rotation(config["pos"], get_trajectory_center())

    camera = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.CameraActor,
        config["pos"],
        rot,
    )
    camera.set_actor_label(config["name"])

    camera_component = camera.get_component_by_class(unreal.CameraComponent)
    if camera_component:
        camera_component.set_editor_property("field_of_view", CAMERA_FOV_DEG)

    return camera, rot


# ===============================
# SceneCapture2D / PNG export
# ===============================

def create_render_target(name):
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    package_path = "/Game/MocapRenderTargets"
    asset_name = name + "_RT"

    existing = unreal.EditorAssetLibrary.load_asset(package_path + "/" + asset_name)
    if existing:
        render_target = existing
    else:
        render_target = asset_tools.create_asset(
            asset_name,
            package_path,
            unreal.TextureRenderTarget2D,
            unreal.TextureRenderTargetFactoryNew(),
        )

    render_target.set_editor_property("size_x", IMAGE_WIDTH)
    render_target.set_editor_property("size_y", IMAGE_HEIGHT)
    render_target.set_editor_property(
        "render_target_format",
        unreal.TextureRenderTargetFormat.RTF_RGBA8,
    )
    render_target.set_editor_property("clear_color", unreal.LinearColor(0, 0, 0, 1))

    return render_target


def create_scene_capture(config, camera_rot, render_target):
    capture = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.SceneCapture2D,
        config["pos"],
        camera_rot,
    )
    capture.set_actor_label(config["name"] + "_Capture")

    component = capture.get_component_by_class(unreal.SceneCaptureComponent2D)
    component.set_editor_property("texture_target", render_target)
    component.set_editor_property("fov_angle", CAMERA_FOV_DEG)
    component.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    component.set_editor_property("capture_every_frame", False)
    component.set_editor_property("capture_on_movement", False)

    return capture, component


def export_render_target(render_target, camera_name, frame_index):
    camera_dir = os.path.join(IMAGE_DIR, camera_name)
    mkdir(camera_dir)
    frame_name = "frame_%04d.png" % frame_index

    unreal.RenderingLibrary.export_render_target(
        unreal.EditorLevelLibrary.get_editor_world(),
        render_target,
        camera_dir,
        frame_name,
    )
    print("Image exported:", os.path.join(camera_dir, frame_name))

    legacy_camera_dir = os.path.join(LEGACY_IMAGE_DIR, camera_name)
    mkdir(legacy_camera_dir)
    unreal.RenderingLibrary.export_render_target(
        unreal.EditorLevelLibrary.get_editor_world(),
        render_target,
        legacy_camera_dir,
        "frame_0000.png",
    )


# ===============================
# Export metadata / GT
# ===============================

def marker_world_positions(rigidbody_pos):
    markers = []

    for marker_data in MARKERS:
        local_pos = marker_data["pos"]
        markers.append(
            {
                "id": marker_data["id"],
                "position": [
                    float(rigidbody_pos.x + local_pos[0]),
                    float(rigidbody_pos.y + local_pos[1]),
                    float(rigidbody_pos.z + local_pos[2]),
                ],
            }
        )

    return markers


def export_camera(camera_data, intrinsics):
    output = []

    for data in camera_data:
        output.append(
            {
                "name": data["name"],
                "location": vec_to_list(data["pos"]),
                "rotation": rot_to_list(data["rot"]),
                "intrinsics": intrinsics,
            }
        )

    for base_dir in [OUTPUT_DIR, OUTPUT_ROOT]:
        with open(os.path.join(base_dir, "camera.json"), "w") as f:
            json.dump(output, f, indent=4)


def export_scene_config(camera_data, intrinsics):
    scene_config = {
        "version": "0.4.1-helmet-dynamic-prototype",
        "dataset_name": DATASET_NAME,
        "frame_count": FRAME_COUNT,
        "fps": FPS,
        "unit": "cm",
        "image": {
            "width": IMAGE_WIDTH,
            "height": IMAGE_HEIGHT,
        },
        "camera_fov_deg": CAMERA_FOV_DEG,
        "rigidbody": {
            "name": "Helmet_RigidBody_Root",
            "type": "helmet_with_6_surface_markers",
            "start_position": vec_to_list(get_rigidbody_position(0)),
            "end_position": vec_to_list(get_rigidbody_position(FRAME_COUNT - 1)),
            "parts": [
                {
                    "name": part["name"],
                    "mesh": part["mesh"],
                    "local_position": [
                        float(part["local_pos"][0]),
                        float(part["local_pos"][1]),
                        float(part["local_pos"][2]),
                    ],
                    "scale": [
                        float(part["scale"][0]),
                        float(part["scale"][1]),
                        float(part["scale"][2]),
                    ],
                }
                for part in HELMET_PARTS
            ],
        },
        "trajectory": {
            "type": "dynamic_helmet_prototype",
            "x_range_cm": [
                float(get_rigidbody_position(0).x),
                float(get_rigidbody_position(FRAME_COUNT - 1).x),
            ],
            "y_amplitude_cm": 0.0,
            "z_amplitude_cm": 0.0,
            "duration_sec": round((FRAME_COUNT - 1) / float(FPS), 6),
        },
        "marker": {
            "type": "red_emissive_surface_patch",
            "mesh": "/Engine/BasicShapes/Cylinder",
            "scale": MARKER_SCALE,
            "radius_cm": MARKER_RADIUS_CM,
            "material": "/Game/MocapMaterials/M_RedMarker",
            "layout": "helmet_surface_6_points",
            "points": [
                {
                    "id": marker["id"],
                    "role": marker["role"],
                    "local_position": [
                        float(marker["pos"][0]),
                        float(marker["pos"][1]),
                        float(marker["pos"][2]),
                    ],
                }
                for marker in MARKERS
            ],
        },
        "cameras": [
            {
                "name": camera["name"],
                "location": vec_to_list(camera["pos"]),
                "rotation": rot_to_list(camera["rot"]),
                "intrinsics": intrinsics,
            }
            for camera in camera_data
        ],
        "outputs": {
            "camera": "camera.json",
            "gt_3d": "gt_3d.json",
            "gt_2d": "gt_2d.json",
            "gt_3d_frames": "gt_3d_frames.json",
            "gt_2d_frames": "gt_2d_frames.json",
            "images": "images/<camera_name>/frame_<frame_index>.png",
        },
    }

    for base_dir in [OUTPUT_DIR, OUTPUT_ROOT]:
        with open(os.path.join(base_dir, "scene_config.json"), "w") as f:
            json.dump(scene_config, f, indent=4)


def build_frame_gt(frame_index, camera_data, intrinsics):
    rigidbody_pos = get_rigidbody_position(frame_index)
    markers = marker_world_positions(rigidbody_pos)

    gt3d_frame = {
        "frame": frame_index,
        "time_sec": round(frame_index / float(FPS), 6),
        "rigidbody": {
            "position": vec_to_list(rigidbody_pos),
        },
        "markers": markers,
    }

    gt2d_frame = {
        "frame": frame_index,
        "time_sec": round(frame_index / float(FPS), 6),
        "cameras": [],
    }

    for camera in camera_data:
        cam_data = {
            "name": camera["name"],
            "markers": [],
        }

        for marker in markers:
            cam_data["markers"].append(
                {
                    "id": marker["id"],
                    "pixel": project_point(
                        marker["position"],
                        camera["pos"],
                        camera["rot"],
                        intrinsics,
                    ),
                }
            )

        gt2d_frame["cameras"].append(cam_data)

    return gt3d_frame, gt2d_frame


def export_gt_frames(gt3d_frames, gt2d_frames):
    gt3d = {
        "version": "0.4",
        "frame_count": FRAME_COUNT,
        "fps": FPS,
        "frames": gt3d_frames,
    }
    gt2d = {
        "version": "0.4",
        "frame_count": FRAME_COUNT,
        "fps": FPS,
        "frames": gt2d_frames,
    }

    for base_dir in [OUTPUT_DIR, OUTPUT_ROOT]:
        with open(os.path.join(base_dir, "gt_3d_frames.json"), "w") as f:
            json.dump(gt3d, f, indent=4)
        with open(os.path.join(base_dir, "gt_2d_frames.json"), "w") as f:
            json.dump(gt2d, f, indent=4)

        with open(os.path.join(base_dir, "gt_3d.json"), "w") as f:
            json.dump(gt3d_frames[0], f, indent=4)
        with open(os.path.join(base_dir, "gt_2d.json"), "w") as f:
            json.dump(gt2d_frames[0], f, indent=4)


# ===============================
# Main
# ===============================

def main():
    print("Mocap v0.4.1 helmet prototype start")

    mkdir(OUTPUT_ROOT)
    mkdir(OUTPUT_DIR)
    mkdir(IMAGE_DIR)
    mkdir(LEGACY_IMAGE_DIR)

    clear_scene()
    create_floor()
    create_light()

    body = create_rigidbody()
    create_markers(body)

    intrinsics = get_intrinsics()
    camera_data = []

    for config in CAMERAS:
        print("Capture camera:", config["name"])
        camera, rot = create_camera_actor(config)
        render_target = create_render_target(config["name"])
        capture, component = create_scene_capture(config, rot, render_target)

        camera_data.append(
            {
                "name": config["name"],
                "pos": config["pos"],
                "rot": rot,
                "camera": camera,
                "capture": capture,
                "capture_component": component,
                "render_target": render_target,
            }
        )

    gt3d_frames = []
    gt2d_frames = []

    for frame_index in range(FRAME_COUNT):
        rigidbody_pos = get_rigidbody_position(frame_index)
        body.set_actor_location(rigidbody_pos, False, False)
        print("Export frame:", frame_index, vec_to_list(rigidbody_pos))

        gt3d_frame, gt2d_frame = build_frame_gt(frame_index, camera_data, intrinsics)
        gt3d_frames.append(gt3d_frame)
        gt2d_frames.append(gt2d_frame)

        for camera in camera_data:
            camera["capture_component"].capture_scene()
            export_render_target(
                camera["render_target"],
                camera["name"],
                frame_index,
            )

    export_camera(camera_data, intrinsics)
    export_gt_frames(gt3d_frames, gt2d_frames)
    export_scene_config(camera_data, intrinsics)

    unreal.EditorLevelLibrary.save_current_level()

    print("Dataset exported:", OUTPUT_DIR)
    print("Mocap v0.4.1 helmet prototype finished")


main()
