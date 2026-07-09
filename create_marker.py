import unreal


def create_marker(name, location, scale=0.05):

    # 创建Actor
    marker = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.StaticMeshActor,
        unreal.Vector(
            location[0],
            location[1],
            location[2]
        ),
        unreal.Rotator(0,0,0)
    )


    # 设置名字
    marker.set_actor_label(name)


    # 加载Sphere模型
    sphere_mesh = unreal.EditorAssetLibrary.load_asset(
        "/Engine/BasicShapes/Sphere"
    )


    # 设置Mesh
    marker.static_mesh_component.set_static_mesh(
        sphere_mesh
    )


    # 设置大小
    marker.set_actor_scale3d(
        unreal.Vector(scale,scale,scale)
    )


    return marker



marker=create_marker(
    "Marker_1",
    (0,0,100)
)


print(marker)