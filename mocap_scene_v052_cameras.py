import json
import math
import os

import unreal


# ===============================
# Camera config
# ===============================

VERSION = "0.6.2-eight-camera-hybrid-layout"

IMAGE_WIDTH = 1280
IMAGE_HEIGHT = 720
HORIZONTAL_FOV_DEG = 70.0

CAMERA_HEIGHT_CM = 220.0
TARGET_HEIGHT_CM = 150.0
CAMERA_OFFSET_X_CM = 100.0
CAMERA_OFFSET_Y_CM = 100.0
CAMERA_COUNT = 8
ADDITIONAL_CAMERA_RADIUS_CM = 145.0
ADDITIONAL_CAMERA_HEIGHT_CM = 240.0

# Validated against the v0.6.2 90-frame trajectory. Distances are measured
# from each camera center to the rigid-body actor origin.
DESIGNED_DISTANCE_RANGE_M = [1.24, 2.15]
TARGET_WORKING_DISTANCE_RANGE_M = [0.2, 2.3]

ROOM_CONFIG_PATH = r"D:\bupt\P2\Camera\output\room_v050\room_config.json"
CAMERA_CONFIG_PATH = r"D:\bupt\P2\Camera\output\room_v050\camera.json"

DEFAULT_ROOM_LENGTH_CM = 1000.0
DEFAULT_ROOM_WIDTH_CM = 800.0
DEFAULT_ROOM_HEIGHT_CM = 1000.0

CAMERA_TAG = "MocapCamera"
GENERATED_TAG = "MocapCameraGenerated"
CAPTURE_TAG = "MocapCaptureV054"
AUTO_SAVE_LEVEL = True


def vector_to_list(vector):
    return [float(vector.x), float(vector.y), float(vector.z)]


def rotator_to_list(rotator):
    return [float(rotator.pitch), float(rotator.yaw), float(rotator.roll)]


def get_actor_subsystem():
    return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def get_level_subsystem():
    return unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def load_room_config():
    if os.path.exists(ROOM_CONFIG_PATH):
        with open(ROOM_CONFIG_PATH, "r", encoding="utf-8") as file:
            config = json.load(file)
        dimensions = config.get("interior_dimensions_cm", {})
        return {
            "length": float(dimensions.get("length", DEFAULT_ROOM_LENGTH_CM)),
            "width": float(dimensions.get("width", DEFAULT_ROOM_WIDTH_CM)),
            "height": float(dimensions.get("height", DEFAULT_ROOM_HEIGHT_CM)),
            "source": ROOM_CONFIG_PATH,
        }

    print("Warning: room_config.json not found; using camera layout defaults")
    return {
        "length": DEFAULT_ROOM_LENGTH_CM,
        "width": DEFAULT_ROOM_WIDTH_CM,
        "height": DEFAULT_ROOM_HEIGHT_CM,
        "source": "built_in_defaults",
    }


def actor_has_tag(actor, expected_tag):
    tags = actor.get_editor_property("tags")
    return expected_tag in [str(tag) for tag in tags]


def remove_generated_cameras():
    actor_subsystem = get_actor_subsystem()
    managed_labels = {"Camera_%02d" % index for index in range(1, 9)}
    managed_capture_labels = {
        "Camera_%02d_Capture" % index for index in range(1, 9)
    }
    old_camera_actors = [
        actor
        for actor in actor_subsystem.get_all_level_actors()
        if (
            isinstance(actor, unreal.CameraActor)
            and (
                actor_has_tag(actor, GENERATED_TAG)
                or actor_has_tag(actor, CAMERA_TAG)
                or actor.get_actor_label() in managed_labels
            )
        )
        or (
            isinstance(actor, unreal.SceneCapture2D)
            and (
                actor_has_tag(actor, CAPTURE_TAG)
                or actor.get_actor_label() in managed_capture_labels
            )
        )
    ]
    if old_camera_actors:
        actor_subsystem.destroy_actors(old_camera_actors)
    print(
        "Camera v0.6.2: removed managed camera/capture actors:",
        len(old_camera_actors),
    )


def add_camera_tags(actor, camera_id):
    actor.set_editor_property(
        "tags",
        [
            unreal.Name(CAMERA_TAG),
            unreal.Name(GENERATED_TAG),
            unreal.Name("CameraId=" + camera_id),
        ],
    )


def get_intrinsics():
    horizontal_fov_rad = math.radians(HORIZONTAL_FOV_DEG)
    fx = IMAGE_WIDTH / (2.0 * math.tan(horizontal_fov_rad / 2.0))
    fy = fx
    cx = IMAGE_WIDTH / 2.0
    cy = IMAGE_HEIGHT / 2.0
    vertical_fov_rad = 2.0 * math.atan(IMAGE_HEIGHT / (2.0 * fy))

    return {
        "model": "ideal_pinhole",
        "width": IMAGE_WIDTH,
        "height": IMAGE_HEIGHT,
        "horizontal_fov_deg": HORIZONTAL_FOV_DEG,
        "vertical_fov_deg": math.degrees(vertical_fov_rad),
        "fx": fx,
        "fy": fy,
        "cx": cx,
        "cy": cy,
        "K": [
            [fx, 0.0, cx],
            [0.0, fy, cy],
            [0.0, 0.0, 1.0],
        ],
        "distortion_model": "none",
        "distortion_coefficients": [0.0, 0.0, 0.0, 0.0, 0.0],
    }


def dot(a, b):
    return a.x * b.x + a.y * b.y + a.z * b.z


def negate(vector):
    return unreal.Vector(-vector.x, -vector.y, -vector.z)


def get_extrinsics(camera):
    location = camera.get_actor_location()
    forward = camera.get_actor_forward_vector()
    right = camera.get_actor_right_vector()
    up = camera.get_actor_up_vector()
    down = negate(up)

    # UE camera axes: +X forward, +Y right, +Z up.
    camera_ue_to_world = [
        [forward.x, right.x, up.x, location.x],
        [forward.y, right.y, up.y, location.y],
        [forward.z, right.z, up.z, location.z],
        [0.0, 0.0, 0.0, 1.0],
    ]

    # OpenCV camera axes: +X right, +Y down, +Z forward.
    world_to_camera_opencv = [
        [right.x, right.y, right.z, -dot(right, location)],
        [down.x, down.y, down.z, -dot(down, location)],
        [forward.x, forward.y, forward.z, -dot(forward, location)],
        [0.0, 0.0, 0.0, 1.0],
    ]

    camera_opencv_to_world = [
        [right.x, down.x, forward.x, location.x],
        [right.y, down.y, forward.y, location.y],
        [right.z, down.z, forward.z, location.z],
        [0.0, 0.0, 0.0, 1.0],
    ]

    return {
        "ue_world_position_cm": vector_to_list(location),
        "ue_world_rotation_pitch_yaw_roll_deg": rotator_to_list(
            camera.get_actor_rotation()
        ),
        "ue_world_basis": {
            "forward": vector_to_list(forward),
            "right": vector_to_list(right),
            "up": vector_to_list(up),
        },
        "T_camera_ue_to_world": camera_ue_to_world,
        "T_world_to_camera_opencv": world_to_camera_opencv,
        "T_camera_opencv_to_world": camera_opencv_to_world,
    }


def build_camera_layout(room):
    x_offset = CAMERA_OFFSET_X_CM
    y_offset = CAMERA_OFFSET_Y_CM
    camera_height = min(CAMERA_HEIGHT_CM, room["height"] - 50.0)

    layout = [
        {
            "id": "Camera_01",
            "role": "south_west",
            "position": unreal.Vector(-x_offset, -y_offset, camera_height),
        },
        {
            "id": "Camera_02",
            "role": "south_east",
            "position": unreal.Vector(x_offset, -y_offset, camera_height),
        },
        {
            "id": "Camera_03",
            "role": "north_west",
            "position": unreal.Vector(-x_offset, y_offset, camera_height),
        },
        {
            "id": "Camera_04",
            "role": "north_east",
            "position": unreal.Vector(x_offset, y_offset, camera_height),
        },
    ]

    if CAMERA_COUNT == 8:
        upper_height = min(
            ADDITIONAL_CAMERA_HEIGHT_CM,
            room["height"] - 50.0,
        )
        radius = ADDITIONAL_CAMERA_RADIUS_CM
        layout.extend(
            [
                {
                    "id": "Camera_05",
                    "role": "south_upper",
                    "position": unreal.Vector(0.0, -radius, upper_height),
                },
                {
                    "id": "Camera_06",
                    "role": "east_upper",
                    "position": unreal.Vector(radius, 0.0, upper_height),
                },
                {
                    "id": "Camera_07",
                    "role": "north_upper",
                    "position": unreal.Vector(0.0, radius, upper_height),
                },
                {
                    "id": "Camera_08",
                    "role": "west_upper",
                    "position": unreal.Vector(-radius, 0.0, upper_height),
                },
            ]
        )
    elif CAMERA_COUNT != 4:
        raise RuntimeError("CAMERA_COUNT must be 4 or 8")

    return layout


def create_camera(camera_config, target):
    rotation = unreal.MathLibrary.find_look_at_rotation(
        camera_config["position"],
        target,
    )
    camera = get_actor_subsystem().spawn_actor_from_class(
        unreal.CameraActor,
        camera_config["position"],
        rotation,
        False,
    )
    camera.set_actor_label(camera_config["id"])
    add_camera_tags(camera, camera_config["id"])

    component = camera.get_component_by_class(unreal.CameraComponent)
    component.set_editor_property("projection_mode", unreal.CameraProjectionMode.PERSPECTIVE)
    component.set_editor_property("field_of_view", HORIZONTAL_FOV_DEG)
    component.set_editor_property("aspect_ratio", IMAGE_WIDTH / float(IMAGE_HEIGHT))
    component.set_editor_property("constrain_aspect_ratio", True)

    return camera


def verify_room_exists():
    labels = [
        actor.get_actor_label()
        for actor in get_actor_subsystem().get_all_level_actors()
    ]
    required = {
        "Room_Floor",
        "Room_Wall_North",
        "Room_Wall_South",
        "Room_Wall_East",
        "Room_Wall_West",
    }
    missing = sorted(required.difference(labels))
    if missing:
        raise RuntimeError(
            "Room actors are missing. Run mocap_scene_v050_room.py first: "
            + ", ".join(missing)
        )


def export_camera_config(room, cameras, layout, target):
    output_dir = os.path.dirname(CAMERA_CONFIG_PATH)
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    intrinsics = get_intrinsics()
    camera_entries = []
    for camera, layout_item in zip(cameras, layout):
        camera_entries.append(
            {
                "camera_id": layout_item["id"],
                "role": layout_item["role"],
                "ue_actor_class": "CameraActor",
                "target_position_cm": vector_to_list(target),
                "intrinsics": intrinsics,
                "extrinsics": get_extrinsics(camera),
            }
        )

    data = {
        "version": VERSION,
        "units": "cm",
        "room_config_source": room["source"],
        "camera_count": len(camera_entries),
        "layout": {
            "type": (
                "hybrid_eight_camera_array"
                if CAMERA_COUNT == 8
                else "near_field_four_camera_array"
            ),
            "camera_offset_x_cm": CAMERA_OFFSET_X_CM,
            "camera_offset_y_cm": CAMERA_OFFSET_Y_CM,
            "camera_height_cm": CAMERA_HEIGHT_CM,
            "additional_camera_radius_cm": (
                ADDITIONAL_CAMERA_RADIUS_CM if CAMERA_COUNT == 8 else None
            ),
            "additional_camera_height_cm": (
                ADDITIONAL_CAMERA_HEIGHT_CM if CAMERA_COUNT == 8 else None
            ),
            "designed_distance_range_m": DESIGNED_DISTANCE_RANGE_M,
            "target_working_distance_range_m": TARGET_WORKING_DISTANCE_RANGE_M,
        },
        "camera_system": {
            "scene_actor": "CameraActor",
            "capture_actor": "SceneCapture2D will be added in the image capture stage",
            "projection": "perspective",
            "calibration_model": "ideal pinhole with zero lens distortion",
        },
        "coordinate_conventions": {
            "unreal_world": "+X room length, +Y room width, +Z up",
            "unreal_camera": "+X forward, +Y right, +Z up",
            "opencv_camera": "+X right, +Y down, +Z forward",
            "matrix_storage": "row-major",
            "transform_usage": "p_camera = T_world_to_camera_opencv * p_world",
        },
        "cameras": camera_entries,
    }

    with open(CAMERA_CONFIG_PATH, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)

    print("Camera v0.6.2: parameters exported:", CAMERA_CONFIG_PATH)


def save_level():
    if not AUTO_SAVE_LEVEL:
        return
    saved = get_level_subsystem().save_current_level()
    print("Camera v0.6.2: current level saved:", saved)


def main():
    print("Mocap camera layout v0.6.2 start")
    verify_room_exists()
    room = load_room_config()
    remove_generated_cameras()

    target = unreal.Vector(0.0, 0.0, TARGET_HEIGHT_CM)
    layout = build_camera_layout(room)
    cameras = [create_camera(item, target) for item in layout]

    export_camera_config(room, cameras, layout, target)
    save_level()

    print("Camera v0.6.2: cameras created:", len(cameras))
    print("Mocap camera layout v0.6.2 finished")


if __name__ == "__main__":
    main()
