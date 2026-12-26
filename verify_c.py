import sys,os,shutil
sys.path.insert(0,os.path.dirname(__file__))
from link_common import *
import verify_stage_3a2b1b as v
v.B1B_BLEND=str(C)
v.OUT_DIR=str(D)
v.REPO_ROOT=os.environ.get('SKY_ARCHIVE','D:/Projects/SkyfrostNail')
shutil.copy(D/'baseline/performance_baseline_breakdown.json',D)
v.main()
# Keep all legacy measurements, replace the historical stage label on C results only.
for file in D.glob('*_audit.json'):
 data=json.loads(file.read_text())
 if data.get('blend_sha256')!=v.sha256_file(str(C)):continue
 data['stage']='3A.2B.1C'
 data['audit_source']='verify_stage_3a2b1b.py (B1B field names retained for compatibility)'
 if 'after_b1b_final' in data:data['after_b1c_final']=data.pop('after_b1b_final')
 file.write_text(json.dumps(data,indent=2))
