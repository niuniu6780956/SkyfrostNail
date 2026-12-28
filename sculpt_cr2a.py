"""Local west facing cuts. All distances and slope functions use world metres."""
from west_cr2a import *
from clean_cr2 import clean as heal
from math import tanh

def ramp(x):
    x=min(1,max(0,x))
    return x*x*(3-2*x)

def bell(x,r):
    return exp(-(x/r)**2)

def upper(q,n):
    x,y,z=q
    north='05_' in n
    # Keep the crowns that support the bench drifts fixed.
    keep=ramp((75.9-z)/5.0) if north else 1-ramp((z-66)/4)*ramp((135-y)/5)
    face=ramp((x+52)/15)
    v=y-(170 if north else 139)
    height=z-(62 if north else 54)
    trace=v-.28*height
    q.x+=keep*(.95*sin(.29*trace)+.13*height)*face
    q.y+=keep*(.09*height+.75*cos(.27*trace))
    q.z+=keep*(.46*sin(.35*v+.18*x)+(.1 if north else -.22)*v)*face
    if north:
        lip=ramp((x+36)/5)*ramp((z-69)/6)
        q.z-=lip*(2.8+1.1*sin(y*.66))
        q.x-=lip*2.0
    else:
        q.z-=ramp((z-63)/6)*ramp((y-136)/5)*(1.35+1.2*sin(.62*x))
    return q

def strike(q,n):
    x,y,z=q
    t=z-.36*(y-160)+.23*(x+24)
    cross=y-.26*z
    mask=ramp((x+36)/10)*ramp((z-23)/9)
    if n.endswith('North'):mask*=1-.75*ramp((y-175)/6)*ramp((39-z)/6)
    if n.endswith('Return'):mask*=ramp((y-196)/6)
    if n.endswith('Hinge'):mask*=ramp((z-38)/4)
    groove=.32*tanh(2*sin(t*.48))-.25*bell(sin(cross*.36),.35)
    crest=.53*cos(.58*cross)+.29*sin(.41*y+.31*z)
    q.x+=mask*(groove+crest)
    q.z+=mask*(.43*sin(.51*y+.1*x)+.18*groove)
    q.y+=mask*(.28*cos(.28*z+.19*y))
    if n.endswith('North'):
        # Cut the lower blade back at the dike, leave the 08 root undisturbed.
        q.x-=1.55*bell(z-35,4)*bell(y-167,4)
    return q

def wash(q,n):
    x,y,z=q
    front=ramp((x+13)/4.7)
    run=y+.76*(z-14)
    scar=.48*bell(run-184.65,.42)+.38*bell(run-187.3,.55)
    q.x+=front*(.12*sin(3.4*run)+.24*cos(y*1.6-z*.4)-scar)
    q.z+=front*(.08*sin(2.4*y+.47*x)+.11*cos(4*run)-.52*scar)
    q.y+=front*.15*sin(x*2+y)
    return q

def carve(o,op,limit,threshold,sharp):
    src=o.data
    m=src.copy()
    m.name='WestA_'+o.name
    w=o.matrix_world.copy()
    before=tris(src)
    bm=bmesh.new()
    bm.from_mesh(m)
    bm.transform(w)
    def key(e):
        mid=(e.verts[0].co+e.verts[1].co)/2
        if op==upper and mid.x<-48:return 0
        if op==strike and mid.x<-30:return 0
        if op==wash and mid.x<-11:return 0
        return e.calc_length()
    chosen=sorted([(key(e),i,e) for i,e in enumerate(bm.edges)],reverse=True)[:limit]
    edges=[e for size,i,e in chosen if size>threshold]
    if edges:bmesh.ops.subdivide_edges(bm,edges=edges,cuts=1,use_grid_fill=True)
    bmesh.ops.triangulate(bm,faces=bm.faces[:])
    coords=[v.co.copy() for v in bm.verts]
    target=[op(q.copy(),o.name) for q in coords]
    for k in [1,.82,.64,.48,.32]:
        for v,p,q in zip(bm.verts,coords,target):v.co=p.lerp(q,k)
        bm.normal_update()
        for e in bm.edges:e.smooth=e.calc_face_angle(0)<sharp
        for f in bm.faces:f.smooth=True
        bm.to_mesh(m);m.transform(w.inverted());m.update()
        if not clean(audit_mesh_topology(m)):heal(m)
        if clean(audit_mesh_topology(m)):break
    else:
        bm.free();bpy.data.meshes.remove(m)
        print('skip',o.name)
        return
    bm.free()
    o.data=m
    print(o.name,before,tris(m),'strength',k,flush=True)

def snow(o,bank):
    # Top ring positions survive bottom reindexing. Find each one by its XY and upper Z.
    info=read('reduction')[o.name]
    n,h=info['n'],info['h']
    by_xy={}
    m=o.data
    for v in m.vertices:
        key=tuple(v.co[:2])
        if key not in by_xy or v.co.z>by_xy[key].co.z:by_xy[key]=v
    top=sorted(by_xy.values(),key=lambda v:v.index)
    assert len(top)==n*h+1
    bvh=world_bvh_and_aabb(bank)[0]
    def surface(p):
        q=bvh.ray_cast((p.x,p.y,p.z+1.4),(0,0,-1))[0]
        assert q is not None
        return q.z
    for j in range(h):
        ring=top[1+j*n:1+(j+1)*n]
        for i,v in enumerate(ring):
            p=v.co
            u=i*2*pi/n
            f=(j+1)/h
            lee=.68+.22*cos(3*u+.3)+.10*sin(5*u)
            if 'NorthLink' in o.name:
                p.z+=.033*sin(2*u+.7)*f*(1-f)+.031*lee*bell(f-.81,.14)
            elif j==h-1:
                # Feather at the rock, preserving the projected contour.
                p.z=surface(p)+.048+.018*lee
            elif j==h-2:
                p.z=surface(p)+.125+.068*lee
            else:
                p.z+=f*(.09*lee+.055*sin(.81*p.y-.34*p.x))
    m.update()
    assert clean(audit_mesh_topology(m)) and not measure_snow_rim_sawtooth(o),o.name

def refine():
    O=objs()
    for n in ('Z02B_PRIM_04_MidEscarpProw_D02','Z02B_PRIM_05_NorthTransCliff_D02'):
        carve(O[n],upper,0,3,.48)
    for n in ('South','Mid','Hinge','North'):
        carve(O['Z02C_Strike_'+n],strike,0,2.6,.57)
    carve(O['Z02C_Wash_North'],wash,108,.84,.63)
    flake=O['Z02C_Flake_02_1']
    seat=world_bvh_and_aabb(O['Z02C_Wash_North'])[0]
    x,y,z=flake.location
    point=seat.ray_cast((x,y,z+2),(0,0,-1))[0]
    if point is None:
        point=seat.find_nearest(flake.location)[0]
    print('seat flake',list(flake.location),'->',list(point))
    flake.location=point
    fault('Crown',[
        (-54,160,59,-51,161,65),(-48,158.2,55,-47,159.6,67.2),
        (-45.4,157.4,53,-44,158.2,71.3),(-41,156.3,54,-40.5,159.2,72.5),
        (-39,157.8,57,-38.8,161,71.8),(-36,157.3,56,-37.1,161.4,74.5),
        (-34,160.4,56,-35,163,75.6),(-31.5,162.2,57,-33,165,73.9),
        (-29,165.7,60,-32.4,168,75.7),(-30,172,65,-33,173,75.1)],(.62,-.86),4.2)
    fault('Bend',[
        (-27,163,37,-28,164,41),(-22.8,166,32,-23.6,166,42.5),
        (-21.8,168,31,-21.7,168,42),(-20.7,170,31.7,-20.5,171,44),
        (-21.1,172,33,-20.9,173,43.5),(-20.7,173.8,34,-20,174,45.5),
        (-20.8,175.5,36,-20.6,175.7,46),(-24.9,178.3,37,-24.8,179,47)],(1,-.15),2.5)
    terrain=world_bvh_and_aabb(O['TERRAIN_Canyon_Road_And_Basin'])[0]
    for n in ('02','13','06','18','20'):
        o=O['Z02C_Chip_'+n]
        def spall(q,name):
            x,y,z=q-o.location
            q.x+=.065*sin(4.1*y+z*2)+.09*z
            q.z+=.055*cos(6*x+3*y)-.04*abs(y)
            if n=='02':q.z-=.12+.035*y
            return q
        carve(o,spall,11,.25,.48)
    seated_chip(O['Z02C_Chip_12'],terrain)
    bpy.context.view_layer.update()
    for name,support in [('Z02C_SNOW_09','Z02C_Bed_09'),('Z02C_SNOW_01','Z02C_Bed_01'),
                         ('Z02B_SNOW_03_NorthLinkBench','Z02B_PRIM_05_NorthTransCliff_D02')]:
        snow(O[name],O[support])

def seated_chip(o,terrain):
    # Keep the seat and transform. Lay the fractured block along the local terrain gradient.
    old=o.data
    bm=bmesh.new()
    inv=o.matrix_world.inverted()
    outline=[(-.26,-.43),(-.06,-.73),(.19,-.59),(.33,-.2),(.27,.24),(.07,.76),(-.16,.60),(-.31,.02)]
    rings=[]
    for j,(s,dx,dy,h) in enumerate([(.77,0,0,-.19),(1,0,0,.042),(.86,.015,-.04,.166),(.49,-.04,-.14,.253)]):
        ring=[]
        for i,(a,b) in enumerate(outline):
            x=o.location.x+s*(a+.23*b)+dx
            y=o.location.y+s*(b-.23*a)+dy
            ground=terrain.ray_cast((x,y,40),(0,0,-1))[0]
            z=ground.z+h+.029*sin(i*1.7+j)-.065*b-.11*a
            ring.append(bm.verts.new(inv@Vector((x,y,z))))
        if rings:
            for i in range(len(outline)):
                bm.faces.new([rings[-1][i-1],rings[-1][i],ring[i],ring[i-1]])
        rings.append(ring)
    bm.faces.new(rings[0][::-1]);bm.faces.new(rings[-1])
    bmesh.ops.triangulate(bm,faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    m=bpy.data.meshes.new('WestA_GroundedChip12')
    bm.to_mesh(m);bm.free();m.update()
    for mat in old.materials:m.materials.append(mat)
    assert clean(audit_mesh_topology(m))
    o.data=m

def fault(name,profiles,axis,depth):
    # Detail the exposed part of the wall with a stepped section that closes inside the rock.
    normal=Vector((*axis,0)).normalized()
    bm=bmesh.new()
    section=[(-.84,.03),(-.57,-.02),(-.27,.1),(.075,.39),(.04,.435),
             (.09,.47),(.02,.74),(-.08,.86),(-.33,1),(-.86,.96)]
    prev=None
    for i,points in enumerate(profiles):
        foot,cap=Vector(points[:3]),Vector(points[3:])
        u=i/(len(profiles)-1)
        if name=='Crown':
            foot.z+=8*u-3
            cap.z+=5*u-4
            foot+=Vector((-1.7,1.2,0))
            cap+=Vector((-.45,1.9,0))
        else:
            foot.z+=7*u-3
            cap.z+=4*u-2
            foot+=Vector((-.68,-2,0))
            cap+=Vector((-.53,1,0))
        ring=[]
        for k,(a,b) in enumerate(section):
            t=b+.023*sin(i*1.5+2*b)+.045*cos(i*1.91)*sin(pi*b)
            dip=.048*cos(i*1.55+4*b)+.038*sin(i*.88)
            p=foot.lerp(cap,t)+normal*depth*(a+dip)
            ring.append(bm.verts.new(p))
        if prev:
            for j in range(len(ring)):bm.faces.new([prev[j-1],prev[j],ring[j],ring[j-1]])
        else:bm.faces.new(ring)
        prev=ring
    bm.faces.new(prev[::-1])
    bmesh.ops.triangulate(bm,faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    for f in bm.faces:f.smooth=True
    for e in bm.edges:e.smooth=e.calc_face_angle(0)<.77
    name='Z02C_Scarp_'+name
    m=bpy.data.meshes.new(name);bm.to_mesh(m);bm.free();m.update()
    if not clean(audit_mesh_topology(m)):heal(m)
    assert clean(audit_mesh_topology(m)),name
    m.materials.append(bpy.data.materials['MAT_3A2AR_RockClay'])
    bpy.data.collections['Z02B_CONNECTION_GEOMETRY'].objects.link(bpy.data.objects.new(name,m))
