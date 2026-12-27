import sys,os,shutil
sys.path.insert(0,os.path.dirname(__file__))
from common_cr2 import *
import verify_stage_3a2b1b as v
if 'lod' in sys.argv:
 F=L
 D=D/'lod'
 D.mkdir(exist_ok=True)
v.B1B_BLEND=str(F)
v.OUT_DIR=str(D)
v.REPO_ROOT=os.environ.get('SKY_ARCHIVE','D:/Projects/SkyfrostNail')
shutil.copy(root/'renders/stage_3a2b1b/performance_baseline_breakdown.json',D)
v.main()
# Keep all legacy measurements, replace the historical stage label on C results only.
for file in D.glob('*_audit.json'):
 data=json.loads(file.read_text())
 if data.get('blend_sha256')!=v.sha256_file(str(F)):continue
 if 'b1b0_lod1_optimization' in data:
  data.pop('b1b0_lod1_optimization')
  data['current_breakdown']=count() if 'lod' in sys.argv else read('counts')
 data['stage']='3A.2B.1C-R2'
 data['audit_source']='verify_stage_3a2b1b.py (B1B field names retained for compatibility)'
 if 'after_b1b_final' in data:data['after_b1cr2_final']=data.pop('after_b1b_final')
 file.write_text(json.dumps(data,indent=2))
