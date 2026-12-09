"""
Stage 3A Independent Snow Physics Verification Wrapper
Imports and executes the EXACT UNMODIFIED `verify_snow_physics.verify_snow_object()`
engine on the 5 new Stage 3A sculpted-rock snow meshes without altering verify_snow_physics.py!
"""
import os
import sys
import json
import bpy

ROOT = r"D:\Projects\SkyfrostNail"
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import verify_snow_physics as vsp

OUT_JSON = os.path.join(ROOT, "renders", "stage_3a", "snow_physics_audit_v3a.json")

V3A_SUPPORT_MAP = {
    "SNOW_V3A_LeftCliff_Ledges":  ["HERO_V3A_LeftCliff_Massif", "HERO_V3A_ValleyFloor"],
    "SNOW_V3A_RightCliff_Ledges": ["HERO_V3A_RightCliff_Buttress", "HERO_V3A_ValleyFloor"],
    "SNOW_V3A_FarRidge_L1":       ["HERO_V3A_FarRidge_L1"],
    "SNOW_V3A_FarRidge_L2":       ["HERO_V3A_FarRidge_L2"],
    "SNOW_V3A_FarRidge_L3":       ["HERO_V3A_FarRidge_L3_Summit"],
}

def main():
    bvh_cache = {}
    for s_list in V3A_SUPPORT_MAP.values():
        for s_name in s_list:
            if s_name not in bvh_cache:
                sobj = bpy.data.objects.get(s_name)
                if sobj and sobj.type == 'MESH':
                    bvh, aabb = vsp.build_world_bvh(sobj)
                    is_open = (s_name == "HERO_V3A_ValleyFloor")
                    bvh_cache[s_name] = (s_name, bvh, aabb, is_open)

    summary = {
        "engine": "unmodified verify_snow_physics.verify_snow_object",
        "blend_file": os.path.basename(bpy.data.filepath),
        "total_snow_meshes": 0,
        "passed_count": 0,
        "failed_count": 0,
        "max_hover_gap_scene_m": 0.0,
        "total_floating_regions": 0,
        "failed_mesh_names": [],
    }
    results = {}
    for snow_name, sup_names in V3A_SUPPORT_MAP.items():
        sobj = bpy.data.objects.get(snow_name)
        if sobj is None:
            continue
        summary["total_snow_meshes"] += 1
        sup_entries = [bvh_cache[n] for n in sup_names if n in bvh_cache]
        res = vsp.verify_snow_object(sobj, sup_entries)
        results[snow_name] = res
        if res["status"] == "PASS":
            summary["passed_count"] += 1
        else:
            summary["failed_count"] += 1
            summary["failed_mesh_names"].append(snow_name)
        if res["max_hover_gap_m"] is not None and res["max_hover_gap_m"] > summary["max_hover_gap_scene_m"]:
            summary["max_hover_gap_scene_m"] = res["max_hover_gap_m"]
        summary["total_floating_regions"] += res["contiguous_floating_region_count"]
        print(f"  {snow_name}: {res['status']} reasons={res['failure_reasons']} samples={res['total_sample_count']} maxGap={res['max_hover_gap_m']}m floatArea={res['floating_area_ratio']*100:.1f}% regions={res['contiguous_floating_region_count']}")

    payload = {"summary": summary, "per_mesh": results}
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    print("=== V3A SNOW PHYSICS SUMMARY ===")
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()
