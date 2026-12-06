"""
5-Case Regression Test Suite for `verify_snow_physics.py`
Tests:
  1. Normal contact (正常贴合) -> PASS
  2. Local lift (局部翘起, 90% embedded + 10% corner lifted +0.45m) -> FAIL (local floating only!)
  3. Whole floating (完全悬空, +1.2m above rock) -> FAIL (whole + local floating!)
  4. Overhead rock interference (上方岩石干扰, floating +1.0m with giant rock directly above) -> FAIL!
  5. No valid bottom faces (无有效底面, upward-only open sheet) -> FAIL (NO_VALID_BOTTOM_SAMPLES!)

Run via:
  blender --background --python D:\\Projects\\SkyfrostNail\\test_verify_snow_physics.py
"""
import os
import sys
import json
import bpy
import bmesh
from mathutils import Matrix, Vector

ROOT = r"D:\Projects\SkyfrostNail"
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import verify_snow_physics as vsp

TEST_REPORT_OUT = os.path.join(ROOT, "renders", "stage_1_6d1", "snow_physics_regression_tests.json")


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_box(name, center, size_xyz):
    bm = bmesh.new()
    m = Matrix.Translation(center) @ Matrix.Diagonal((*size_xyz, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def make_local_lift_snow(name):
    """
    10x10m snow slab (grid 5x5) sitting on rock top at Z=0.0:
      - 90% of bottom verts embedded at Z=-0.25m (inside rock Z=[-4..0])
      - Corner region (x >= 2.5, y >= 2.5) lifted to bottom Z=+0.45m (clear local lift!)
    """
    bm = bmesh.new()
    xs = [-5.0, -2.5, 0.0, 2.5, 5.0]
    ys = [-5.0, -2.5, 0.0, 2.5, 5.0]
    top_g, bot_g = [], []
    for y in ys:
        tr, br = [], []
        for x in xs:
            lifted = (x >= 2.4 and y >= 2.4)
            bz = 0.45 if lifted else -0.25
            tz = bz + 0.35
            tr.append(bm.verts.new((x, y, tz)))
            br.append(bm.verts.new((x, y, bz)))
        top_g.append(tr)
        bot_g.append(br)
    n = len(xs)
    for i in range(n - 1):
        for j in range(n - 1):
            bm.faces.new((top_g[i][j], top_g[i][j + 1], top_g[i + 1][j + 1], top_g[i + 1][j]))
            bm.faces.new((bot_g[i][j], bot_g[i + 1][j], bot_g[i + 1][j + 1], bot_g[i][j + 1]))
    for i in range(n - 1):
        bm.faces.new((top_g[i][0], bot_g[i][0], bot_g[i + 1][0], top_g[i + 1][0]))
        bm.faces.new((top_g[i][-1], top_g[i + 1][-1], bot_g[i + 1][-1], bot_g[i][-1]))
        bm.faces.new((top_g[0][i], top_g[0][i + 1], bot_g[0][i + 1], bot_g[0][i]))
        bm.faces.new((top_g[-1][i], bot_g[-1][i], bot_g[-1][i + 1], top_g[-1][i + 1]))
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def make_upward_sheet(name):
    """Open single-sided sheet facing strictly +Z (zero downward bottom faces)."""
    bm = bmesh.new()
    v0 = bm.verts.new((-2, -2, 0.2))
    v1 = bm.verts.new((2, -2, 0.2))
    v2 = bm.verts.new((2, 2, 0.2))
    v3 = bm.verts.new((-2, 2, 0.2))
    bm.faces.new((v0, v1, v2, v3))
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def run_tests():
    results = {}
    all_ok = True

    # ---- TEST 1: Normal Contact ----
    clear_scene()
    rock = make_box("TEST_Rock_Base", (0, 0, -2.0), (12.0, 12.0, 4.0))  # Z in [-4, 0]
    snow = make_box("TEST_01_NormalContact", (0, 0, 0.10), (6.0, 6.0, 0.60))  # Z in [-0.20, +0.40]
    sup = [("TEST_Rock_Base", *vsp.build_world_bvh(rock), False)]
    r1 = vsp.verify_snow_object(snow, sup)
    ok1 = (
        r1["status"] == "PASS"
        and not r1["is_whole_floating"]
        and not r1["has_local_floating"]
        and r1["max_hover_gap_m"] == 0.0
        and r1["contiguous_floating_region_count"] == 0
    )
    results["test_01_normal_contact"] = {"passed_assertion": ok1, "result": r1}
    all_ok &= ok1

    # ---- TEST 2: Local Lift (90% embedded, 1 corner lifted +0.45m) ----
    clear_scene()
    rock = make_box("TEST_Rock_Base", (0, 0, -2.0), (14.0, 14.0, 4.0))  # Z in [-4, 0]
    snow = make_local_lift_snow("TEST_02_LocalLift")
    sup = [("TEST_Rock_Base", *vsp.build_world_bvh(rock), False)]
    r2 = vsp.verify_snow_object(snow, sup)
    ok2 = (
        r2["status"] == "FAIL"
        and not r2["is_whole_floating"]
        and r2["has_local_floating"]
        and r2["max_hover_gap_m"] >= 0.30
        and r2["contiguous_floating_region_count"] >= 1
        and r2["floating_area_ratio"] < 0.50
    )
    results["test_02_local_lift"] = {"passed_assertion": ok2, "result": r2}
    all_ok &= ok2

    # ---- TEST 3: Whole Floating (+1.2m above rock) ----
    clear_scene()
    rock = make_box("TEST_Rock_Base", (0, 0, -2.0), (12.0, 12.0, 4.0))  # Z in [-4, 0]
    snow = make_box("TEST_03_WholeFloating", (0, 0, 1.50), (4.0, 4.0, 0.60))  # Z in [+1.20, +1.80]
    sup = [("TEST_Rock_Base", *vsp.build_world_bvh(rock), False)]
    r3 = vsp.verify_snow_object(snow, sup)
    ok3 = (
        r3["status"] == "FAIL"
        and r3["is_whole_floating"]
        and r3["has_local_floating"]
        and abs(r3["max_hover_gap_m"] - 1.20) < 0.05
        and r3["floating_area_ratio"] >= 0.99
    )
    results["test_03_whole_floating"] = {"passed_assertion": ok3, "result": r3}
    all_ok &= ok3

    # ---- TEST 4: Overhead Rock Interference (floating +1.0m above ground WITH giant rock directly above!) ----
    clear_scene()
    rock_bot = make_box("TEST_Rock_Base", (0, 0, -2.0), (12.0, 12.0, 4.0))       # Z in [-4, 0]
    rock_top = make_box("TEST_Rock_Overhang", (0, 0, 3.5), (12.0, 12.0, 2.0))    # Z in [+2.5, +4.5] directly ABOVE snow!
    snow = make_box("TEST_04_OverheadInterference", (0, 0, 1.30), (4.0, 4.0, 0.60))  # Z in [+1.0, +1.6]
    sup = [
        ("TEST_Rock_Base", *vsp.build_world_bvh(rock_bot), False),
        ("TEST_Rock_Overhang", *vsp.build_world_bvh(rock_top), False),
    ]
    r4 = vsp.verify_snow_object(snow, sup)
    ok4 = (
        r4["status"] == "FAIL"
        and r4["is_whole_floating"]
        and r4["has_local_floating"]
        and abs(r4["max_hover_gap_m"] - 1.00) < 0.05
    )
    results["test_04_overhead_rock_interference"] = {"passed_assertion": ok4, "result": r4}
    all_ok &= ok4

    # ---- TEST 5: No Valid Bottom Faces (upward-only open sheet) ----
    clear_scene()
    rock = make_box("TEST_Rock_Base", (0, 0, -2.0), (12.0, 12.0, 4.0))
    snow = make_upward_sheet("TEST_05_NoValidBottomFaces")
    sup = [("TEST_Rock_Base", *vsp.build_world_bvh(rock), False)]
    r5 = vsp.verify_snow_object(snow, sup)
    ok5 = (
        r5["status"] == "FAIL"
        and "NO_VALID_BOTTOM_SAMPLES" in r5["failure_reasons"]
        and r5["bottom_face_count"] == 0
    )
    results["test_05_no_valid_bottom_faces"] = {"passed_assertion": ok5, "result": r5}
    all_ok &= ok5

    payload = {"all_regression_tests_passed": all_ok, "tests": results}
    os.makedirs(os.path.dirname(TEST_REPORT_OUT), exist_ok=True)
    with open(TEST_REPORT_OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print("=== REGRESSION TEST SUMMARY ===")
    for k, v in results.items():
        r = v["result"]
        print(
            f"  {k}: ASSERT={'PASS' if v['passed_assertion'] else 'FAIL'} "
            f"(status={r['status']}, reasons={r['failure_reasons']}, whole={r['is_whole_floating']}, "
            f"local={r['has_local_floating']}, maxGap={r['max_hover_gap_m']}, floatArea={r['floating_area_ratio']}, "
            f"regions={r['contiguous_floating_region_count']})"
        )
    print("ALL_PASSED:", all_ok)
    print("SAVED_TESTS:", TEST_REPORT_OUT)
    if not all_ok:
        sys.exit(1)


if __name__ == "__main__":
    run_tests()
