import json
import math
import os

import unreal


# ===============================
# Dataset config
# ===============================

VERSION = "0.6.2-eight-camera-profiled-capture"

OUTPUT_ROOT = r"D:\bupt\P2\Camera\output"

ACTIVE_PROFILE = "helmet_dynamic_8cam"
CAPTURE_PROFILES = {
    "test_box_dynamic": {
        "dataset_name": "dataset_rigidbody_0001",
        "blueprint_path": (
            "/Game/Mocap/Blueprints/RigidBodies/BP_TestRigidBody_Box"
        ),
        "rigid_body_id": "test_box_01",
        "capture_mode": "dynamic",
        "frame_count": 90,
        "expected_camera_count": 4,
    },
    "helmet_static": {
        "dataset_name": "dataset_helmet_static_0001",
        "blueprint_path": (
            "/Game/Mocap/Blueprints/RigidBodies/BP_HelmetRigidBody"
        ),
        "rigid_body_id": "helmet_01",
        "capture_mode": "static",
        "frame_count": 1,
        "expected_camera_count": 4,
    },
    "helmet_dynamic": {
        "dataset_name": "dataset_helmet_0001",
        "blueprint_path": (
            "/Game/Mocap/Blueprints/RigidBodies/BP_HelmetRigidBody"
        ),
        "rigid_body_id": "helmet_01",
        "capture_mode": "dynamic",
        "frame_count": 90,
        "expected_camera_count": 4,
    },
    "helmet_dynamic_8cam": {
        "dataset_name": "dataset_helmet_8cam_0001",
        "blueprint_path": (
            "/Game/Mocap/Blueprints/RigidBodies/BP_HelmetRigidBody"
        ),
        "rigid_body_id": "helmet_01",
        "capture_mode": "dynamic",
        "frame_count": 90,
        "expected_camera_count": 8,
    },
    "helmet_static_8cam": {
        "dataset_name": "dataset_helmet_static_8cam_0001",
        "blueprint_path": (
            "/Game/Mocap/Blueprints/RigidBodies/BP_HelmetRigidBody"
        ),
        "rigid_body_id": "helmet_01",
        "capture_mode": "static",
        "frame_count": 1,
        "expected_camera_count": 8,
    },
}

PROFILE = CAPTURE_PROFILES[ACTIVE_PROFILE]
DATASET_NAME = PROFILE["dataset_name"]
OUTPUT_DIR = os.path.join(OUTPUT_ROOT, DATASET_NAME)
IMAGE_DIR = os.path.join(OUTPUT_DIR, "images")

RIGID_BODY_BLUEPRINT = PROFILE["blueprint_path"]
RIGID_BODY_ID = PROFILE["rigid_body_id"]
CAPTURE_MODE = PROFILE["capture_mode"]
EXPECTED_CAMERA_COUNT = PROFILE["expected_camera_count"]

IMAGE_WIDTH = 1280
IMAGE_HEIGHT = 720
FRAME_COUNT = PROFILE["frame_count"]
FPS = 30

CAPTURE_PACKAGE = "/Game/Mocap/RenderTargets/V054"
CAPTURE_TAG = "MocapCaptureV054"
TARGET_TAG = "MocapCaptureTargetV054"
CAMERA_TAG = "MocapCamera"
MARKER_TAG = "MocapMarker"

CLEAR_OLD_FRAMES = True
AUTO_SAVE_LEVEL = True

# Keep the bright room from washing out the red helmet markers. These changes
# affect only the existing Room_Light actors and the temporary capture cameras.
NORMALIZE_ROOM_LIGHTS = True
ROOM_LIGHT_LABEL_PREFIX = "Room_Light_"
ROOM_LIGHT_INTENSITY = 100.0
FIXED_CAPTURE_EXPOSURE = True
CAPTURE_EXPOSURE_BIAS = -1.5
MIN_WORKING_DISTANCE_M = 0.2
MAX_WORKING_DISTANCE_M = 2.3
ENFORCE_WORKING_DISTANCE = True

# Keep the moving helmet inside the fixed multi-camera capture volume.
TRAJECTORY_X_MIN_CM = -50.0
TRAJECTORY_X_MAX_CM = 50.0
TRAJECTORY_Y_AMPLITUDE_CM = 20.0
TRAJECTORY_Z_BASE_CM = 150.0
TRAJECTORY_Z_AMPLITUDE_CM = 10.0


def vector_to_list(vector):
    return [float(vector.x), float(vector.y), float(vector.z)]


def rotator_to_list(rotator):
    return [float(rotator.pitch), float(rotator.yaw), float(rotator.roll)]


def quaternion_to_list(quaternion):
    return [
        float(quaternion.x),
        float(quaternion.y),
        float(quaternion.z),
        float(quaternion.w),
    ]


def get_actor_subsystem():
    return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def get_level_subsystem():
    return unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def get_editor_world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def actor_tags(actor):
    return [str(tag) for tag in actor.get_editor_property("tags")]


def actor_has_tag(actor, tag):
    return tag in actor_tags(actor)


def normalize_room_lights():
    if not NORMALIZE_ROOM_LIGHTS:
        return 0

    adjusted = 0
    for actor in get_actor_subsystem().get_all_level_actors():
        if not actor.get_actor_label().startswith(ROOM_LIGHT_LABEL_PREFIX):
            continue
        component = actor.get_component_by_class(unreal.PointLightComponent)
        if not component:
            continue
        component.set_editor_property("intensity", ROOM_LIGHT_INTENSITY)
        adjusted += 1

    print(
        "Capture v0.6.2: normalized room lights:",
        adjusted,
        "intensity:",
        ROOM_LIGHT_INTENSITY,
    )
    return adjusted


def configure_capture_exposure(component):
    if not FIXED_CAPTURE_EXPOSURE:
        return

    settings = component.get_editor_property("post_process_settings")
    settings.set_editor_property("override_auto_exposure_method", True)
    settings.set_editor_property(
        "auto_exposure_method",
        unreal.AutoExposureMethod.AEM_MANUAL,
    )
    settings.set_editor_property("override_auto_exposure_bias", True)
    settings.set_editor_property("auto_exposure_bias", CAPTURE_EXPOSURE_BIAS)
    component.set_editor_property("post_process_settings", settings)
    component.set_editor_property("post_process_blend_weight", 1.0)


def component_tags(component):
    return [str(tag) for tag in component.get_editor_property("component_tags")]


def tag_value(tags, prefix):
    expected = prefix + "="
    for tag in tags:
        if tag.startswith(expected):
            return tag[len(expected):]
    return None


def ensure_output_directories(camera_ids):
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
    if not os.path.exists(IMAGE_DIR):
        os.makedirs(IMAGE_DIR)

    for camera_id in camera_ids:
        camera_dir = os.path.join(IMAGE_DIR, camera_id)
        if not os.path.exists(camera_dir):
            os.makedirs(camera_dir)
        if CLEAR_OLD_FRAMES:
            for filename in os.listdir(camera_dir):
                if filename.startswith("frame_") and filename.endswith(".png"):
                    os.remove(os.path.join(camera_dir, filename))

    # Existing videos no longer match after a new capture. Regenerate them after UE finishes.
    videos_dir = os.path.join(OUTPUT_DIR, "videos")
    if os.path.exists(videos_dir):
        for camera_id in camera_ids:
            for extension in [".gif", ".mp4"]:
                video_path = os.path.join(videos_dir, camera_id + extension)
                if os.path.exists(video_path):
                    os.remove(video_path)

    # These names belong to the legacy single-frame format and are not authoritative in v0.6.2.
    for stale_name in ["gt_2d.json", "gt_3d.json"]:
        stale_path = os.path.join(OUTPUT_DIR, stale_name)
        if os.path.exists(stale_path):
            os.remove(stale_path)


def get_camera_fov(camera):
    component = camera.get_component_by_class(unreal.CameraComponent)
    projection_mode = component.get_editor_property("projection_mode")
    if projection_mode != unreal.CameraProjectionMode.PERSPECTIVE:
        raise RuntimeError(camera.get_actor_label() + " must use perspective projection")
    return float(component.get_editor_property("field_of_view"))


def get_intrinsics(horizontal_fov_deg):
    fov_rad = math.radians(horizontal_fov_deg)
    fx = IMAGE_WIDTH / (2.0 * math.tan(fov_rad / 2.0))
    fy = fx
    return {
        "model": "ideal_pinhole",
        "width": IMAGE_WIDTH,
        "height": IMAGE_HEIGHT,
        "horizontal_fov_deg": horizontal_fov_deg,
        "vertical_fov_deg": math.degrees(
            2.0 * math.atan(IMAGE_HEIGHT / (2.0 * fy))
        ),
        "fx": fx,
        "fy": fy,
        "cx": IMAGE_WIDTH / 2.0,
        "cy": IMAGE_HEIGHT / 2.0,
        "K": [
            [fx, 0.0, IMAGE_WIDTH / 2.0],
            [0.0, fy, IMAGE_HEIGHT / 2.0],
            [0.0, 0.0, 1.0],
        ],
        "distortion_model": "none",
        "distortion_coefficients": [0.0, 0.0, 0.0, 0.0, 0.0],
    }


def find_cameras():
    cameras = []
    for actor in get_actor_subsystem().get_all_level_actors():
        if isinstance(actor, unreal.CameraActor) and actor_has_tag(actor, CAMERA_TAG):
            cameras.append(actor)
    cameras.sort(key=lambda actor: actor.get_actor_label())

    if len(cameras) != EXPECTED_CAMERA_COUNT:
        raise RuntimeError(
            "Expected %d tagged CameraActors, found %d. "
            "Run mocap_scene_v052_cameras.py first."
            % (EXPECTED_CAMERA_COUNT, len(cameras))
        )
    return cameras


def remove_old_capture_actors_and_targets():
    subsystem = get_actor_subsystem()
    old_actors = [
        actor
        for actor in subsystem.get_all_level_actors()
        if actor_has_tag(actor, CAPTURE_TAG) or actor_has_tag(actor, TARGET_TAG)
    ]
    if old_actors:
        subsystem.destroy_actors(old_actors)
    print("Capture v0.6.2: removed old capture actors/targets:", len(old_actors))


def create_render_target(camera_id):
    unreal.EditorAssetLibrary.make_directory(CAPTURE_PACKAGE)
    asset_name = camera_id + "_RT"
    asset_path = CAPTURE_PACKAGE + "/" + asset_name

    if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        render_target = unreal.EditorAssetLibrary.load_asset(asset_path)
    else:
        render_target = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            asset_name,
            CAPTURE_PACKAGE,
            unreal.TextureRenderTarget2D,
            unreal.TextureRenderTargetFactoryNew(),
        )

    render_target.set_editor_property("size_x", IMAGE_WIDTH)
    render_target.set_editor_property("size_y", IMAGE_HEIGHT)
    render_target.set_editor_property(
        "render_target_format",
        unreal.TextureRenderTargetFormat.RTF_RGBA8,
    )
    render_target.set_editor_property(
        "clear_color",
        unreal.LinearColor(0.0, 0.0, 0.0, 1.0),
    )
    unreal.EditorAssetLibrary.save_asset(asset_path)
    return render_target


def create_capture_for_camera(camera):
    camera_id = camera.get_actor_label()
    camera_fov = get_camera_fov(camera)
    render_target = create_render_target(camera_id)
    capture = get_actor_subsystem().spawn_actor_from_class(
        unreal.SceneCapture2D,
        camera.get_actor_location(),
        camera.get_actor_rotation(),
        False,
    )
    capture.set_actor_label(camera_id + "_Capture")
    capture.set_editor_property(
        "tags",
        [unreal.Name(CAPTURE_TAG), unreal.Name("CameraId=" + camera_id)],
    )

    component = capture.get_component_by_class(unreal.SceneCaptureComponent2D)
    component.set_editor_property("texture_target", render_target)
    component.set_editor_property("fov_angle", camera_fov)
    component.set_editor_property(
        "capture_source",
        unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR,
    )
    component.set_editor_property("capture_every_frame", False)
    component.set_editor_property("capture_on_movement", False)
    configure_capture_exposure(component)

    return {
        "camera_id": camera_id,
        "camera": camera,
        "capture_actor": capture,
        "capture_component": component,
        "render_target": render_target,
        "horizontal_fov_deg": camera_fov,
    }


def spawn_capture_target():
    actor_class = unreal.EditorAssetLibrary.load_blueprint_class(RIGID_BODY_BLUEPRINT)
    if not actor_class:
        raise RuntimeError("Rigid body Blueprint not found: " + RIGID_BODY_BLUEPRINT)

    target = get_actor_subsystem().spawn_actor_from_class(
        actor_class,
        unreal.Vector(TRAJECTORY_X_MIN_CM, 0.0, TRAJECTORY_Z_BASE_CM),
        unreal.Rotator(0.0, -30.0, 0.0),
        False,
    )
    target.set_actor_label("CaptureTarget_TestBox")
    target.set_editor_property(
        "tags",
        [unreal.Name(TARGET_TAG), unreal.Name("RigidBodyId=" + RIGID_BODY_ID)],
    )
    return target


def find_markers(target):
    discovered = []
    for component in target.get_components_by_class(unreal.SceneComponent):
        tags = component_tags(component)
        if MARKER_TAG not in tags:
            continue
        marker_id = tag_value(tags, "MarkerId")
        if not marker_id:
            marker_id = component.get_name()
        discovered.append((marker_id, component))
    discovered.sort(key=lambda item: item[1].get_name())

    if len(discovered) != 6:
        raise RuntimeError("Expected 6 tagged markers, found %d" % len(discovered))

    marker_ids = [item[0] for item in discovered]
    if len(set(marker_ids)) != len(marker_ids):
        print(
            "Capture v0.6.2: warning: duplicate MarkerId tags detected; "
            "normalizing IDs to H01-H06 by component name"
        )
        return [
            ("H%02d" % index, item[1])
            for index, item in enumerate(discovered, start=1)
        ]

    return sorted(discovered, key=lambda item: item[0])


def get_target_transform(frame_index):
    if CAPTURE_MODE == "static":
        return (
            unreal.Vector(0.0, 0.0, TRAJECTORY_Z_BASE_CM),
            unreal.Rotator(pitch=0.0, yaw=0.0, roll=0.0),
        )

    if FRAME_COUNT <= 1:
        progress = 0.0
    else:
        progress = frame_index / float(FRAME_COUNT - 1)

    phase = progress * math.pi * 2.0
    location = unreal.Vector(
        TRAJECTORY_X_MIN_CM
        + (TRAJECTORY_X_MAX_CM - TRAJECTORY_X_MIN_CM) * progress,
        TRAJECTORY_Y_AMPLITUDE_CM * math.sin(phase),
        TRAJECTORY_Z_BASE_CM
        + TRAJECTORY_Z_AMPLITUDE_CM * math.sin(progress * math.pi),
    )
    rotation = unreal.Rotator(
        pitch=10.0 * math.sin(phase),
        yaw=-30.0 + 60.0 * progress,
        roll=8.0 * math.sin(phase * 2.0),
    )
    return location, rotation


def validate_camera_working_distances(cameras):
    per_camera = {}
    all_distances_m = []
    for camera in cameras:
        camera_distances_m = []
        camera_location = camera.get_actor_location()
        for frame_index in range(FRAME_COUNT):
            target_location, _ = get_target_transform(frame_index)
            delta = camera_location - target_location
            distance_m = math.sqrt(
                delta.x * delta.x + delta.y * delta.y + delta.z * delta.z
            ) / 100.0
            camera_distances_m.append(distance_m)
            all_distances_m.append(distance_m)
        per_camera[camera.get_actor_label()] = {
            "min_m": min(camera_distances_m),
            "max_m": max(camera_distances_m),
        }

    measured_min = min(all_distances_m)
    measured_max = max(all_distances_m)
    print(
        "Capture v0.6.2: camera working distance range: %.3f-%.3f m"
        % (measured_min, measured_max)
    )
    if ENFORCE_WORKING_DISTANCE and (
        measured_min < MIN_WORKING_DISTANCE_M
        or measured_max > MAX_WORKING_DISTANCE_M
    ):
        raise RuntimeError(
            "Camera working distance %.3f-%.3f m is outside %.3f-%.3f m"
            % (
                measured_min,
                measured_max,
                MIN_WORKING_DISTANCE_M,
                MAX_WORKING_DISTANCE_M,
            )
        )

    return {
        "target_range_m": [MIN_WORKING_DISTANCE_M, MAX_WORKING_DISTANCE_M],
        "measured_range_m": [measured_min, measured_max],
        "per_camera": per_camera,
    }


def dot(vector_a, vector_b):
    return (
        vector_a.x * vector_b.x
        + vector_a.y * vector_b.y
        + vector_a.z * vector_b.z
    )


def project_world_point(point, camera, intrinsics):
    camera_location = camera.get_actor_location()
    delta = point - camera_location
    forward = camera.get_actor_forward_vector()
    right = camera.get_actor_right_vector()
    up = camera.get_actor_up_vector()

    camera_x = dot(delta, right)
    camera_y = -dot(delta, up)
    camera_z = dot(delta, forward)
    in_front = camera_z > 0.0001

    if not in_front:
        return {
            "camera_xyz_cm": [camera_x, camera_y, camera_z],
            "pixel_uv": None,
            "in_front": False,
            "in_frame": False,
        }

    u = intrinsics["fx"] * camera_x / camera_z + intrinsics["cx"]
    v = intrinsics["fy"] * camera_y / camera_z + intrinsics["cy"]
    in_frame = 0.0 <= u < IMAGE_WIDTH and 0.0 <= v < IMAGE_HEIGHT
    return {
        "camera_xyz_cm": [camera_x, camera_y, camera_z],
        "pixel_uv": [round(u, 4), round(v, 4)] if in_frame else None,
        "in_front": True,
        "in_frame": in_frame,
    }


def get_actor_pose(actor):
    location = actor.get_actor_location()
    rotation = actor.get_actor_rotation()
    quaternion = actor.get_actor_transform().rotation
    forward = actor.get_actor_forward_vector()
    right = actor.get_actor_right_vector()
    up = actor.get_actor_up_vector()

    return {
        "location_cm": vector_to_list(location),
        "rotation_pitch_yaw_roll_deg": rotator_to_list(rotation),
        "quaternion_xyzw": quaternion_to_list(quaternion),
        "T_object_to_world": [
            [forward.x, right.x, up.x, location.x],
            [forward.y, right.y, up.y, location.y],
            [forward.z, right.z, up.z, location.z],
            [0.0, 0.0, 0.0, 1.0],
        ],
    }


def get_camera_extrinsics(camera):
    location = camera.get_actor_location()
    rotation = camera.get_actor_rotation()
    forward = camera.get_actor_forward_vector()
    right = camera.get_actor_right_vector()
    up = camera.get_actor_up_vector()
    down = unreal.Vector(-up.x, -up.y, -up.z)

    return {
        "ue_world_position_cm": vector_to_list(location),
        "ue_world_rotation_pitch_yaw_roll_deg": rotator_to_list(rotation),
        "ue_world_basis": {
            "forward": vector_to_list(forward),
            "right": vector_to_list(right),
            "up": vector_to_list(up),
        },
        "T_camera_ue_to_world": [
            [forward.x, right.x, up.x, location.x],
            [forward.y, right.y, up.y, location.y],
            [forward.z, right.z, up.z, location.z],
            [0.0, 0.0, 0.0, 1.0],
        ],
        "T_world_to_camera_opencv": [
            [right.x, right.y, right.z, -dot(right, location)],
            [down.x, down.y, down.z, -dot(down, location)],
            [forward.x, forward.y, forward.z, -dot(forward, location)],
            [0.0, 0.0, 0.0, 1.0],
        ],
        "T_camera_opencv_to_world": [
            [right.x, down.x, forward.x, location.x],
            [right.y, down.y, forward.y, location.y],
            [right.z, down.z, forward.z, location.z],
            [0.0, 0.0, 0.0, 1.0],
        ],
    }


def export_current_camera_config(cameras, intrinsics_by_camera):
    entries = []
    for camera in cameras:
        camera_id = camera.get_actor_label()
        entries.append(
            {
                "camera_id": camera_id,
                "ue_actor_class": "CameraActor",
                "intrinsics": intrinsics_by_camera[camera_id],
                "extrinsics": get_camera_extrinsics(camera),
            }
        )

    write_json(
        "camera.json",
        {
            "version": VERSION,
            "generated_from_current_level": True,
            "units": "cm",
            "camera_count": len(entries),
            "camera_system": {
                "scene_actor": "CameraActor",
                "capture_actor": "SceneCapture2D",
                "projection": "perspective",
                "calibration_model": "ideal pinhole with zero lens distortion",
            },
            "coordinate_conventions": {
                "unreal_world": "+X room length, +Y room width, +Z up",
                "unreal_camera": "+X forward, +Y right, +Z up",
                "opencv_camera": "+X right, +Y down, +Z forward",
                "matrix_storage": "row-major",
                "transform_usage": (
                    "p_camera = T_world_to_camera_opencv * p_world"
                ),
            },
            "cameras": entries,
        },
    )


def export_current_rigid_body_config(target, markers):
    marker_entries = []
    target_transform = target.get_actor_transform()
    for marker_id, component in markers:
        local_position = target_transform.inverse_transform_location(
            component.get_world_location()
        )
        marker_entries.append(
            {
                "id": marker_id,
                "component_name": component.get_name(),
                "position_cm": vector_to_list(local_position),
                "visual_components": get_marker_visual_components(component),
            }
        )

    body_meshes = []
    for component in target.get_components_by_class(unreal.StaticMeshComponent):
        tags = component_tags(component)
        if "MocapRigidBodyVisual" not in tags:
            continue
        static_mesh = component.get_editor_property("static_mesh")
        body_meshes.append(
            {
                "component_name": component.get_name(),
                "static_mesh": static_mesh.get_path_name() if static_mesh else None,
                "relative_scale": vector_to_list(
                    component.get_relative_transform().scale3d
                ),
            }
        )

    if not body_meshes:
        print(
            "Warning: no component tagged MocapRigidBodyVisual; "
            "add this Component Tag to HelmetMesh"
        )

    write_json(
        "rigid_bodies.json",
        {
            "version": VERSION,
            "generated_from_spawned_blueprint_instance": True,
            "units": "cm",
            "marker_visual": {
                "type": "read_from_current_blueprint_components",
                "component_tag": MARKER_TAG,
            },
            "rigid_bodies": [
                {
                    "rigid_body_id": RIGID_BODY_ID,
                    "blueprint_path": RIGID_BODY_BLUEPRINT,
                    "body_meshes": body_meshes,
                    "markers": marker_entries,
                }
            ],
        },
    )


def get_marker_visual_components(marker_component):
    candidates = [marker_component]
    candidates.extend(marker_component.get_children_components(True))
    visuals = []
    for component in candidates:
        if not isinstance(component, unreal.StaticMeshComponent):
            continue
        static_mesh = component.get_editor_property("static_mesh")
        visuals.append(
            {
                "component_name": component.get_name(),
                "static_mesh": static_mesh.get_path_name() if static_mesh else None,
                "relative_scale": vector_to_list(
                    component.get_relative_transform().scale3d
                ),
            }
        )
    return visuals


def capture_frame(capture_data, frame_index):
    frame_name = "frame_%04d.png" % frame_index
    for item in capture_data:
        item["capture_component"].capture_scene()
        camera_dir = os.path.join(IMAGE_DIR, item["camera_id"])
        unreal.RenderingLibrary.export_render_target(
            get_editor_world(),
            item["render_target"],
            camera_dir,
            frame_name,
        )


def build_frame_ground_truth(
    frame_index,
    target,
    markers,
    cameras,
    intrinsics_by_camera,
):
    marker_3d = []
    camera_entries = {camera.get_actor_label(): {"markers": []} for camera in cameras}
    visibility_entries = {camera.get_actor_label(): {} for camera in cameras}

    for marker_id, component in markers:
        world_position = component.get_world_location()
        local_position = target.get_actor_transform().inverse_transform_location(
            world_position
        )
        marker_3d.append(
            {
                "marker_id": marker_id,
                "rigid_body_id": RIGID_BODY_ID,
                "local_position_cm": vector_to_list(local_position),
                "world_position_cm": vector_to_list(world_position),
            }
        )

        for camera in cameras:
            camera_id = camera.get_actor_label()
            projection = project_world_point(
                world_position,
                camera,
                intrinsics_by_camera[camera_id],
            )
            camera_entries[camera_id]["markers"].append(
                {
                    "marker_id": marker_id,
                    "rigid_body_id": RIGID_BODY_ID,
                    "camera_xyz_cm": projection["camera_xyz_cm"],
                    "pixel_uv": projection["pixel_uv"],
                }
            )
            visibility_entries[camera_id][marker_id] = {
                "in_front": projection["in_front"],
                "in_frame": projection["in_frame"],
                "occlusion_tested": False,
            }

    frame_header = {
        "frame_index": frame_index,
        "time_sec": frame_index / float(FPS),
    }
    return {
        "pose": dict(frame_header, rigid_body_id=RIGID_BODY_ID, pose=get_actor_pose(target)),
        "gt_3d": dict(frame_header, markers=marker_3d),
        "gt_2d": dict(frame_header, cameras=camera_entries),
        "visibility": dict(frame_header, cameras=visibility_entries),
    }


def write_json(filename, data):
    path = os.path.join(OUTPUT_DIR, filename)
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
    print("Capture v0.6.2: JSON exported:", path)


def export_scene_config(camera_ids, intrinsics_by_camera, distance_validation):
    write_json(
        "scene_config.json",
        {
            "version": VERSION,
            "active_profile": ACTIVE_PROFILE,
            "capture_mode": CAPTURE_MODE,
            "dataset_name": DATASET_NAME,
            "units": "cm",
            "fps": FPS,
            "frame_count": FRAME_COUNT,
            "duration_sec": FRAME_COUNT / float(FPS),
            "image_width": IMAGE_WIDTH,
            "image_height": IMAGE_HEIGHT,
            "horizontal_fov_deg_by_camera": {
                camera_id: intrinsics_by_camera[camera_id]["horizontal_fov_deg"]
                for camera_id in camera_ids
            },
            "camera_count": len(camera_ids),
            "camera_ids": camera_ids,
            "rigid_body_id": RIGID_BODY_ID,
            "rigid_body_blueprint": RIGID_BODY_BLUEPRINT,
            "camera_to_rigid_body_distance": distance_validation,
            "lighting": {
                "normalized_room_lights": NORMALIZE_ROOM_LIGHTS,
                "room_light_intensity": ROOM_LIGHT_INTENSITY,
                "fixed_capture_exposure": FIXED_CAPTURE_EXPOSURE,
                "capture_exposure_bias": CAPTURE_EXPOSURE_BIAS,
            },
            "trajectory": {
                "x_cm": [TRAJECTORY_X_MIN_CM, TRAJECTORY_X_MAX_CM],
                "y_sine_amplitude_cm": TRAJECTORY_Y_AMPLITUDE_CM,
                "z_base_cm": TRAJECTORY_Z_BASE_CM,
                "z_sine_amplitude_cm": TRAJECTORY_Z_AMPLITUDE_CM,
                "yaw_deg": [-30.0, 30.0],
                "pitch_amplitude_deg": 10.0,
                "roll_amplitude_deg": 8.0,
            },
            "visibility": {
                "in_front": True,
                "image_bounds": True,
                "physical_occlusion": False,
            },
        },
    )


def save_level():
    if AUTO_SAVE_LEVEL:
        saved = get_level_subsystem().save_current_level()
        print("Capture v0.6.2: current level saved:", saved)


def main():
    print("Mocap capture v0.6.2 start")
    cameras = find_cameras()
    camera_ids = [camera.get_actor_label() for camera in cameras]
    distance_validation = validate_camera_working_distances(cameras)
    ensure_output_directories(camera_ids)
    remove_old_capture_actors_and_targets()
    normalize_room_lights()

    capture_data = [create_capture_for_camera(camera) for camera in cameras]
    target = spawn_capture_target()
    markers = find_markers(target)
    intrinsics_by_camera = {
        camera.get_actor_label(): get_intrinsics(get_camera_fov(camera))
        for camera in cameras
    }
    export_current_camera_config(cameras, intrinsics_by_camera)
    export_current_rigid_body_config(target, markers)

    pose_frames = []
    gt_3d_frames = []
    gt_2d_frames = []
    visibility_frames = []

    for frame_index in range(FRAME_COUNT):
        location, rotation = get_target_transform(frame_index)
        target.set_actor_location_and_rotation(location, rotation, False, False)

        frame_gt = build_frame_ground_truth(
            frame_index,
            target,
            markers,
            cameras,
            intrinsics_by_camera,
        )
        capture_frame(capture_data, frame_index)

        pose_frames.append(frame_gt["pose"])
        gt_3d_frames.append(frame_gt["gt_3d"])
        gt_2d_frames.append(frame_gt["gt_2d"])
        visibility_frames.append(frame_gt["visibility"])

        if frame_index == 0 or (frame_index + 1) % 10 == 0:
            print("Capture v0.6.2: completed frame", frame_index + 1, "/", FRAME_COUNT)

    write_json("object_pose_frames.json", {"frames": pose_frames})
    write_json("gt_3d_frames.json", {"frames": gt_3d_frames})
    write_json("gt_2d_frames.json", {"frames": gt_2d_frames})
    write_json("visibility.json", {"frames": visibility_frames})
    export_scene_config(camera_ids, intrinsics_by_camera, distance_validation)
    save_level()

    print("Mocap capture v0.6.2 finished")
    print("Dataset:", OUTPUT_DIR)
    print("Next: run make_video_from_sequence.py --mp4")


if __name__ == "__main__":
    main()
