import unreal
import json
import os
import math


# ==============================
# 配置
# ==============================


OUTPUT_DIR = r"D:\bupt\P2\Camera\output"


# 刚体位置

RIGIDBODY_POS = unreal.Vector(
    0,
    0,
    100
)


# marker局部坐标 cm

MARKER_POINTS = [

    (-20,-20,20),
    (20,-20,20),
    (20,20,20),
    (-20,20,20)

]


# marker大小

MARKER_SCALE = 0.5



# Camera

CAMERAS = [

    {
        "name":"Camera_1",
        "location":unreal.Vector(
            300,
            0,
            200
        )
    },


    {
        "name":"Camera_2",
        "location":unreal.Vector(
            0,
            300,
            200
        )
    }

]



# ==============================
# 工具函数
# ==============================


def ensure_dir():

    if not os.path.exists(OUTPUT_DIR):

        os.makedirs(
            OUTPUT_DIR
        )



def clear_scene():

    actors = unreal.EditorLevelLibrary.get_all_level_actors()

    for a in actors:

        unreal.EditorLevelLibrary.destroy_actor(a)


    print("Scene cleared")




def load_asset(path):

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
        unreal.Rotator()
    )


    actor.set_actor_label(
        name
    )


    mesh = load_asset(
        mesh_path
    )


    actor.static_mesh_component.set_static_mesh(
        mesh
    )


    actor.set_actor_scale3d(
        scale
    )


    return actor




# ==============================
# 材质
# ==============================


def create_marker_material():


    mat = unreal.load_asset(
        "/Engine/BasicShapes/BasicShapeMaterial"
    )


    return mat




# ==============================
# Floor
# ==============================


def create_floor():


    floor=create_mesh_actor(

        "Floor",

        "/Engine/BasicShapes/Cube",

        unreal.Vector(
            0,
            0,
            -10
        ),

        unreal.Vector(
            10,
            10,
            0.1
        )
    )


    return floor



# ==============================
# Light
# ==============================


def create_light():


    light=unreal.EditorLevelLibrary.spawn_actor_from_class(

        unreal.DirectionalLight,

        unreal.Vector(
            0,
            0,
            500
        ),

        unreal.Rotator(
            -45,
            -45,
            0
        )

    )


    light.set_actor_label(
        "Main_Light"
    )




    sky=unreal.EditorLevelLibrary.spawn_actor_from_class(

        unreal.SkyLight,

        unreal.Vector(
            0,
            0,
            300
        )

    )


    sky.set_actor_label(
        "SkyLight"
    )



# ==============================
# RigidBody
# ==============================


def create_rigidbody():


    body=create_mesh_actor(

        "RigidBody",

        "/Engine/BasicShapes/Cube",

        RIGIDBODY_POS,

        unreal.Vector(
            0.3,
            0.3,
            0.3
        )
    )


    return body



# ==============================
# Marker
# ==============================


def create_marker(
        index,
        local_pos,
        parent
):


    world_pos = RIGIDBODY_POS + unreal.Vector(

        local_pos[0],
        local_pos[1],
        local_pos[2]

    )



    marker=create_mesh_actor(

        f"Marker_{index}",

        "/Engine/BasicShapes/Sphere",

        world_pos,

        unreal.Vector(
            MARKER_SCALE,
            MARKER_SCALE,
            MARKER_SCALE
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




# ==============================
# Camera
# ==============================


def look_at(
        camera_pos,
        target
):


    direction = target - camera_pos


    return unreal.MathLibrary.find_look_at_rotation(

        camera_pos,

        target

    )




def create_camera(
        config
):


    pos=config["location"]


    rot=look_at(

        pos,

        RIGIDBODY_POS

    )


    cam=unreal.EditorLevelLibrary.spawn_actor_from_class(

        unreal.CameraActor,

        pos,

        rot

    )


    cam.set_actor_label(

        config["name"]

    )


    return cam,rot



# ==============================
# Export GT
# ==============================


def export_data():

    ensure_dir()


    camera_data=[]


    for c in CAMERAS:


        rot=look_at(

            c["location"],

            RIGIDBODY_POS

        )


        camera_data.append(

            {

            "name":c["name"],

            "location":[

                c["location"].x,
                c["location"].y,
                c["location"].z

            ],

            "rotation":[

                rot.pitch,
                rot.yaw,
                rot.roll

            ]

            }

        )



    with open(

        OUTPUT_DIR+"/camera.json",

        "w"

    ) as f:


        json.dump(

            camera_data,

            f,

            indent=4

        )





    gt={

        "frame":0,

        "rigidbody":

        {

        "position":[

            RIGIDBODY_POS.x,
            RIGIDBODY_POS.y,
            RIGIDBODY_POS.z

        ]

        },


        "markers":[]

    }



    for i,p in enumerate(MARKER_POINTS):


        gt["markers"].append(

            {

            "id":i,


            "position":[

            RIGIDBODY_POS.x+p[0],

            RIGIDBODY_POS.y+p[1],

            RIGIDBODY_POS.z+p[2]

            ]

            }

        )



    with open(

        OUTPUT_DIR+"/gt_frame_000.json",

        "w"

    ) as f:


        json.dump(

            gt,

            f,

            indent=4

        )



# ==============================
# Main
# ==============================


def main():


    print(
        "Generate Mocap Scene v0.2"
    )


    ensure_dir()


    clear_scene()


    create_floor()


    create_light()


    body=create_rigidbody()


    for i,p in enumerate(MARKER_POINTS):

        create_marker(

            i+1,

            p,

            body

        )


    for c in CAMERAS:

        create_camera(c)



    export_data()



    unreal.EditorLevelLibrary.save_current_level()



    print(
        "DONE"
    )



main()