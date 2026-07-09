import unreal


# 创建位置
location = unreal.Vector(0, 0, 100)
rotation = unreal.Rotator(0,0,0)


# 创建Actor
cube_actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
    unreal.StaticMeshActor,
    location,
    rotation
)


# 加载Cube模型
cube_mesh = unreal.EditorAssetLibrary.load_asset(
    "/Engine/BasicShapes/Cube"
)


# 设置Static Mesh
cube_actor.static_mesh_component.set_static_mesh(
    cube_mesh
)


print("Cube created:", cube_actor)