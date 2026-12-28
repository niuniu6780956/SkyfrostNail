"""Run after inspect_cr2 and both original detector passes, with Python 3."""
from pathlib import Path
import hashlib, json

root = Path(__file__).resolve().parent
p = root/'renders/stage_3a2b1cr2a'
def read(name, folder=p):
    return json.loads((folder/(name+'.json')).read_text(encoding='utf8'))
def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()

c = read('counts')
paths = dict(R1=root/'dragonspine_canyon_expansion_v3a2b1cr2.blend',
             LOD=p/'optimized.blend', R2=root/'dragonspine_canyon_expansion_v3a2b1cr2a.blend')
assert c['R1']['sha256']=='554871bfe6e0c431504915e76c392dc02b37788ec5e4a3517a02afe75edc35f0'
snow = sha(root/'verify_snow_physics.py')
assert snow=='0c9fcad69f2143687faa794335bdfb2489c6feb1a3c3a2ff666de225d94f13cd'
for stage, f in paths.items():
    assert c[stage]['sha256']==sha(f) and c[stage]['file_bytes']==f.stat().st_size
    assert c[stage]['full_snow_instances']==c[stage]['scene']<=1500000
    if stage=='R1': continue
    d=p if stage=='R2' else p/'lod'
    for audit in d.glob('*_audit.json'):
        assert read(audit.stem,d)['blend_sha256']==c[stage]['sha256'],audit
    a=read('frozen_asset_integrity_audit',d)
    assert a['overall_frozen_integrity'] and len(a['protected_files_sha256'])==11
    assert a['strict_frozen_objects_225_unchanged'] and a['shared_rock_source_meshes_8_unchanged']
    assert a['protected_files_11_all_unchanged'] and a['missing_dependency_count']==0
    s=read('snow_physics_audit',d)['summary']
    assert s['overall']=='PASS' and s['passed_count']==s['total_snow_meshes']==25
    assert s['verify_snow_physics_sha256']==snow
    assert not read('geology_connection_audit',d)['summary']['floating_rocks']
    assert read('geology_topology_audit',d)['all_z02b_and_lod_topology_clean']
    road=read('road_clearance_audit',d)
    assert road['status']=='PASS' and road['sample_count']==41 and road['min_west_edge_clearance_m']>=8.89
    assert read('region_transition_audit',d)['status']=='PASS'
snap=read('compare')
before,after=snap['baseline'],snap['final']
assert not set(before)-set(after)
lod=read('reduction')
moved=[]
cameras=[]
for n,v in before.items():
    assert v[2:]==after[n][2:],n
    if v[0]!=after[n][0]:
        assert n=='Z02C_Flake_02_1',n
        moved.append(n)
    if v[1]!=after[n][1]:
        assert n in lod or n.startswith(('Z02C_Strike_','Z02C_Chip_','Z02B_PRIM_04_','Z02B_PRIM_05_','Z02C_Wash_North')),n
    if v[-1] is not None:
        assert v==after[n],n
        cameras.append(n)
assert len(cameras)==98
assert not read('support')['unanchored']
topo=read('all_meshes')
bad={k:v for k,v in topo.items() if not v['is_closed_manifold'] or v['illegal_intra_mesh_self_intersections'] or v['inconsistent_normal_edges'] or v['degenerate_faces']}
assert set(bad)=={'R1_CONN_01_Collar_SouthWall','R1_CONN_03_Collar_NorthWall','TERRAIN_Canyon_Road_And_Basin'}
assert not set(bad).intersection(read('inventory')[n]['mesh'] for n in set(after)-set(before) | set(snap['changed']) if n in read('inventory'))
summary=dict(blend_sha256=c['R2']['sha256'],detector_sha256=snow,visibility_unchanged=len(before),
             moved_only_nonfrozen_clasts=moved,cameras_unchanged=sorted(cameras),
             added=sorted(set(after)-set(before)),active_meshes_tested=len(topo),historical_exceptions=bad)
assert c['R2']['scene']<=1275000
assert set(summary['added'])=={'Z02C_Scarp_Bend','Z02C_Scarp_Crown'}
assert len(moved)==1 and read('support')['contacts'][moved[0]]['Z02C_Wash_North']>0
assert read('toe_contact')['sha256']==sha(paths['R2'])
assert read('toe_contact')['objects']['Z02C_Chip_12']['support']['TERRAIN_Canyon_Road_And_Basin']['pairs']>0
assert read('support')['min_vertex_gap_to_west_road'][0]>=read('support',p.parent/'stage_3a2b1cr2')['min_vertex_gap_to_west_road'][0]-.00001
assert all(read('inventory')[n]['collection']==v['collection'] for n,v in read('inventory',p.parent/'stage_3a2b1cr2').items())
summary['snow_contact']={}
for stage,d in [('R1',p.parent/'stage_3a2b1cr2'),('LOD',p/'lod'),('R2',p)]:
    banks=read('snow_physics_audit',d)['per_mesh']
    summary['snow_contact'][stage]={k:round(v['total_bottom_area_m2'],3) for k,v in banks.items() if k.startswith(('Z02C_SNOW','Z02B_SNOW'))}
(p/'recheck.json').write_text(json.dumps(summary,indent=2))
print('Checked',len(before),'inherited objects,',len(cameras),'cameras,',len(topo),'active meshes,',len(moved),'moved clasts')
print(summary['added'])
