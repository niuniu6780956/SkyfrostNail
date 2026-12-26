from pathlib import Path
import json,hashlib,collections
root=Path(__file__).parent
p=root/'renders/stage_3a2b1cr'
def read(f):return json.loads((p/(f+'.json')).read_text())
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
C=root/'dragonspine_canyon_expansion_v3a2b1c.blend'
R=root/'dragonspine_canyon_expansion_v3a2b1cr.blend'
assert sha(C)=='27d38257484c94c21f74ef0171e066f3363bead42db6ef20c4986b350225e529'
assert sha(root/'verify_snow_physics.py')=='0c9fcad69f2143687faa794335bdfb2489c6feb1a3c3a2ff666de225d94f13cd'
snap=read('compare');base=snap['baseline'];after=snap['final']
assert not set(base)-set(after)
for n,item in base.items():
 assert item[0]==after[n][0] and item[2:]==after[n][2:],n
assert all(n.startswith(('Z02C_Bed_','Z02C_SNOW_')) or n in read('lod') for n in snap['changed'])
for f in p.glob('*_audit.json'):
 assert json.loads(f.read_text())['blend_sha256']==sha(R),f
assert read('frozen_asset_integrity_audit')['overall_frozen_integrity']
assert not read('support')['unanchored']
assert read('snow_physics_audit')['summary']['overall']=='PASS'
assert not read('geology_connection_audit')['summary']['floating_rocks']
assert read('road_clearance_audit')['status']=='PASS'
assert read('region_transition_audit')['status']=='PASS'
assert read('geology_topology_audit')['all_z02b_and_lod_topology_clean']
assert read('counts')['B1C-R']['full_snow_instances']<=1500000
topo=read('all_meshes')
exceptions={k:v for k,v in topo.items() if not v['is_closed_manifold'] or v['illegal_intra_mesh_self_intersections'] or v['inconsistent_normal_edges'] or v['degenerate_faces']}
assert set(exceptions)=={'R1_CONN_01_Collar_SouthWall','R1_CONN_03_Collar_NorthWall','TERRAIN_Canyon_Road_And_Basin'}
summary=dict(baseline=sha(C),final=sha(R),inherited_transforms_and_visibility_unchanged=len(base),cameras_unchanged=sum(v[-1] is not None for v in base.values()),lod_changed=sum(q[1]!=q[3] for q in read('lod').values()),extra_meshes=sorted(set(after)-set(base)),historical_topology_exceptions=exceptions)
summary['shelf_snow']={}
for version,d in [('B1C',p.parent/'stage_3a2b1c'),('B1C-R',p)]:
 snow=json.loads((d/'snow_physics_audit.json').read_text())['per_mesh']
 banks=[v for k,v in snow.items() if k.startswith('Z02C_SNOW_')]
 summary['shelf_snow'][version]=dict(count=len(banks),bottom_area_m2=round(sum(v['total_bottom_area_m2'] for v in banks),2))
(p/'recheck.json').write_text(json.dumps(summary,indent=2))
print(summary['cameras_unchanged'],summary['lod_changed'],summary['shelf_snow'])
