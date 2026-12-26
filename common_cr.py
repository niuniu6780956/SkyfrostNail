import sys,os
sys.path.insert(0,os.path.dirname(__file__))
from link_common import *
R=root/'dragonspine_canyon_expansion_v3a2b1cr.blend'
D=root/'renders/stage_3a2b1cr'
D.mkdir(exist_ok=True)
LOD=D/'lod_r.blend'
