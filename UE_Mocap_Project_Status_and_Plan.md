# UE 动捕仿真平台开发进展与后续计划

## 项目目标

搭建一个基于 Unreal Engine 的动捕仿真数据生成平台，用于验证 Marker
检测、3D 重建、姿态估计等算法。

整体目标：

    UE5 仿真环境
            |
            |
    生成虚拟相机图像 + Ground Truth
            |
            |
    OpenCV / ArUco / Mobile MoCap算法
            |
            |
    误差评估与算法验证

------------------------------------------------------------------------

# 当前环境

## 软件环境

-   Unreal Engine 5.3.2
-   VS Code
-   Python
-   UE Python API

## 项目目录

    D:\bupt\P2\Camera

主要文件：

    create_cube.py
    create_marker.py
    create_mocap_scene.py
    mocap_scene_generator_v02.py
    mocap_scene_v031.py

------------------------------------------------------------------------

# 已完成工作

## 1. UE Python自动化控制

已完成：

-   UE Python环境配置
-   VS Code编写Python脚本
-   UE Python Console执行脚本

执行方式：

``` python
exec(open(
r"D:\bupt\P2\Camera\xxx.py",
encoding="utf-8"
).read())
```

------------------------------------------------------------------------

# 2. 自动化场景生成 v0.2

已实现：

## 场景清理

自动删除Level中已有Actor。

## 基础环境生成

自动生成：

    Floor
    Light
    SkyLight

## 动捕目标生成

自动生成：

    RigidBody

     ├ Marker_0
     ├ Marker_1
     ├ Marker_2
     └ Marker_3

Marker采用Sphere模拟反光点。

## Camera生成

当前生成：

    Camera_1
    Camera_2

Camera位置：

Camera_1:

    (300,0,200)

Camera_2:

    (0,300,200)

单位：

cm

------------------------------------------------------------------------

# 3. Ground Truth导出 v0.3.1

已完成：

## 3D Marker真值

输出：

    output/gt_3d.json

格式：

``` json
{
 "frame":0,
 "markers":[
   {
    "id":0,
    "position":[x,y,z]
   }
 ]
}
```

包含：

-   Marker ID
-   世界坐标

------------------------------------------------------------------------

## Camera参数导出

输出：

    output/camera.json

包含：

-   Camera位置
-   Camera旋转

------------------------------------------------------------------------

## 2D投影真值

输出：

    output/gt_2d.json

通过投影模型：

    3D坐标
        |
    Camera模型
        |
    2D像素坐标

生成。

------------------------------------------------------------------------

# 当前完成状态

  模块              状态
  ----------------- --------
  UE环境配置        完成
  Python控制UE      完成
  自动生成场景      完成
  自动生成Marker    完成
  Camera创建        完成
  3D GT导出         完成
  2D投影GT导出      完成
  真实RGB图片生成   未完成
  动态运动序列      未完成
  算法闭环验证      未完成

------------------------------------------------------------------------

# v0.3.2 开发进展

新增脚本：

    mocap_scene_v032.py

已实现：

-   继续自动生成基础场景、刚体、4个Marker、2台Camera。
-   为每台Camera创建对应SceneCapture2D。
-   为每台Camera创建TextureRenderTarget2D。
-   输出单帧PNG图像。
-   导出相机内参，包括：
    -   分辨率
    -   FOV
    -   fx / fy / cx / cy
    -   K矩阵
-   修正2D投影逻辑：
    -   使用Camera朝向计算世界点到相机坐标
    -   使用FOV推导内参
    -   只保留相机前方且落在图像范围内的Marker像素

预期输出：

    output/camera.json
    output/gt_3d.json
    output/gt_2d.json
    output/images/Camera_1/frame_0000.png
    output/images/Camera_2/frame_0000.png

执行方式：

``` python
exec(open(
r"D:\bupt\P2\Camera\mocap_scene_v032.py",
encoding="utf-8"
).read())
```

注意：

-   Python语法已检查通过。
-   SceneCapture2D与RenderTarget导出需要在UE Editor Python Console中实际运行验证。

------------------------------------------------------------------------

# v0.3.3 开发计划与实现

新增脚本：

    mocap_scene_v033.py

目标：

    将v0.3.2的单帧截图能力整理成标准数据集输出。

已实现：

-   Marker改为非对称4点布局，降低图像中点重叠的概率。
-   Camera改为斜侧视角，便于观察4个Marker。
-   输出标准数据集目录：

        output/dataset_0001

-   新增场景配置文件：

        scene_config.json

-   保留旧路径兼容输出：

        output/camera.json
        output/gt_3d.json
        output/gt_2d.json
        output/images

标准输出结构：

    output/dataset_0001/
        camera.json
        gt_3d.json
        gt_2d.json
        scene_config.json
        images/
            Camera_1/
                frame_0000.png
            Camera_2/
                frame_0000.png

执行方式：

``` python
exec(open(
r"D:\bupt\P2\Camera\mocap_scene_v033.py",
encoding="utf-8"
).read())
```

------------------------------------------------------------------------

# v0.4 开发计划与实现

新增脚本：

    mocap_scene_v040.py
    make_video_from_sequence.py

目标：

    从单帧静态数据集扩展为多帧动态序列数据集。

已实现：

-   默认生成30帧动态序列。
-   默认帧率30 FPS。
-   刚体沿X方向平移，同时叠加Y/Z方向正弦摆动。
-   Marker半径调整为约5cm，4点布局进一步拉开，降低图像遮挡和粘连。
-   每帧导出双相机PNG图像。
-   每帧导出3D Marker真值。
-   每帧导出2D投影真值。
-   保留首帧gt_3d.json和gt_2d.json，兼容旧算法读取方式。
-   支持将连续PNG后处理为GIF预览。
-   若系统安装ffmpeg，同一脚本可额外输出MP4。

标准输出目录：

    output/dataset_dynamic_0001

标准输出结构：

    output/dataset_dynamic_0001/
        camera.json
        gt_3d.json
        gt_2d.json
        gt_3d_frames.json
        gt_2d_frames.json
        scene_config.json
        videos/
            Camera_1.gif
            Camera_2.gif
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

执行方式：

``` python
exec(open(
r"D:\bupt\P2\Camera\mocap_scene_v040.py",
encoding="utf-8"
).read())
```

生成视频预览：

``` bash
python make_video_from_sequence.py
```

生成MP4：

``` bash
python make_video_from_sequence.py --mp4
```

说明：

-   当前环境已可生成GIF。
-   MP4需要额外安装ffmpeg。

算法组处理建议：

-   读取每台相机下的连续图片。
-   对每帧检测红色Marker中心点。
-   与gt_2d_frames.json计算逐帧2D检测误差。
-   使用camera.json进行多相机三角化。
-   与gt_3d_frames.json计算逐帧3D重建误差。

------------------------------------------------------------------------

# v0.4.1 头盔刚体原型场景

新增脚本：

    mocap_scene_v041_rigidbody.py

目标：

    将早期的“方块刚体”升级为头盔刚体原型，用于后续姿态估计和Marker布局验证。

已实现：

-   生成头盔刚体根节点：

        Helmet_RigidBody_Root

-   生成头盔结构件：

        Helmet_Shell
        Helmet_Front_Visor
        Helmet_Back_Rim
        Helmet_Left_Rim
        Helmet_Right_Rim

-   在头盔外表面布置6个红色Marker贴点。
-   Marker改为薄圆柱贴片，避免呈现为远离头盔的悬浮球。
-   Marker采用非共面布局，避免嵌入头盔实体，便于后续PnP、刚体姿态估计和三角化验证。
-   输出30帧头盔刚体动态原型数据集：

        output/dataset_helmet_0001

标准输出结构：

    output/dataset_helmet_0001/
        camera.json
        gt_3d.json
        gt_2d.json
        gt_3d_frames.json
        gt_2d_frames.json
        scene_config.json
        images/
            Camera_1/
                frame_0000.png
                ...
                frame_0029.png
            Camera_2/
                frame_0000.png
                ...
                frame_0029.png

执行方式：

``` python
exec(open(
r"D:\bupt\P2\Camera\mocap_scene_v041_rigidbody.py",
encoding="utf-8"
).read())
```

注意：

-   当前头盔仍是工程原型，不是最终真实头盔模型。
-   该版本重点验证“头盔刚体局部坐标 + 6个Marker贴点固定挂载 + 连续图像/GT导出”的结构。

------------------------------------------------------------------------

# 当前问题

## 1. Camera参数

目前：

-   Camera位置
-   Camera旋转

已经导出。

但是：

-   真实FOV
-   焦距
-   Sensor参数
-   内参矩阵K

未完成。

------------------------------------------------------------------------

## 2. Marker材质

当前：

默认Sphere材质。

后续需要：

-   白色高反射材质
-   红外Marker模拟

------------------------------------------------------------------------

## 3. 场景复杂度不足

当前：

    Floor
    RigidBody
    Marker
    Camera

缺少：

-   房间
-   墙体
-   遮挡物
-   人体模型

------------------------------------------------------------------------

# 下一阶段开发计划

------------------------------------------------------------------------

# v0.3.2 真实图像生成

目标：

让UE输出真实Camera图像。

实现：

    SceneCapture2D

            |

    RenderTarget

            |

    PNG图片

输出：

    output/images

    Camera_1/
     frame_0000.png

    Camera_2/
     frame_0000.png

------------------------------------------------------------------------

# v0.4 动态运动数据生成

目标：

生成连续运动序列。

实现：

每帧：

    Frame 0

    Marker位置

    Camera采集

    保存GT


    Frame 1

    Marker移动

    Camera采集

    保存GT

输出：

    frame_0000
    frame_0001
    frame_0002
    ...

------------------------------------------------------------------------

# v0.5 算法验证闭环

完整流程：

    UE

    生成RGB图片

    +

    GT


            ↓


    OpenCV / ArUco检测


            ↓


    检测Marker二维位置


            ↓


    PnP / Triangulation


            ↓


    恢复3D位置


            ↓


    和GT比较


            ↓


    RMSE / Error分析

------------------------------------------------------------------------

# 后续优化方向

## v0.5 房间基线（已开发，待 UE 运行验收）

-   新增 `mocap_scene_v050_room.py`
-   房间内部净尺寸：10m × 8m × 3m
-   坐标原点：房间地面中心，地面顶面 Z=0
-   自动创建地面、四面墙和可开关天花板
-   自动创建四盏室内基础点光源
-   使用独立的地面、墙体和天花板中性材质
-   导出 `output/room_v050/room_config.json`
-   当前阶段不创建相机、刚体或 Marker

## v0.5.2 四相机布局（已开发，待 UE 运行验收）

-   在房间四角附近创建 4 台固定 `CameraActor`
-   相机高度 2.5m，共同朝向房间中心 1.5m 高处
-   分辨率 1280 × 720，水平 FOV 60°
-   使用理想针孔模型，当前畸变参数为 0
-   导出相机内参 K、UE 位姿及 OpenCV 世界到相机外参
-   输出 `output/room_v050/camera.json`
-   不清空房间，只替换脚本生成的相机

## v0.5.3 测试刚体 Blueprint（已开发，待 UE 运行验收）

-   创建 `BP_TestRigidBody_Box` 和 `BP_TestRigidBody_Bar`
-   每个 Blueprint 包含根节点、深色 BodyMesh 和 6 个红色 Marker
-   Marker 使用统一组件命名与 `MocapMarker` 标签
-   Marker 布局为非对称、非共面结构
-   自动在房间中心附近生成两个预览实例
-   输出 `output/room_v050/rigid_bodies.json`

## v0.5.4 四相机单刚体动态采集（已开发，待 UE 运行验收）

-   使用 `BP_TestRigidBody_Box` 作为第一轮采集目标
-   为 4 台 `CameraActor` 创建匹配的 `SceneCapture2D` 和 RenderTarget
-   90 帧、30 FPS、1280 × 720，共输出 360 张 PNG
-   刚体执行平移、正弦摆动及 Pitch/Yaw/Roll 组合旋转
-   导出逐帧刚体位姿、四元数和 4 × 4 变换矩阵
-   导出 Marker 局部坐标、世界坐标、相机坐标和 2D 像素坐标
-   导出基础可见性（相机前方、图像范围内），暂不计算物理遮挡
-   输出 `output/dataset_rigidbody_0001`
-   v0.5.4.1：采集时从当前 Level 重新读取相机位姿/FOV 和 Marker 局部坐标
-   v0.5.4.1：`camera.json` 与 `rigid_bodies.json` 不再复制旧配置
-   v0.5.4.1：新采集时删除失效视频和遗留单帧 GT，避免混用旧结果

## 场景

增加：

-   在 v0.5 空房间基础上布置多相机
-   桌椅
-   遮挡物

## Marker

增加：

-   不同Marker数量
-   不同尺寸
-   不同材质

## Camera

增加：

-   多Camera阵列
-   标定参数导出
-   同步误差模拟

## 数据集生成

支持：

-   静态数据
-   动态轨迹
-   不同视角
-   不同遮挡情况

------------------------------------------------------------------------

# 给Codex的任务说明

请基于当前项目状态继续开发。

优先级：

1.  完成 v0.3.2：
    -   UE自动截图
    -   SceneCapture2D
    -   RenderTarget
    -   PNG输出
2.  保持现有输出格式：

```{=html}
<!-- -->
```
    camera.json
    gt_3d.json
    gt_2d.json

3.  代码要求：

-   尽量Python自动化
-   避免手动UE操作
-   保持模块化
-   支持后续动态序列扩展

当前目标：

将UE变成一个可自动生成动捕算法测试数据的平台。
