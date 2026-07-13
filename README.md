# UE Mocap Camera Simulation

本项目用于基于 Unreal Engine 5 生成多相机 Marker 动捕仿真数据，服务于红色 Marker 检测、多相机三角化、刚体姿态估计和误差评估。

当前项目重点不是传统棋盘格相机标定，而是搭建一个可自动生成“相机图像 + Ground Truth”的仿真数据平台。

## 项目目标

整体流程：

```text
UE5 仿真场景
  -> 多相机图片 / 视频
  -> 2D / 3D Ground Truth
  -> OpenCV / Marker 检测
  -> 多相机三角化
  -> 3D 重建误差评估
  -> 刚体姿态误差评估
```

最终希望回答：

```text
1m 内位置精度能否接近 1mm
2m 内位置精度能否小于 3mm
2m 内角度精度能否小于 0.15 度
不同 Marker 尺寸 / 相机数量 / 运动速度 / 遮挡条件下精度如何变化
```

## 当前环境

```text
Unreal Engine 5.3.2
UE Python API
Python
PowerShell
Pillow
ffmpeg 可选，用于输出 MP4
```

## 主要脚本

```text
create_cube.py                 UE Python 最小 Cube 创建测试
create_marker.py               UE Python 最小 Marker 创建测试
create_mocap_scene.py          早期静态场景生成脚本
mocap_scene_generator_v02.py   v0.2 场景 + 基础 GT 导出
mocap_scene_v031.py            v0.3.1 3D/2D GT 初版
mocap_scene_v032.py            v0.3.2 SceneCapture2D + PNG 输出
mocap_scene_v033.py            v0.3.3 标准单帧数据集
mocap_scene_v040.py            v0.4 多帧动态序列数据集
mocap_scene_v041_rigidbody.py  v0.4.1 头盔刚体 + 6 Marker 原型
mocap_scene_v050_room.py       v0.5 10m x 8m 空室内房间基线
mocap_scene_v052_cameras.py    v0.5.2 房间四相机布局 + 参数导出
mocap_scene_v053_rigidbody_blueprints.py  v0.5.3 两种可复用测试刚体 Blueprint
mocap_scene_v054_capture.py    v0.5.4 四相机单刚体动态采集与逐帧 GT
make_video_from_sequence.py    将连续 PNG 合成 GIF / MP4
```

当前场景基线脚本：

```text
mocap_scene_v050_room.py
```

## 快速运行

在 UE Python Console 中执行：

```python
exec(open(
r"D:\bupt\P2\Camera\mocap_scene_v050_room.py",
encoding="utf-8"
).read())
```

该脚本会清空当前 Level 中的 Actor，并生成当前配置为
`10m x 8m x 10m` 的空房间、封闭天花板和四盏基础室内灯。房间中心为
世界坐标 XY 原点，可见地板表面默认位于 `Z=1cm`。房间配置同时写入：

```text
output/room_v050/room_config.json
```

当前房间高度可通过 `ROOM_HEIGHT_CM` 调整。为避免 UE 编辑器的世界网格
与地板表面共面闪烁，可见地板表面默认位于 `Z=1cm`。后续相机和刚体位置
应调用 `clamp_location_to_room()`，将运动限制在 `safe_interior_bounds_cm`
范围内。

房间生成并保存后，在 UE Python Console 中执行四相机布局脚本：

```python
exec(open(
r"D:\bupt\P2\Camera\mocap_scene_v052_cameras.py",
encoding="utf-8"
).read())
```

该脚本保留房间结构，只替换带 `MocapCameraGenerated` 标签的相机。四台
`CameraActor` 位于房间四角附近，共同看向房间中心 1.5m 高处，相机参数输出到：

```text
output/room_v050/camera.json
```

创建两种测试刚体 Blueprint，并在房间中心附近放置预览实例：

```python
exec(open(
r"D:\bupt\P2\Camera\mocap_scene_v053_rigidbody_blueprints.py",
encoding="utf-8"
).read())
```

生成资产：

```text
/Game/Mocap/Blueprints/RigidBodies/BP_TestRigidBody_Box
/Game/Mocap/Blueprints/RigidBodies/BP_TestRigidBody_Bar
```

刚体和 Marker 定义输出到：

```text
output/room_v050/rigid_bodies.json
```

执行四相机单刚体 90 帧动态采集：

```python
exec(open(
r"D:\bupt\P2\Camera\mocap_scene_v054_capture.py",
encoding="utf-8"
).read())
```

数据集输出到：

```text
output/dataset_rigidbody_0001/
```

采集结束后生成 GIF 和 MP4：

```powershell
python make_video_from_sequence.py --mp4
```

检查图片数量和逐帧 JSON 完整性：

```powershell
python validate_dataset_v054.py
```

采集脚本顶部通过 `ACTIVE_PROFILE` 切换目标。目前默认：

```python
ACTIVE_PROFILE = "helmet_static"
```

它会加载：

```text
/Game/Mocap/Blueprints/RigidBodies/BP_HelmetRigidBody
```

并输出四台相机各一张静态验收图到：

```text
output/dataset_helmet_static_0001/images/
```

静态验收通过后，将 Profile 改为：

```python
ACTIVE_PROFILE = "helmet_dynamic"
```

即可生成正式头盔 90 帧动态数据集 `output/dataset_helmet_0001`。

如果要生成 v0.4 动态序列，执行：

```python
exec(open(
r"D:\bupt\P2\Camera\mocap_scene_v040.py",
encoding="utf-8"
).read())
```

也可以查看：

```text
指令.md
```

里面保存了当前推荐执行命令。

## v0.4 当前能力

当前 v0.4 已实现：

```text
自动清理 UE Level
自动生成 Floor / DirectionalLight / SkyLight
自动生成刚体目标
自动生成 4 个红色球形 Marker
自动生成 2 台虚拟相机
自动创建 SceneCapture2D 和 RenderTarget
自动导出连续 PNG 图片
自动导出相机参数 camera.json
自动导出逐帧 2D Ground Truth
自动导出逐帧 3D Ground Truth
支持 GIF / MP4 视频预览生成
```

默认动态参数：

```text
数据集名称：dataset_dynamic_0001
帧数：30
帧率：30 FPS
相机数量：2
图像分辨率：1280 x 720
Marker 半径：约 5 cm
单位：cm
```

刚体运动轨迹：

```text
X 方向从 -60 cm 移动到 60 cm
Y 方向正弦摆动，幅值约 35 cm
Z 方向正弦摆动，幅值约 15 cm
```

## Marker 参数

Marker 大小在脚本中调整：

```python
MARKER_SCALE = 0.10
MARKER_RADIUS_CM = 50.0 * MARKER_SCALE
```

当前半径约：

```text
5 cm
```

当前 Marker 局部坐标：

```python
MARKERS = [
    {"id": 0, "pos": (-110, -75, 80)},
    {"id": 1, "pos": (115, -55, 95)},
    {"id": 2, "pos": (80, 125, 65)},
    {"id": 3, "pos": (-100, 105, 115)},
]
```

## 输出数据集结构

v0.4 默认输出：

```text
output/dataset_dynamic_0001/
  camera.json
  scene_config.json
  gt_3d.json
  gt_2d.json
  gt_3d_frames.json
  gt_2d_frames.json
  images/
    Camera_1/
      frame_0000.png
      frame_0001.png
      ...
      frame_0029.png
    Camera_2/
      frame_0000.png
      frame_0001.png
      ...
      frame_0029.png
  videos/
    Camera_1.gif
    Camera_2.gif
    Camera_1.mp4
    Camera_2.mp4
```

其中 MP4 只有在安装 ffmpeg 后生成。

当前头盔原型脚本默认输出：

```text
output/dataset_helmet_0001/
```

该数据集同样包含连续图片、GT 和可合成的视频预览。

## 输出文件说明

### images/

算法输入图片。

```text
images/Camera_1/frame_0000.png
images/Camera_2/frame_0000.png
```

算法组应从这里读取图像并检测红色 Marker 中心点。

### videos/

视频预览目录。

```text
videos/Camera_1.gif
videos/Camera_2.gif
```

用于人工快速检查动态效果，不建议作为算法输入。

### camera.json

相机参数文件，包含：

```text
相机名称
相机位置
相机旋转
图像宽高
FOV
fx / fy / cx / cy
内参矩阵 K
```

用于后续多相机三角化、重投影误差计算和 3D 重建。

### scene_config.json

数据集说明书，包含：

```text
版本号
数据集名称
帧数
FPS
单位
图像分辨率
刚体运动轨迹
Marker 尺寸和局部坐标
相机参数
输出文件结构
```

### gt_2d_frames.json

逐帧 2D 真值。

包含每一帧、每台相机下每个 Marker 的真实像素坐标。

用于评估：

```text
2D 检测误差
检测率
漏检率
误检率
```

### gt_3d_frames.json

逐帧 3D 真值。

包含每一帧刚体位置和每个 Marker 的世界坐标。

用于评估：

```text
3D 重建误差
RMSE
STD
最大误差
```

### gt_2d.json / gt_3d.json

首帧兼容文件，只保存第 0 帧真值。

用于兼容早期单帧脚本或做快速单帧测试。

## 生成视频

将连续 PNG 合成 GIF：

```bash
python make_video_from_sequence.py
```

当前默认处理：

```text
output/dataset_helmet_0001/
```

生成 MP4：

```bash
python make_video_from_sequence.py --mp4
```

如果 ffmpeg 没有进入 PATH，可手动指定：

```bash
python make_video_from_sequence.py --mp4 --ffmpeg "C:\path\to\ffmpeg.exe"
```

## 给算法组的数据

交付算法组时，最少提供：

```text
output/dataset_dynamic_0001/
```

核心文件：

```text
images/
camera.json
gt_2d_frames.json
gt_3d_frames.json
scene_config.json
```

建议算法处理流程：

```text
1. 读取 images/ 下的连续图片
2. 检测红色 Marker 中心点
3. 输出 detection_result.json
4. 与 gt_2d_frames.json 对比，计算 2D 像素误差
5. 读取 camera.json
6. 用双相机 2D 点做三角化
7. 输出 triangulation_result.json
8. 与 gt_3d_frames.json 对比，计算 3D 重建误差
```

建议算法输出：

```text
detection_result.json
triangulation_result.json
metrics_2d.json
metrics_3d.json
debug_images/
```

## 已完成版本

```text
v0.2    自动生成基础场景，导出相机和 3D GT
v0.3.1  尝试导出 2D 投影 GT
v0.3.2  打通 SceneCapture2D / RenderTarget / PNG 输出
v0.3.3  标准单帧数据集结构
v0.4    多帧动态序列 + 视频预览
```

## 下一步计划

### v0.5 红色 Marker 2D 检测

目标：

```text
读取图片
检测红色 Marker 中心点
输出 detection_result.json
与 gt_2d_frames.json 对比
输出 metrics_2d.json
```

指标：

```text
检测率
漏检率
误检率
2D RMSE
最大像素误差
```

### v0.6 双相机三角化

目标：

```text
根据检测出的 2D 点和 camera.json 恢复 3D Marker
与 gt_3d_frames.json 对比
输出 3D RMSE
```

### v0.7 刚体姿态估计

目标：

```text
根据 3D Marker 点恢复刚体位姿
计算位置误差和角度误差
```

### v0.8 复杂场景

目标：

```text
扩展到 8 台相机
加入房间、墙体、遮挡物
加入多目标
测试不同距离、速度、遮挡和 Marker 尺寸
```
