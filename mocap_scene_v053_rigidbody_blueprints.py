import json
import os

import unreal


# ===============================
# Asset config
# ===============================

VERSION = "0.5.3-two-rigidbody-blueprints"

BLUEPRINT_PACKAGE = "/Game/Mocap/Blueprints/RigidBodies"
MATERIAL_PACKAGE = "/Game/Mocap/Materials/RigidBodies"
OUTPUT_PATH = r"D:\bupt\P2\Camera\output\room_v050\rigid_bodies.json"

CUBE_MESH_PATH = "/Engine/BasicShapes/Cube"
SPHERE_MESH_PATH = "/Engine/BasicShapes/Sphere"

MARKER_DIAMETER_CM = 3.0
REBUILD_EXISTING_BLUEPRINTS = False
REBUILD_INCOMPLETE_BLUEPRINTS = True
SPAWN_PREVIEW_INSTANCES = True
AUTO_SAVE_LEVEL = True

GENERATED_INSTANCE_TAG = "MocapTestRigidBodyInstance"


RIGID_BODY_SPECS = [
    {
        "asset_name": "BP_TestRigidBody_Box",
        "rigid_body_id": "test_box_01",
        "body_size_cm": [40.0, 30.0, 20.0],
        "preview_location_cm": [-90.0, 0.0, 150.0],
        "preview_rotation_deg": [0.0, -15.0, 0.0],
        "markers": [
            {"id": "B01", "position_cm": [21.5, -10.0, 6.0]},
            {"id": "B02", "position_cm": [21.5, 8.0, -4.0]},
            {"id": "B03", "position_cm": [-12.0, -8.0, 11.5]},
            {"id": "B04", "position_cm": [8.0, 10.0, 11.5]},
            {"id": "B05", "position_cm": [-6.0, -16.5, -2.0]},
            {"id": "B06", "position_cm": [13.0, 16.5, 3.0]},
        ],
    },
    {
        "asset_name": "BP_TestRigidBody_Bar",
        "rigid_body_id": "test_bar_01",
        "body_size_cm": [60.0, 16.0, 16.0],
        "preview_location_cm": [90.0, 0.0, 150.0],
        "preview_rotation_deg": [0.0, 25.0, 8.0],
        "markers": [
            {"id": "R01", "position_cm": [31.5, -5.0, 4.0]},
            {"id": "R02", "position_cm": [31.5, 5.0, -3.0]},
            {"id": "R03", "position_cm": [-31.5, -4.0, 2.0]},
            {"id": "R04", "position_cm": [-12.0, 2.0, 9.5]},
            {"id": "R05", "position_cm": [4.0, -9.5, -2.0]},
            {"id": "R06", "position_cm": [18.0, 9.5, 3.0]},
        ],
    },
]


def to_vector(values):
    return unreal.Vector(float(values[0]), float(values[1]), float(values[2]))


def to_rotator(values):
    return unreal.Rotator(float(values[0]), float(values[1]), float(values[2]))


def get_actor_subsystem():
    return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def get_level_subsystem():
    return unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def get_subobject_subsystem():
    return unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)


def create_color_material(asset_name, color, roughness, emissive_strength=0.0):
    asset_path = MATERIAL_PACKAGE + "/" + asset_name
    existing = None
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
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
        -360,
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
        -360,
        160,
    )
    roughness_node.set_editor_property("r", roughness)
    unreal.MaterialEditingLibrary.connect_material_property(
        roughness_node,
        "",
        unreal.MaterialProperty.MP_ROUGHNESS,
    )

    if emissive_strength > 0.0:
        multiply_node = unreal.MaterialEditingLibrary.create_material_expression(
            material,
            unreal.MaterialExpressionMultiply,
            -100,
            260,
        )
        strength_node = unreal.MaterialEditingLibrary.create_material_expression(
            material,
            unreal.MaterialExpressionConstant,
            -360,
            300,
        )
        strength_node.set_editor_property("r", emissive_strength)
        unreal.MaterialEditingLibrary.connect_material_expressions(
            color_node,
            "",
            multiply_node,
            "A",
        )
        unreal.MaterialEditingLibrary.connect_material_expressions(
            strength_node,
            "",
            multiply_node,
            "B",
        )
        unreal.MaterialEditingLibrary.connect_material_property(
            multiply_node,
            "",
            unreal.MaterialProperty.MP_EMISSIVE_COLOR,
        )

    unreal.MaterialEditingLibrary.recompile_material(material)
    unreal.EditorAssetLibrary.save_asset(asset_path)
    return material


def create_materials():
    return {
        "body": create_color_material(
            "M_TestRigidBody_Dark",
            unreal.LinearColor(0.025, 0.035, 0.045, 1.0),
            0.78,
        ),
        "marker": create_color_material(
            "M_TestMarker_Red",
            unreal.LinearColor(1.0, 0.0, 0.0, 1.0),
            0.46,
            2.0,
        ),
    }


def get_blueprint_component_names(blueprint):
    subsystem = get_subobject_subsystem()
    function_library = unreal.SubobjectDataBlueprintFunctionLibrary
    names = set()
    for handle in subsystem.k2_gather_subobject_data_for_blueprint(blueprint):
        data = function_library.get_data(handle)
        if function_library.is_component(data):
            names.add(str(function_library.get_variable_name(data)))
    return names


def is_blueprint_complete(blueprint):
    expected = {"BodyMesh"}
    expected.update("Marker_%02d" % index for index in range(1, 7))
    component_names = get_blueprint_component_names(blueprint)
    missing = sorted(expected.difference(component_names))
    return len(missing) == 0, missing


def create_blueprint_asset(asset_name):
    asset_path = BLUEPRINT_PACKAGE + "/" + asset_name
    existing = None
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        existing = unreal.EditorAssetLibrary.load_asset(asset_path)

    if existing and not REBUILD_EXISTING_BLUEPRINTS:
        complete, missing = is_blueprint_complete(existing)
        if complete:
            print("RigidBody v0.5.3: using existing complete Blueprint:", asset_path)
            return existing, False
        if not REBUILD_INCOMPLETE_BLUEPRINTS:
            raise RuntimeError(
                "Incomplete Blueprint exists; missing components: " + ", ".join(missing)
            )
        print(
            "RigidBody v0.5.3: rebuilding incomplete Blueprint:",
            asset_path,
            "missing:",
            ", ".join(missing),
        )

    if existing:
        deleted = unreal.EditorAssetLibrary.delete_asset(asset_path)
        if not deleted:
            raise RuntimeError("Could not rebuild Blueprint: " + asset_path)

    unreal.EditorAssetLibrary.make_directory(BLUEPRINT_PACKAGE)
    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", unreal.Actor)
    blueprint = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name,
        BLUEPRINT_PACKAGE,
        unreal.Blueprint,
        factory,
    )
    if not blueprint:
        raise RuntimeError("Could not create Blueprint: " + asset_path)
    return blueprint, True


def get_root_handle(blueprint):
    subsystem = get_subobject_subsystem()
    function_library = unreal.SubobjectDataBlueprintFunctionLibrary
    handles = subsystem.k2_gather_subobject_data_for_blueprint(blueprint)

    for handle in handles:
        data = function_library.get_data(handle)
        if function_library.is_default_scene_root(data):
            subsystem.rename_subobject(handle, "RigidBodyRoot")
            return handle

    raise RuntimeError("DefaultSceneRoot not found in Blueprint")


def add_component(blueprint, parent_handle, component_class, component_name):
    subsystem = get_subobject_subsystem()
    params = unreal.AddNewSubobjectParams(
        parent_handle=parent_handle,
        new_class=component_class,
        blueprint_context=blueprint,
        conform_transform_to_parent=True,
    )
    handle, fail_reason = subsystem.add_new_subobject(params)
    if not unreal.SubobjectDataBlueprintFunctionLibrary.is_handle_valid(handle):
        raise RuntimeError(
            "Could not add component %s: %s" % (component_name, str(fail_reason))
        )

    data = unreal.SubobjectDataBlueprintFunctionLibrary.get_data(handle)
    component = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(data)
    if not component:
        raise RuntimeError("Could not access component template: " + component_name)

    if not subsystem.rename_subobject(handle, component_name):
        raise RuntimeError("Could not rename component: " + component_name)
    return handle, component


def configure_scene_component(component, location, scale, tags):
    component.set_editor_property("relative_location", location)
    component.set_editor_property("relative_rotation", unreal.Rotator(0.0, 0.0, 0.0))
    component.set_editor_property("relative_scale3d", scale)
    component.set_editor_property("component_tags", [unreal.Name(tag) for tag in tags])
    component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)


def build_blueprint(spec, materials):
    asset_path = BLUEPRINT_PACKAGE + "/" + spec["asset_name"]
    blueprint, created = create_blueprint_asset(spec["asset_name"])
    if not created:
        return blueprint

    blueprint.set_editor_property(
        "blueprint_description",
        "Mocap test rigid body with six tagged red markers. "
        "Generated by mocap_scene_v053_rigidbody_blueprints.py",
    )

    root_handle = get_root_handle(blueprint)
    _, body_component = add_component(
        blueprint,
        root_handle,
        unreal.StaticMeshComponent,
        "BodyMesh",
    )
    body_component.set_static_mesh(unreal.EditorAssetLibrary.load_asset(CUBE_MESH_PATH))
    body_component.set_material(0, materials["body"])
    body_size = spec["body_size_cm"]
    configure_scene_component(
        body_component,
        unreal.Vector(0.0, 0.0, 0.0),
        unreal.Vector(
            body_size[0] / 100.0,
            body_size[1] / 100.0,
            body_size[2] / 100.0,
        ),
        ["MocapRigidBodyVisual", "RigidBodyId=" + spec["rigid_body_id"]],
    )

    marker_mesh = unreal.EditorAssetLibrary.load_asset(SPHERE_MESH_PATH)
    marker_scale = MARKER_DIAMETER_CM / 100.0
    for index, marker in enumerate(spec["markers"], start=1):
        component_name = "Marker_%02d" % index
        _, marker_component = add_component(
            blueprint,
            root_handle,
            unreal.StaticMeshComponent,
            component_name,
        )
        marker_component.set_static_mesh(marker_mesh)
        marker_component.set_material(0, materials["marker"])
        configure_scene_component(
            marker_component,
            to_vector(marker["position_cm"]),
            unreal.Vector(marker_scale, marker_scale, marker_scale),
            [
                "MocapMarker",
                "MarkerId=" + marker["id"],
                "RigidBodyId=" + spec["rigid_body_id"],
            ],
        )

    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    unreal.EditorAssetLibrary.save_asset(asset_path)

    print("RigidBody v0.5.3: Blueprint created:", asset_path)
    return blueprint


def remove_preview_instances():
    subsystem = get_actor_subsystem()
    actors = []
    for actor in subsystem.get_all_level_actors():
        tags = [str(tag) for tag in actor.get_editor_property("tags")]
        if GENERATED_INSTANCE_TAG in tags:
            actors.append(actor)
    if actors:
        subsystem.destroy_actors(actors)
    print("RigidBody v0.5.3: removed preview instances:", len(actors))


def spawn_preview_instance(blueprint, spec):
    generated_class = unreal.BlueprintEditorLibrary.generated_class(blueprint)
    actor = get_actor_subsystem().spawn_actor_from_class(
        generated_class,
        to_vector(spec["preview_location_cm"]),
        to_rotator(spec["preview_rotation_deg"]),
        False,
    )
    actor.set_actor_label(spec["asset_name"] + "_Preview")
    actor.set_editor_property(
        "tags",
        [
            unreal.Name("MocapRigidBody"),
            unreal.Name("RigidBodyId=" + spec["rigid_body_id"]),
            unreal.Name(GENERATED_INSTANCE_TAG),
        ],
    )
    return actor


def export_manifest():
    output_dir = os.path.dirname(OUTPUT_PATH)
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    data = {
        "version": VERSION,
        "units": "cm",
        "marker_visual": {
            "type": "red_emissive_sphere",
            "diameter_cm": MARKER_DIAMETER_CM,
            "component_tag": "MocapMarker",
        },
        "rigid_bodies": [
            {
                "rigid_body_id": spec["rigid_body_id"],
                "blueprint_path": BLUEPRINT_PACKAGE + "/" + spec["asset_name"],
                "body_size_cm": spec["body_size_cm"],
                "markers": spec["markers"],
                "preview_transform": {
                    "location_cm": spec["preview_location_cm"],
                    "rotation_pitch_yaw_roll_deg": spec["preview_rotation_deg"],
                },
            }
            for spec in RIGID_BODY_SPECS
        ],
    }

    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
    print("RigidBody v0.5.3: manifest exported:", OUTPUT_PATH)


def save_level():
    if AUTO_SAVE_LEVEL:
        saved = get_level_subsystem().save_current_level()
        print("RigidBody v0.5.3: current level saved:", saved)


def main():
    print("Mocap rigid body Blueprints v0.5.3 start")
    materials = create_materials()
    blueprints = [build_blueprint(spec, materials) for spec in RIGID_BODY_SPECS]

    if SPAWN_PREVIEW_INSTANCES:
        remove_preview_instances()
        for blueprint, spec in zip(blueprints, RIGID_BODY_SPECS):
            spawn_preview_instance(blueprint, spec)

    export_manifest()
    save_level()
    print("Mocap rigid body Blueprints v0.5.3 finished")


if __name__ == "__main__":
    main()
