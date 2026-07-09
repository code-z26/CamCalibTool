import unreal


# ==========================
# 参数配置
# ==========================

ROOM_SIZE = 1000

RIGIDBODY_LOCATION = unreal.Vector(
    0,
    0,
    100
)


MARKER_POSITIONS = [
    (-20, -20, 20),
    (20, -20, 20),
    (20, 20, 20),
    (-20, 20, 20)
]


CAMERA_CONFIG = [
    {
        "name": "Camera_1",
        "location": (300, 0, 150),
        "rotation": (0, -20, 180)
    },
    {
        "name": "Camera_2",
        "location": (0, 300, 150),
        "rotation": (0, -20, -90)
    }
]


# ==========================
# 工具函数
# ==========================


def clear_scene():
    """
    删除当前Level所有Actor
    """

    actors = unreal.EditorLevelLibrary.get_all_level_actors()

    for actor in actors:
        unreal.EditorLevelLibrary.destroy_actor(actor)

    print("Scene cleared")


def load_mesh(path):

    return unreal.EditorAssetLibrary.load_asset(path)



def create_mesh_actor(
        name,
        mesh_path,
        location,
        scale
):

    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.StaticMeshActor,
        location,
        unreal.Rotator(0,0,0)
    )


    actor.set_actor_label(name)


    mesh = load_mesh(mesh_path)


    actor.static_mesh_component.set_static_mesh(
        mesh
    )


    actor.set_actor_scale3d(
        scale
    )


    return actor



# ==========================
# 创建地面
# ==========================


def create_floor():

    floor = create_mesh_actor(
        "Floor",
        "/Engine/BasicShapes/Cube",
        unreal.Vector(0,0,-10),
        unreal.Vector(
            10,
            10,
            0.1
        )
    )

    return floor



# ==========================
# 创建刚体
# ==========================


def create_rigidbody():

    body = create_mesh_actor(
        "RigidBody_01",
        "/Engine/BasicShapes/Cube",
        RIGIDBODY_LOCATION,
        unreal.Vector(
            0.2,
            0.2,
            0.2
        )
    )


    return body



# ==========================
# 创建Marker
# ==========================


def create_marker(
        name,
        local_position,
        parent
):

    marker = create_mesh_actor(
        name,
        "/Engine/BasicShapes/Sphere",
        unreal.Vector(
            local_position[0],
            local_position[1],
            local_position[2]
        )
        +
        RIGIDBODY_LOCATION,

        unreal.Vector(
            0.05,
            0.05,
            0.05
        )
    )


    marker.attach_to_actor(
    parent,
    "",
    unreal.AttachmentRule.KEEP_RELATIVE,
    unreal.AttachmentRule.KEEP_RELATIVE,
    unreal.AttachmentRule.KEEP_RELATIVE
)


    return marker


# ==========================
# 创建Camera
# ==========================


def create_camera(
        name,
        location,
        rotation
):

    camera = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.CameraActor,
        unreal.Vector(
            location[0],
            location[1],
            location[2]
        ),
        unreal.Rotator(
            rotation[0],
            rotation[1],
            rotation[2]
        )
    )


    camera.set_actor_label(name)


    return camera

def create_light():

    light = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.DirectionalLight,
        unreal.Vector(0,0,500),
        unreal.Rotator(
            -45,
            -45,
            0
        )
    )

    light.set_actor_label(
        "DirectionalLight"
    )

    return light

def create_skylight():

    sky = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.SkyLight,
        unreal.Vector(0,0,300)
    )

    sky.set_actor_label(
        "SkyLight"
    )

    return sky

# ==========================
# 主函数
# ==========================


def generate_scene():


    print("Start generate mocap scene")


    # 清空

    clear_scene()


    # 地面

    create_floor()

    create_light()

    create_skylight()

    # 刚体

    rigidbody = create_rigidbody()



    # Marker

    for i,pos in enumerate(MARKER_POSITIONS):

        create_marker(
            f"Marker_{i+1}",
            pos,
            rigidbody
        )



    # Camera

    for cam in CAMERA_CONFIG:

        create_camera(
            cam["name"],
            cam["location"],
            cam["rotation"]
        )


    unreal.EditorLevelLibrary.save_current_level()

    print("Mocap scene generated successfully")



generate_scene()