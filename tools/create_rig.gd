# Offline authoring seed. Never run over user-edited animation files.
extends SceneTree
const NAMES=["Root","Spine","LegR","LegL","ArmR","ArmL","Hand","Shield","String","Head"]
const PARENT=[-1,0,0,0,1,1,4,5,4,1]
const JOINTS=[Vector3.ZERO,Vector3(0,55,0),Vector3(14,49,0),Vector3(-14,49,0),
    Vector3(27,78,0),Vector3(-27,78,0),Vector3(43,38,8),Vector3(-43,38,8),Vector3(26,55,22),Vector3(0,92,0)]
const TYPES=["idle","walk","attack","skill","hit","die","dash"]
const DURATIONS=[32,12,6,11,8,14,6]
const SETS=["warrior","mage","archer"]
var keeper=Node3D.new()
var skeleton=Skeleton3D.new()

func attach(node,parent,title):
    node.name=title
    parent.add_child(node)
    node.owner=keeper

# Blend at the waist, shoulders and neck of the existing Q7 models.
func weights(v):
    var p=v*128
    var side=0 if p.x>0 else 1
    if p.y<54 and abs(p.x)<29:
        return [2+side,1,clampf((54-p.y)/15,0,1)]
    if p.y<87 and abs(p.x)>22:
        return [4+side,1,clampf((abs(p.x)-22)/10,0,1)]
    if p.y>85: return [9,1,clampf((p.y-85)/12,0,1)]
    return [1,0,1.0]

func bind_mesh(n,id):
    var original=load("res://models/m%d.res"%id)
    var arrays=original.surface_get_arrays(0)
    var bones=PackedInt32Array()
    var values=PackedFloat32Array()
    for p in arrays[Mesh.ARRAY_VERTEX]:
        var w=weights(p)
        bones.append_array(PackedInt32Array([w[0],w[1],0,0]))
        values.append_array(PackedFloat32Array([w[2],1.0-w[2],0,0]))
    arrays[Mesh.ARRAY_BONES]=bones
    arrays[Mesh.ARRAY_WEIGHTS]=values
    n.mesh=ArrayMesh.new()
    n.mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
    n.mesh.surface_set_material(0,original.surface_get_material(0))

func skin_mesh(id,skin):
    var n=MeshInstance3D.new()
    attach(n,skeleton,"Model%d"%id)
    bind_mesh(n,id)
    n.skeleton=NodePath("..")
    n.skin=skin
    n.visible=id==0

func pose(kind,job,t):
    var s=sin(TAU*t)
    var lift=sin(PI*t)
    var a=1.0-t
    var r={}
    var y=0.0
    match kind:
        "idle":
            r[1]=Vector3(0.045*s,0.06*s,0)
            r[9]=Vector3(-0.05*s,0,0)
            y=1.4*s
        "walk":
            r[2]=Vector3(0.54*s,0,0)
            r[3]=-r[2]
            r[4]=Vector3(-0.46*s,0,0)
            r[5]=-r[4]
            r[1]=Vector3(0.12,0.24*s,0)
            y=4*abs(s)
        "attack":
            # Native damage resolves at the first tick. Start at contact.
            r[1]=Vector3(0.23*a,[0.82,-0.35,0.47][job]*a,0)
            r[4]=Vector3([-1.28,-1.75,-1.42][job]*a,0,0.36*a)
            r[5]=Vector3((-1.5 if job==2 else 0.46)*a,0,-0.25*a)
            r[6]=Vector3(0.0,-1.25*a,0)
        "skill":
            r[1]=Vector3(-0.35*lift,[1.4,0.45,-0.9][job]*s,0)
            r[4]=Vector3(-2.5*lift,0,0.8*lift)
            r[5]=Vector3(-2.2*lift,0,-0.8*lift)
            y=(13 if job==1 else 6)*lift
        "hit":
            r[1]=Vector3(-0.55*a,0,-0.29*a)
            r[9]=Vector3(-0.2*a,0,0)
        "die":
            r[0]=Vector3(-1.54*t,0,0)
            r[4]=Vector3(0,0,0.65*t)
            r[5]=-r[4]
            y=24*t
        "dash":
            r[1]=Vector3(0.8*lift,0,0)
            r[2]=Vector3(0.92*lift,0,0)
            r[3]=-r[2]
            y=9*lift
    return [r,y]

func clip(kind,job,ticks):
    var anim=Animation.new()
    anim.length=ticks/20.0
    anim.step=0.05
    if kind in ["idle","walk"]: anim.loop_mode=Animation.LOOP_LINEAR
    var tracks={}
    var pos=anim.add_track(Animation.TYPE_POSITION_3D)
    anim.track_set_path(pos,"Rig:Root")
    for i in ticks+1:
        var sample=pose(kind,job,float(i)/ticks)
        anim.position_track_insert_key(pos,i/20.0,Vector3.UP*sample[1]/128)
        for bone in sample[0]:
            if not tracks.has(bone):
                tracks[bone]=anim.add_track(Animation.TYPE_ROTATION_3D)
                anim.track_set_path(tracks[bone],"Rig:"+NAMES[bone])
            anim.rotation_track_insert_key(tracks[bone],i/20.0,Quaternion.from_euler(sample[0][bone]))
    return anim

func _initialize():
    var path="res://rigs/keeper.tscn"
    if FileAccess.file_exists(path):
        printerr("Refusing to overwrite "+path)
        quit(1)
        return
    keeper.name="Keeper"
    attach(skeleton,keeper,"Rig")
    for i in NAMES.size():
        skeleton.add_bone(NAMES[i])
        skeleton.set_bone_parent(i,PARENT[i])
        var origin=JOINTS[i]-(JOINTS[PARENT[i]] if i else Vector3.ZERO)
        skeleton.set_bone_rest(i,Transform3D(Basis.IDENTITY,origin/128))
    skeleton.reset_bone_poses()
    var skin=skeleton.create_skin_from_rest_transforms()
    for id in [0,46,47,1,2,3,4,5,6,7,8,9,64,65,66,67,68,69,70]: skin_mesh(id,skin)
    var player=AnimationPlayer.new()
    attach(player,keeper,"AnimationPlayer")
    var lib=AnimationLibrary.new()
    for j in SETS.size():
        for k in TYPES.size(): lib.add_animation(SETS[j]+"_"+TYPES[k],clip(TYPES[k],j,DURATIONS[k]))
    player.add_animation_library("",lib)
    var scene=PackedScene.new()
    var ok=scene.pack(keeper)==OK and ResourceSaver.save(scene,path)==OK
    keeper.free()
    quit(0 if ok else 1)
