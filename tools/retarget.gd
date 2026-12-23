# Offline, Godot 4.4. Source clips are sampled in model space, never played on device.
extends SceneTree

const DEST="res://build/motion/keeper.tscn"
const BASE="A_MOD_BL_"
const JOBS=["warrior","mage","archer"]
var sources={}
var library: AnimationLibrary

func _initialize():
    call_deferred("bake")

func source(asset):
    var path=ProjectSettings.globalize_path("res://build/motion/source/"+asset.name+".glb")
    if FileAccess.get_sha256(path)!=asset.sha256: return false
    var doc=GLTFDocument.new()
    var state=GLTFState.new()
    if doc.append_from_file(path,state)!=OK: return false
    var node=doc.generate_scene(state)
    root.add_child(node)
    var sk=node.find_children("*","Skeleton3D",true,false)[0]
    var ap=node.find_children("*","AnimationPlayer",true,false)[0]
    ap.play(ap.get_animation_list()[0])
    sources[asset.name]=[sk,ap]
    return true

# Wick uses +X for the weapon hand. Both Synty skeletons have right at -X.
func point(sk,bone):
    var i=sk.find_bone(bone)
    assert(i>=0,bone)
    return (sk.global_transform*sk.get_bone_global_pose(i).origin)*Vector3(-1,1,1)

func sample(name,frame):
    var sk=sources[name][0]
    sources[name][1].seek(frame/30.0,true)
    var p=[]
    var names=["pelvis","head","upperarm_r","upperarm_l","hand_r","hand_l","thigh_r","thigh_l","foot_r","foot_l"]
    if not name.begins_with(BASE):
        names=["Hips_jnt","Head_jnt","UpperArm_Right_jnt","UpperArm_Left_jnt","Hand_Right_jnt","Hand_Left_jnt",
            "UpperLeg_Right_jnt","UpperLeg_Left_jnt","Foot_Right_jnt","Foot_Left_jnt"]
    for bone in names: p.append(point(sk,bone))
    return p

func aim(rest,target,limit):
    var q=Quaternion(rest.normalized(),target.normalized())
    return Quaternion.IDENTITY.slerp(q,minf(1.0,limit/maxf(0.001,q.get_angle())))

func pose(p,kind,t,base_height):
    var idle=kind=="idle"
    var running=kind in ["walk","dash"]
    var dash=kind=="dash"
    var chest=(p[2]+p[3])*0.5
    var side=(p[2]-p[3]).normalized()
    var up=(chest-p[0]).normalized()
    var spine=Basis(side,up,side.cross(up)).orthonormalized().get_rotation_quaternion()
    var blend=sin(PI*t) if dash else 1.0
    if not running and not idle: blend=1.0-smoothstep(0.58,1.0,t)
    var y=0.0
    if idle:
        # The source breath is subpixel at 320x240. Amplify shoulder travel.
        y=(chest.y-p[0].y-base_height)*2.1+0.003
    if running:
        y=(p[0].y-(0.78 if dash else 0.85))*0.46
        if dash: spine=Quaternion(Vector3.RIGHT,0.23)*spine
    var q={"Spine":spine,"Head":Quaternion.IDENTITY.slerp(spine.inverse(),0.62)}
    for i in 2:
        var sign_x=1-2*i
        var suffix="R" if i==0 else "L"
        var arm=p[4+i]-p[2+i]
        var leg=p[8+i]-p[6+i]
        if running:
            # Collapse elbows and knees. Remove the common rearward bias of both feet.
            leg.z=(p[8+i].z-p[9-i].z)*1.35
            arm.z=(p[4+i].z-p[5-i].z)*0.85+0.08
        if idle:
            leg.z*=0.55
            arm.z+=0.12
        var rest=Vector3(sign_x*16,-40,8)
        q["Arm"+suffix]=aim(rest,spine.inverse()*arm,2.35)
        q["Leg"+suffix]=aim(Vector3.DOWN,leg,0.84 if dash else 0.58)
    for bone in q:
        q[bone]=Quaternion.IDENTITY.slerp(q[bone],blend).normalized()
    # Weapon meshes grow along +Y. Counter-rotate the wrist before aiming the tip.
    var tip=Vector3.UP
    if kind=="slash":
        tip=Vector3(1.05-t*4.7,0.12,1.0)
    elif kind=="cast":
        tip=Vector3(0.14,0.38,1.0)
    elif kind=="heavy":
        tip=Vector3(0.3-t,1.0-1.35*smoothstep(0.35,0.57,t),smoothstep(0.22,0.53,t))
    elif running:
        tip=Vector3(0.2,1.0,-0.45 if dash else -0.18)
    var wrist=(q.Spine*q.ArmR).inverse()*Quaternion(Vector3.UP,tip.normalized())
    q.Hand=Quaternion.IDENTITY.slerp(wrist,blend if not running else 0.74).normalized()
    q.Root=Vector3.UP*clampf(y*blend,-0.008,0.045)
    return q

func replace_clip(title,name,kind,frames):
    var anim=Animation.new()
    var ticks=frames.size()-1
    anim.length=ticks/20.0
    anim.step=0.05
    var loop=kind in ["idle","walk"]
    if loop: anim.loop_mode=Animation.LOOP_LINEAR
    var tracks={}
    var start=sample(name,frames[0])
    var height=(start[2].y+start[3].y)*0.5-start[0].y
    for i in ticks+1:
        var f=frames[0] if loop and i==ticks else frames[i]
        var values=pose(sample(name,f),kind,float(i)/ticks,height)
        for bone in values:
            if not tracks.has(bone):
                tracks[bone]=anim.add_track(Animation.TYPE_POSITION_3D if bone=="Root" else Animation.TYPE_ROTATION_3D)
                anim.track_set_path(tracks[bone],"Rig:"+bone)
            if bone=="Root":
                anim.position_track_insert_key(tracks[bone],i/20.0,values[bone])
            else:
                anim.rotation_track_insert_key(tracks[bone],i/20.0,values[bone])
    assert(library.has_animation(title))
    library.remove_animation(title)
    library.add_animation(title,anim)

func cycle(first,last,ticks):
    var frames=[]
    for i in ticks+1: frames.append(lerpf(first,last,float(i)/ticks))
    return frames

func bake():
    for asset in JSON.parse_string(FileAccess.get_file_as_string("res://rigs/motion.json")):
        if not source(asset):
            printerr("Missing or changed GLB for ",asset.name)
            quit(1)
            return
    var keeper=load("res://rigs/keeper.tscn").instantiate()
    library=keeper.get_node("AnimationPlayer").get_animation_library("")
    for job in JOBS:
        var variant="Femn" if job=="archer" else "Masc"
        replace_clip(job+"_idle",BASE+"Idle_Standing_"+variant,"idle",cycle(2,55,32))
        replace_clip(job+"_walk",BASE+"Run_F_"+variant,"walk",cycle(2,23,12))
        replace_clip(job+"_dash",BASE+"Sprint_F_"+variant,"dash",cycle(2,11,6))
    # 30 Hz take indices. Time the first visible tick to match immediate damage.
    replace_clip("warrior_attack","Animations_Melee","slash",[826,828,830,833,837,841,846])
    replace_clip("warrior_skill","Animations_Melee","heavy",[858,861,864,867,870,872,874,876,879,883,887,891])
    replace_clip("mage_attack","Animations_Static","cast",[1084,1088,1090,1093,1096,1100,1106])
    var scene=PackedScene.new()
    var ok=scene.pack(keeper)==OK and ResourceSaver.save(scene,DEST)==OK
    keeper.free()
    quit(0 if ok else 1)
