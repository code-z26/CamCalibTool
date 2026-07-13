import json
import os

import unreal


# ===============================
# Room config (Unreal units: cm)
# ===============================

VERSION = "0.5.1-room-bounds"

ROOM_LENGTH_CM = 1000.0
ROOM_WIDTH_CM = 800.0
ROOM_HEIGHT_CM = 1000.0
WALL_THICKNESS_CM = 10.0
FLOOR_THICKNESS_CM = 10.0
CEILING_THICKNESS_CM = 10.0

# Keep the visible floor above the editor world grid at Z=0. This avoids
# flickering black grid lines in the level viewport.
FLOOR_SURFACE_Z_CM = 1.0
INTERIOR_SAFE_MARGIN_CM = 25.0

CREATE_CEILING = True
AUTO_SAVE_LEVEL = True
RESET_EDITOR_VIEW_INSIDE = True

OUTPUT_DIR = r"D:\bupt\P2\Camera\output\room_v050"
ROOM_CONFIG_PATH = os.path.join(OUTPUT_DIR, "room_config.json")

CUBE_MESH_PATH = "/Engine/BasicShapes/Cube"
MATERIAL_PACKAGE = "/Game/Mocap/Materials/Room"

ROOM_TAG = "MocapRoom"
GENERATED_TAG = "MocapGenerated"


def vector_to_list(vector):
    return [float(vector.x), float(vector.y), float(vector.z)]


def get_actor_subsystem():
    return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def get_level_subsystem():
    return unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def get_unreal_editor_subsystem():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)


def clamp_value(value, minimum, maximum):
    return max(minimum, min(maximum, value))


def get_safe_interior_bounds(margin_cm=INTERIOR_SAFE_MARGIN_CM):
    return {
        "min": unreal.Vector(
            -ROOM_LENGTH_CM / 2.0 + margin_cm,
            -ROOM_WIDTH_CM / 2.0 + margin_cm,
            FLOOR_SURFACE_Z_CM + margin_cm,
        ),
        "max": unreal.Vector(
            ROOM_LENGTH_CM / 2.0 - margin_cm,
            ROOM_WIDTH_CM / 2.0 - margin_cm,
            ROOM_HEIGHT_CM - margin_cm,
        ),
    }


def clamp_location_to_room(location, margin_cm=INTERIOR_SAFE_MARGIN_CM):
    bounds = get_safe_interior_bounds(margin_cm)
    return unreal.Vector(
        clamp_value(location.x, bounds["min"].x, bounds["max"].x),
        clamp_value(location.y, bounds["min"].y, bounds["max"].y),
        clamp_value(location.z, bounds["min"].z, bounds["max"].z),
    )


def clear_level():
    actor_subsystem = get_actor_subsystem()
    actors = actor_subsystem.get_all_level_actors()
    if actors:
        actor_subsystem.destroy_actors(actors)
    print("Room v0.5: cleared current level actors:", len(actors))


def spawn_actor(actor_class, location, rotation=None):
    if rotation is None:
        rotation = unreal.Rotator(0.0, 0.0, 0.0)
    return get_actor_subsystem().spawn_actor_from_class(
        actor_class,
        location,
        rotation,
        False,
    )


def add_actor_tags(actor, extra_tags=None):
    tags = [unreal.Name(ROOM_TAG), unreal.Name(GENERATED_TAG)]
    if extra_tags:
        tags.extend(unreal.Name(tag) for tag in extra_tags)
    actor.set_editor_property("tags", tags)


def create_color_material(asset_name, color, roughness):
    asset_path = MATERIAL_PACKAGE + "/" + asset_name
    existing = unreal.EditorAssetLibrary.load_asset(asset_path)
    if existing:
        return existing

    unreal.EditorAssetLibrary.make_directory(MATERIAL_PACKAGE)
    material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name,
        MATERIAL_PACKAGE,
        unreal.Material,
        unreal.MaterialFactoryNew(),
    )

    color_node = unreal.MaterialEditingLibrary.create_material_expression(
        material,
        unreal.MaterialExpressionConstant3Vector,
        -300,
        0,
    )
    color_node.set_editor_property("constant", color)
    unreal.MaterialEditingLibrary.connect_material_property(
        color_node,
        "",
        unreal.MaterialProperty.MP_BASE_COLOR,
    )

    roughness_node = unreal.MaterialEditingLibrary.create_material_expression(
        material,
        unreal.MaterialExpressionConstant,
        -300,
        160,
    )
    roughness_node.set_editor_property("r", roughness)
    unreal.MaterialEditingLibrary.connect_material_property(
        roughness_node,
        "",
        unreal.MaterialProperty.MP_ROUGHNESS,
    )

    unreal.MaterialEditingLibrary.recompile_material(material)
    unreal.EditorAssetLibrary.save_asset(asset_path)
    return material


def create_room_materials():
    return {
        "floor": create_color_material(
            "M_Room_Floor",
            unreal.LinearColor(0.18, 0.20, 0.22, 1.0),
            0.72,
        ),
        "wall": create_color_material(
            "M_Room_Wall",
            unreal.LinearColor(0.62, 0.65, 0.66, 1.0),
            0.82,
        ),
        "ceiling": create_color_material(
            "M_Room_Ceiling",
            unreal.LinearColor(0.72, 0.74, 0.74, 1.0),
            0.86,
        ),
    }


def create_box(name, location, size_cm, material, role):
    actor = spawn_actor(unreal.StaticMeshActor, location)
    actor.set_actor_label(name)
    add_actor_tags(actor, ["RoomRole=" + role])

    mesh = unreal.EditorAssetLibrary.load_asset(CUBE_MESH_PATH)
    component = actor.static_mesh_component
    component.set_static_mesh(mesh)
    component.set_material(0, material)
    component.set_editor_property("mobility", unreal.ComponentMobility.STATIC)

    # Engine BasicShapes Cube is 100 cm on each side.
    actor.set_actor_scale3d(
        unreal.Vector(
            size_cm.x / 100.0,
            size_cm.y / 100.0,
            size_cm.z / 100.0,
        )
    )
    return actor


def create_room_structure(materials):
    half_length = ROOM_LENGTH_CM / 2.0
    half_width = ROOM_WIDTH_CM / 2.0
    half_height = ROOM_HEIGHT_CM / 2.0
    half_wall = WALL_THICKNESS_CM / 2.0

    outer_length = ROOM_LENGTH_CM + 2.0 * WALL_THICKNESS_CM
    outer_width = ROOM_WIDTH_CM + 2.0 * WALL_THICKNESS_CM

    actors = []
    actors.append(
        create_box(
            "Room_Floor",
            unreal.Vector(
                0.0,
                0.0,
                FLOOR_SURFACE_Z_CM - FLOOR_THICKNESS_CM / 2.0,
            ),
            unreal.Vector(outer_length, outer_width, FLOOR_THICKNESS_CM),
            materials["floor"],
            "Floor",
        )
    )

    wall_z = half_height
    actors.append(
        create_box(
            "Room_Wall_North",
            unreal.Vector(0.0, half_width + half_wall, wall_z),
            unreal.Vector(outer_length, WALL_THICKNESS_CM, ROOM_HEIGHT_CM),
            materials["wall"],
            "WallNorth",
        )
    )
    actors.append(
        create_box(
            "Room_Wall_South",
            unreal.Vector(0.0, -half_width - half_wall, wall_z),
            unreal.Vector(outer_length, WALL_THICKNESS_CM, ROOM_HEIGHT_CM),
            materials["wall"],
            "WallSouth",
        )
    )
    actors.append(
        create_box(
            "Room_Wall_East",
            unreal.Vector(half_length + half_wall, 0.0, wall_z),
            unreal.Vector(WALL_THICKNESS_CM, ROOM_WIDTH_CM, ROOM_HEIGHT_CM),
            materials["wall"],
            "WallEast",
        )
    )
    actors.append(
        create_box(
            "Room_Wall_West",
            unreal.Vector(-half_length - half_wall, 0.0, wall_z),
            unreal.Vector(WALL_THICKNESS_CM, ROOM_WIDTH_CM, ROOM_HEIGHT_CM),
            materials["wall"],
            "WallWest",
        )
    )

    if CREATE_CEILING:
        actors.append(
            create_box(
                "Room_Ceiling",
                unreal.Vector(
                    0.0,
                    0.0,
                    ROOM_HEIGHT_CM + CEILING_THICKNESS_CM / 2.0,
                ),
                unreal.Vector(
                    outer_length,
                    outer_width,
                    CEILING_THICKNESS_CM,
                ),
                materials["ceiling"],
                "Ceiling",
            )
        )

    print("Room v0.5: structure actors created:", len(actors))
    return actors


def configure_point_light(light, intensity, attenuation_radius):
    component = light.get_component_by_class(unreal.PointLightComponent)
    component.set_editor_property("intensity", intensity)
    component.set_editor_property("attenuation_radius", attenuation_radius)
    component.set_editor_property("source_radius", 18.0)
    component.set_editor_property("soft_source_radius", 45.0)
    component.set_editor_property("light_color", unreal.Color(255, 244, 224, 255))
    component.set_editor_property("mobility", unreal.ComponentMobility.STATIONARY)


def create_room_lighting():
    positions = [
        (-250.0, -180.0, 265.0),
        (-250.0, 180.0, 265.0),
        (250.0, -180.0, 265.0),
        (250.0, 180.0, 265.0),
    ]

    lights = []
    for index, position in enumerate(positions, start=1):
        light = spawn_actor(
            unreal.PointLight,
            unreal.Vector(position[0], position[1], position[2]),
        )
        light.set_actor_label("Room_Light_%02d" % index)
        add_actor_tags(light, ["RoomRole=Light"])
        configure_point_light(light, 2400.0, 650.0)
        lights.append(light)

    print("Room v0.5: point lights created:", len(lights))
    return lights


def reset_editor_view_inside_room():
    if not RESET_EDITOR_VIEW_INSIDE:
        return

    view_location = clamp_location_to_room(
        unreal.Vector(-350.0, -250.0, 180.0),
        60.0,
    )
    look_target = unreal.Vector(0.0, 0.0, 160.0)
    view_rotation = unreal.MathLibrary.find_look_at_rotation(
        view_location,
        look_target,
    )
    get_unreal_editor_subsystem().set_level_viewport_camera_info(
        view_location,
        view_rotation,
    )
    print("Room v0.5: editor viewport reset inside room")


def export_room_config(structure, lights):
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

    safe_bounds = get_safe_interior_bounds()
    config = {
        "version": VERSION,
        "units": "cm",
        "coordinate_system": {
            "origin": "room_center_at_world_z_0",
            "x_axis": "room_length",
            "y_axis": "room_width",
            "z_axis": "up",
            "visible_floor_surface_z_cm": FLOOR_SURFACE_Z_CM,
        },
        "interior_dimensions_cm": {
            "length": ROOM_LENGTH_CM,
            "width": ROOM_WIDTH_CM,
            "height": ROOM_HEIGHT_CM,
        },
        "construction": {
            "wall_thickness_cm": WALL_THICKNESS_CM,
            "floor_thickness_cm": FLOOR_THICKNESS_CM,
            "ceiling_thickness_cm": CEILING_THICKNESS_CM,
            "ceiling_enabled": CREATE_CEILING,
        },
        "structure_actors": [actor.get_actor_label() for actor in structure],
        "lights": [
            {
                "name": light.get_actor_label(),
                "position_cm": vector_to_list(light.get_actor_location()),
                "intensity": 2400.0,
            }
            for light in lights
        ],
        "safe_interior_bounds_cm": {
            "margin": INTERIOR_SAFE_MARGIN_CM,
            "min": vector_to_list(safe_bounds["min"]),
            "max": vector_to_list(safe_bounds["max"]),
        },
    }

    with open(ROOM_CONFIG_PATH, "w", encoding="utf-8") as file:
        json.dump(config, file, ensure_ascii=False, indent=2)

    print("Room v0.5: config exported:", ROOM_CONFIG_PATH)


def save_level():
    if not AUTO_SAVE_LEVEL:
        print("Room v0.5: auto-save disabled")
        return

    saved = get_level_subsystem().save_current_level()
    print("Room v0.5: current level saved:", saved)


def main():
    print("Mocap room v0.5 start")
    print(
        "Interior size (cm):",
        ROOM_LENGTH_CM,
        "x",
        ROOM_WIDTH_CM,
        "x",
        ROOM_HEIGHT_CM,
    )

    clear_level()
    materials = create_room_materials()
    structure = create_room_structure(materials)
    lights = create_room_lighting()
    export_room_config(structure, lights)
    reset_editor_view_inside_room()
    save_level()

    print("Mocap room v0.5 finished")
    print("Next: add cameras, rigid bodies, and markers inside the room")


if __name__ == "__main__":
    main()
