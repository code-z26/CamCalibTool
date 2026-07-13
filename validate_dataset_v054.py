import argparse
import json
from pathlib import Path


DEFAULT_DATASET = Path(r"D:\bupt\P2\Camera\output\dataset_helmet_8cam_0001")


def load_json(path):
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def validate(dataset):
    errors = []
    scene_path = dataset / "scene_config.json"
    if not scene_path.exists():
        return ["Missing scene_config.json"]

    scene = load_json(scene_path)
    frame_count = int(scene["frame_count"])
    camera_ids = list(scene["camera_ids"])

    for required in ["camera.json", "rigid_bodies.json"]:
        if not (dataset / required).exists():
            errors.append("Missing " + required)

    camera_path = dataset / "camera.json"
    if camera_path.exists():
        camera_data = load_json(camera_path)
        exported_ids = [item["camera_id"] for item in camera_data.get("cameras", [])]
        if sorted(exported_ids) != sorted(camera_ids):
            errors.append("camera.json does not match scene camera IDs")

    for camera_id in camera_ids:
        camera_dir = dataset / "images" / camera_id
        frames = sorted(camera_dir.glob("frame_*.png")) if camera_dir.exists() else []
        if len(frames) != frame_count:
            errors.append(
                "%s has %d PNG frames; expected %d"
                % (camera_id, len(frames), frame_count)
            )
            continue
        expected_names = ["frame_%04d.png" % index for index in range(frame_count)]
        actual_names = [frame.name for frame in frames]
        if actual_names != expected_names:
            errors.append(camera_id + " frame filenames are not continuous")

    frame_files = [
        "object_pose_frames.json",
        "gt_3d_frames.json",
        "gt_2d_frames.json",
        "visibility.json",
    ]
    loaded = {}
    for filename in frame_files:
        path = dataset / filename
        if not path.exists():
            errors.append("Missing " + filename)
            continue
        data = load_json(path)
        loaded[filename] = data
        count = len(data.get("frames", []))
        if count != frame_count:
            errors.append(
                "%s has %d frames; expected %d" % (filename, count, frame_count)
            )

    gt_3d = loaded.get("gt_3d_frames.json", {}).get("frames", [])
    for frame in gt_3d:
        frame_markers = frame.get("markers", [])
        if len(frame_markers) != 6:
            errors.append(
                "3D GT frame %s does not contain 6 markers" % frame.get("frame_index")
            )
            break
        marker_ids = [marker.get("marker_id") for marker in frame_markers]
        if len(set(marker_ids)) != 6:
            errors.append(
                "3D GT frame %s marker IDs are not unique"
                % frame.get("frame_index")
            )
            break

    rigid_body_path = dataset / "rigid_bodies.json"
    if rigid_body_path.exists() and gt_3d:
        rigid_body_data = load_json(rigid_body_path)
        rigid_bodies = rigid_body_data.get("rigid_bodies", [])
        if not rigid_bodies:
            errors.append("rigid_bodies.json has no rigid body entries")
        else:
            configured_markers = rigid_bodies[0].get("markers", [])
            configured_ids = [marker.get("id") for marker in configured_markers]
            if len(configured_ids) != 6 or len(set(configured_ids)) != 6:
                errors.append(
                    "rigid_bodies.json must contain 6 unique marker IDs"
                )
            configured = {
                marker["id"]: marker["position_cm"]
                for marker in configured_markers
            }
            frame_zero = {
                marker["marker_id"]: marker["local_position_cm"]
                for marker in gt_3d[0].get("markers", [])
            }
            if sorted(configured) != sorted(frame_zero):
                errors.append("rigid_bodies.json marker IDs do not match 3D GT")
            else:
                for marker_id in configured:
                    delta = max(
                        abs(float(a) - float(b))
                        for a, b in zip(configured[marker_id], frame_zero[marker_id])
                    )
                    if delta > 1e-4:
                        errors.append(
                            "Marker %s local position differs between rigid body config and GT"
                            % marker_id
                        )
                        break

    gt_2d = loaded.get("gt_2d_frames.json", {}).get("frames", [])
    for frame in gt_2d:
        cameras = frame.get("cameras", {})
        if sorted(cameras) != sorted(camera_ids):
            errors.append(
                "2D GT frame %s camera set is incomplete" % frame.get("frame_index")
            )
            break
        if any(len(cameras[camera_id].get("markers", [])) != 6 for camera_id in camera_ids):
            errors.append(
                "2D GT frame %s does not contain 6 markers per camera"
                % frame.get("frame_index")
            )
            break
        if any(
            len(
                {
                    marker.get("marker_id")
                    for marker in cameras[camera_id].get("markers", [])
                }
            )
            != 6
            for camera_id in camera_ids
        ):
            errors.append(
                "2D GT frame %s marker IDs are not unique per camera"
                % frame.get("frame_index")
            )
            break

    if not errors:
        print("Dataset validation passed")
        print("  Dataset:", dataset)
        print("  Cameras:", len(camera_ids))
        print("  Frames per camera:", frame_count)
        print("  Total PNG frames:", len(camera_ids) * frame_count)
        print("  Markers per rigid body: 6")
    return errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    args = parser.parse_args()

    errors = validate(args.dataset)
    if errors:
        print("Dataset validation failed:")
        for error in errors:
            print("  -", error)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
