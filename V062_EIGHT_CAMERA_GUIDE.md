# v0.6.2 Eight-Camera Capture Guide

## Purpose

v0.6.2 adds four cameras without changing the original `Camera_01` to
`Camera_04` positions. This supports a controlled algorithm comparison:

- Four-camera baseline: use `Camera_01` to `Camera_04` only.
- Eight-camera experiment: use `Camera_01` to `Camera_08`.

Both experiments use the same frames, trajectory, rigid body, markers, camera
model, lighting, and exposure.

## Layout

| Cameras | Position design | Height |
|---|---|---:|
| `Camera_01` to `Camera_04` | Original diagonal array at X/Y = +/-100 cm | 220 cm |
| `Camera_05` | South, radius 145 cm | 240 cm |
| `Camera_06` | East, radius 145 cm | 240 cm |
| `Camera_07` | North, radius 145 cm | 240 cm |
| `Camera_08` | West, radius 145 cm | 240 cm |

All cameras look at `(0, 0, 150 cm)`. Horizontal FOV is 70 degrees. The
predicted camera-to-rigid-body-origin range is approximately 1.24 to 2.15 m,
inside the required 0.2 to 2.3 m range. The capture script recalculates this
from actual level camera transforms before every sequence.

## Step 1: Create eight cameras

Run in the UE Python console:

```python
exec(open(
r"D:\bupt\P2\Camera\mocap_scene_v052_cameras.py",
encoding="utf-8"
).read())
```

Expected key log:

```text
Camera v0.6.2: cameras created: 8
```

The script removes managed `Camera_01` to `Camera_08` actors and stale
`Camera_*_Capture` actors before creating the new layout. It does not remove
the room, lights, or rigid-body Blueprint assets.

## Step 2: Optional static check

In `mocap_scene_v054_capture.py`, temporarily set:

```python
ACTIVE_PROFILE = "helmet_static_8cam"
```

Run the capture script and inspect the eight output PNG files under:

```text
output/dataset_helmet_static_8cam_0001/images/
```

## Step 3: Generate the dynamic sequence

Set:

```python
ACTIVE_PROFILE = "helmet_dynamic_8cam"
```

Then run in the UE Python console:

```python
exec(open(
r"D:\bupt\P2\Camera\mocap_scene_v054_capture.py",
encoding="utf-8"
).read())
```

Output dataset:

```text
output/dataset_helmet_8cam_0001/
```

Expected volume:

- 8 camera folders
- 90 PNG frames per camera
- 720 PNG files in total
- synchronized camera, pose, 2D, 3D, and visibility JSON

## Step 4: Generate videos

```powershell
python make_video_from_sequence.py --dataset output\dataset_helmet_8cam_0001 --mp4
```

This produces eight MP4 and eight GIF files. Use PNG frames for precise
evaluation; MP4 is intended for preview and decoder integration.

## Step 5: Validate

```powershell
python validate_dataset_v054.py --dataset output\dataset_helmet_8cam_0001
```

Expected summary:

```text
Dataset validation passed
  Cameras: 8
  Frames per camera: 90
  Total PNG frames: 720
  Markers per rigid body: 6
```

## Algorithm A/B protocol

Use the same eight-camera dataset for both runs:

1. Baseline run: load only `Camera_01` to `Camera_04` and their entries from
   `camera.json` and frame-level JSON.
2. Eight-camera run: load all cameras listed by `scene_config.camera_ids`.
3. Keep marker detector thresholds, matching logic, and pose solver settings
   unchanged.
4. Compare 2D reprojection error, 3D marker error, translation error, rotation
   error, failed-frame count, and temporal jitter.

If 2D error remains high in both runs, improve marker center detection before
attributing the error to camera count. If 2D error is low but 3D or pose error
drops with eight cameras, the added viewpoints and triangulation geometry are
providing the expected benefit.

## Rollback to four cameras

Set the following values:

```python
# mocap_scene_v052_cameras.py
CAMERA_COUNT = 4

# mocap_scene_v054_capture.py
ACTIVE_PROFILE = "helmet_dynamic"
```

The original dataset remains in `output/dataset_helmet_0001` and is not
overwritten by the eight-camera profile.
