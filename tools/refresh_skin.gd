# Rebind changed body geometry while retaining the existing skeleton, sockets,
# animation library and model transforms.
extends "res://tools/create_rig.gd"

func _initialize():
    keeper.free()
    skeleton.free()
    keeper=load("res://rigs/keeper.tscn").instantiate()
    skeleton=keeper.get_node("Rig")
    for id in [0,46,47,1,2,3,4,5,6,7,8,9,64,65,66,67,68,69,70]:
        var old=keeper.get_node_or_null("Rig/Model%d"%id)
        if not old:
            skin_mesh(id,skeleton.get_node("Model0").skin)
            continue
        bind_mesh(old,id)
    var packed=PackedScene.new()
    var ok=packed.pack(keeper)==OK and ResourceSaver.save(packed,"res://build/keeper.tscn")==OK
    keeper.free()
    quit(0 if ok else 1)
