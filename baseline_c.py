import bpy,sys,os,json
from pathlib import Path
root=Path(__file__).parent
sys.path.insert(0,str(root))
import verify_stage_3a2b1b as v
D=root/'renders/stage_3a2b1c'
D.mkdir(exist_ok=True)
v.OUT_DIR=str(D/'baseline')
import shutil
v.REPO_ROOT=os.environ.get('SKY_ARCHIVE','D:/Projects/SkyfrostNail')
os.makedirs(v.OUT_DIR,exist_ok=True)
shutil.copy(root/'renders/stage_3a2b1b/performance_baseline_breakdown.json',v.OUT_DIR)
v.main()
