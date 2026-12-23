extends SceneTree

func _initialize():
    run.call_deferred()

func run():
    var shown=0
    for path in DirAccess.get_files_at("res://levels"):
        if not path.ends_with(".tscn"): continue
        var stage=load("res://levels/"+path).instantiate()
        root.add_child(stage)
        var authored=stage.get_child_count()
        stage.preview()
        var id=stage.stage_id
        var data=stage.runtime_view
        if not data or not stage.has_node("_Backdrop/Scenery") or stage.get_child_count()!=authored:
            push_error("Missing or exported preview "+path)
            quit(1)
            return
        if id==80:
            var marker=stage.get_node("Quay")
            var original=data.floor_texture.get_image().get_data()
            marker.position.x+=1
            data.refresh(stage)
            if original==data.floor_texture.get_image().get_data():
                push_error("Moving the floor did not change the preview")
                quit(1)
                return
            marker.position.x-=1
            data.refresh(stage)
            assert(original==data.floor_texture.get_image().get_data())
        if id in [1,16,31,46,61,80]:
            for m in stage.get_children(): m.rebuild()
            var camera=Camera3D.new()
            camera.fov=rad_to_deg(2.0*atan(120.0/320.0))
            camera.cull_mask=1
            stage.add_child(camera)
            camera.position=data.focus+Vector3(0,12,16)
            camera.look_at(data.focus)
            camera.current=true
            await RenderingServer.frame_post_draw
            await RenderingServer.frame_post_draw
            root.get_texture().get_image().save_png("res://build/editor-%d.png"%id)
            data.frame.save_png("res://build/runtime-%d.png"%id)
        stage.free()
        shown+=1
    print("Verified ",shown," editable previews")
    quit(0 if shown==78 else 1)
