import unreal
import json
import os
import math


# ===============================
# Config
# ===============================


OUTPUT_DIR = r"D:\bupt\P2\Camera\output"


IMAGE_WIDTH = 1280
IMAGE_HEIGHT = 720


# 假设相机内参
# 后续可以替换成UE真实FOV计算

FX = 900
FY = 900

CX = IMAGE_WIDTH / 2
CY = IMAGE_HEIGHT / 2



# 刚体位置

RIGIDBODY_POS = unreal.Vector(
    0,
    0,
    100
)



# Marker局部坐标(cm)

MARKERS = [

    {
        "id":0,
        "pos":(-20,-20,20)
    },

    {
        "id":1,
        "pos":(20,-20,20)
    },

    {
        "id":2,
        "pos":(20,20,20)
    },

    {
        "id":3,
        "pos":(-20,20,20)
    }

]



# Camera

CAMERAS=[


{
"name":"Camera_1",

"pos":unreal.Vector(
300,
0,
200
)

},


{
"name":"Camera_2",

"pos":unreal.Vector(
0,
300,
200
)

}

]



# ===============================
# Utils
# ===============================


def mkdir():

    if not os.path.exists(
        OUTPUT_DIR
    ):

        os.makedirs(
            OUTPUT_DIR
        )



def vec_to_list(v):

    return [
        float(v.x),
        float(v.y),
        float(v.z)
    ]



def clear_scene():

    actors = unreal.EditorLevelLibrary.get_all_level_actors()


    for a in actors:

        unreal.EditorLevelLibrary.destroy_actor(a)


    print(
        "Scene cleared"
    )



# ===============================
# Scene
# ===============================


def create_mesh(
        name,
        mesh,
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


    asset = unreal.EditorAssetLibrary.load_asset(
        mesh
    )


    actor.static_mesh_component.set_static_mesh(
        asset
    )


    actor.set_actor_scale3d(
        scale
    )


    return actor



def create_floor():

    create_mesh(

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



def create_light():

    unreal.EditorLevelLibrary.spawn_actor_from_class(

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



def create_rigidbody():


    body=create_mesh(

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



def create_markers(body):


    for m in MARKERS:


        world = RIGIDBODY_POS + unreal.Vector(

            m["pos"][0],

            m["pos"][1],

            m["pos"][2]

        )


        marker=create_mesh(

            "Marker_"+str(m["id"]),

            "/Engine/BasicShapes/Sphere",

            world,

            unreal.Vector(
                0.5,
                0.5,
                0.5
            )

        )


        marker.attach_to_actor(

            body,

            "",

            unreal.AttachmentRule.KEEP_RELATIVE,

            unreal.AttachmentRule.KEEP_RELATIVE,

            unreal.AttachmentRule.KEEP_RELATIVE

        )



def create_camera():

    result=[]


    for c in CAMERAS:


        rot = unreal.MathLibrary.find_look_at_rotation(

            c["pos"],

            RIGIDBODY_POS

        )


        cam=unreal.EditorLevelLibrary.spawn_actor_from_class(

            unreal.CameraActor,

            c["pos"],

            rot

        )


        cam.set_actor_label(
            c["name"]
        )


        result.append(
            {
                "name":c["name"],

                "location":vec_to_list(
                    c["pos"]
                ),

                "rotation":
                [
                    rot.pitch,
                    rot.yaw,
                    rot.roll
                ]

            }
        )


    return result



# ===============================
# Projection
# ===============================


def world_to_camera(
        point,
        camera
):


    """
    简化投影
    UE坐标:
    X forward
    Y right
    Z up

    """

    x = point[0]-camera[0]
    y = point[1]-camera[1]
    z = point[2]-camera[2]


    if x <= 0:

        return None



    u = FX*(y/x)+CX


    v = FY*(-z/x)+CY



    return [

        round(u,3),

        round(v,3)

    ]



# ===============================
# Export
# ===============================


def export_camera(data):


    with open(

        OUTPUT_DIR+"/camera.json",

        "w"

    ) as f:


        json.dump(

            data,

            f,

            indent=4

        )



def export_gt():


    gt3d={

        "frame":0,

        "markers":[]

    }



    for m in MARKERS:


        p=[

            RIGIDBODY_POS.x+m["pos"][0],

            RIGIDBODY_POS.y+m["pos"][1],

            RIGIDBODY_POS.z+m["pos"][2]

        ]


        gt3d["markers"].append(

            {

            "id":m["id"],

            "position":p

            }

        )



    with open(

        OUTPUT_DIR+"/gt_3d.json",

        "w"

    ) as f:


        json.dump(

            gt3d,

            f,

            indent=4

        )



    # 2D

    gt2d={

        "frame":0,

        "cameras":[]

    }



    for c in CAMERAS:


        cam_data={

            "name":c["name"],

            "markers":[]

        }


        cam_pos=vec_to_list(
            c["pos"]
        )



        for m in gt3d["markers"]:


            pixel=world_to_camera(

                m["position"],

                cam_pos

            )


            cam_data["markers"].append(

                {

                "id":m["id"],

                "pixel":pixel

                }

            )


        gt2d["cameras"].append(
            cam_data
        )



    with open(

        OUTPUT_DIR+"/gt_2d.json",

        "w"

    ) as f:


        json.dump(

            gt2d,

            f,

            indent=4

        )



# ===============================
# Main
# ===============================


def main():

    print(
        "Mocap v0.3.1 start"
    )


    mkdir()


    clear_scene()


    create_floor()


    create_light()


    body=create_rigidbody()


    create_markers(body)


    camera_data=create_camera()



    export_camera(
        camera_data
    )


    export_gt()



    unreal.EditorLevelLibrary.save_current_level()


    print(
        "Mocap v0.3.1 finished"
    )



main()