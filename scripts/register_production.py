"""Inventory saved-CAD mating regions; never mutate the research documents.

Only opposed planar, transverse fit walls are eligible. Bearing/axial surfaces
are protected; unsupported contacts and absent contexts remain explicit.
"""
import argparse
from collections import Counter
import hashlib,itertools,json,math
from pathlib import Path
from build_models import App,Part,ROOT
from validate_complex import face_cache,bounds_touch,close_all
import AssemblyApp
OUT=ROOT/'data/production'

def dump(path,x):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def assert_research_unchanged():
 data=json.loads((OUT/'research-lock.json').read_text());changed=[p for p,h in data.items() if not (ROOT/p).is_file() or sha(ROOT/p)!=h]
 assert not changed,('research sources modified',changed)
 return len(data)
def axis_of(item,parts):
 p=parts[item['part']]
 if p['kind']=='dou' or p['kind']=='reference':return None
 if item['part'].startswith('PIN-') or item['part']=='ACC-003':return 'Z'
 if item['part'].endswith('SUPPORT'):return None
 # All current longitudinal stock uses local X; assembly stores rotation_z.
 angle=math.radians(item.get('rotation_z',0));return 'X' if abs(math.cos(angle))>.999 else 'Y' if abs(math.sin(angle))>.999 else None

def selection(a,b,n,parts):
 if abs(n.z)>1e-6:return None,'protected_bearing_or_inclined_seat'
 normal_axis='X' if abs(n.x)>.999999 else 'Y' if abs(n.y)>.999999 else None
 if not normal_axis:return None,'pending_non_cardinal_wall'
 choices=[]
 for item in [a,b]:
  ax=axis_of(item,parts)
  if ax and (ax=='Z' or ax!=normal_axis):choices.append(item)
 if not choices:return None,'protected_axial_stop_or_unclassified'
 # A real pin has priority; otherwise deterministic and recorded explicitly.
 choices.sort(key=lambda i:(axis_of(i,parts)!='Z',parts[i['part']]['kind']=='dou',i.get('priority',0),i['id']))
 return choices[0]['id'],'supported_planar_transverse_wall'

def interior(face):
 verts,tris=face.tessellate(.05)
 tri=max(tris,key=lambda t:(verts[t[1]]-verts[t[0]]).cross(verts[t[2]]-verts[t[0]]).Length)
 return (verts[tri[0]]+verts[tri[1]]+verts[tri[2]])/3

def scan_contacts(items,shapes,parts):
 faces={k:face_cache(s) for k,s in shapes.items()}
 records=[]
 for a,b in itertools.combinations(items,2):
  if not bounds_touch(shapes[a].BoundBox,shapes[b].BoundBox):continue
  for ai,(fa,na,ca,ba) in enumerate(faces[a],1):
   for bi,(fb,nb,cb,bb) in enumerate(faces[b],1):
    if not bounds_touch(ba,bb) or na.dot(nb)>-.999999 or abs((ca-cb).dot(na))>1e-5:continue
    if type(fa.Surface).__name__!='Plane' or type(fb.Surface).__name__!='Plane':continue
    contact=fa.common(fb)
    if contact.Area<1e-5:continue
    male,status=selection(items[a],items[b],na,parts)
    ma,fe=(a,b) if male==a else (b,a);mi,fi=(ai,bi) if male==a else (bi,ai);n=na if male==a else nb
    face=max(contact.Faces,key=lambda f:f.Area);sample=interior(face);box=face.optimalBoundingBox(False)
    records.append(dict(id='J'+str(len(records)+1).zfill(4),a=a,b=b,face_a=ai,face_b=bi,status=status,male=ma if male else None,female=fe if male else None,male_face=mi if male else None,female_face=fi if male else None,normal=[round(v,12) for v in n],sample=[round(v,10) for v in sample],area_mm2=contact.Area,patch_bounds=[box.XMin,box.YMin,box.ZMin,box.XMax,box.YMax,box.ZMax],insertion_axis=axis_of(items[ma],parts) if male else None,classification_basis='opposed planar contact; local transverse axis from saved instance rotation; needs physical trial'))
 for r in records:
  if not r['male']:continue
  opposite=any(s['male']==r['male'] and s['female']==r['female'] and sum(x*y for x,y in zip(s['normal'],r['normal']))<-.999999 for s in records)
  r['clearance_fraction']=.5 if opposite else 1
  r['gap_definition']='opposed walls: half total per side' if opposite else 'single wall: full total'
 return records

def register(ident):
 cfg=json.loads((ROOT/'data/assemblies'/f'{ident}.json').read_text());cat=json.loads((ROOT/'web/generated/catalog.json').read_text());parts={p['id']:p for p in cat['parts']}
 from object_roles import split_instances
 included,excluded=split_instances(cfg['instances'],ROOT)
 path=ROOT/'assemblies'/ident/f'{ident}.FCStd';doc=App.openDocument(str(path));doc.recompute();items={i['id']:i for i in included};shapes={k:doc.getObject(k).Shape for k in items};faces={k:face_cache(s) for k,s in shapes.items()}
 records=scan_contacts(items,shapes,parts)
 source_files={str(path.relative_to(ROOT)):sha(path)}
 from shared_templates import dependency_closure
 for source in dependency_closure([path]):source_files[source.relative_to(ROOT).as_posix()]=sha(source)
 summary=dict(Counter(r['status'] for r in records));result=dict(assembly=ident,version=1,source_files=source_files,default_source_scale=cfg['mm_per_fen'],instances=included,excluded_instances=excluded,research_scene_instance_count=len(cfg['instances']),contacts=records,summary=summary,fit_clearance_default_mm=0,blind_interfaces=[],blind_status='No concealed blind hole identified; depth allowance needs explicit registration',scope='Candidate planar wall compensation; not full historic joint certification or global assembly sequence')
 dump(OUT/'interfaces'/f'{ident}.json',result);close_all();print('REGISTERED',ident,summary,flush=True);return result

def apply_policy(reg):
 policy=json.loads((OUT/'policy.json').read_text());disabled=policy['disabled_males'].get(reg['assembly'],{});regions=policy.get('disabled_interfaces',{}).get(reg['assembly'],{})
 if regions:assert policy.get('regional_source_files',{}).get(reg['assembly'])==reg['source_files'],'Regional policy references changed CAD; re-audit face selection'
 for r in reg['contacts']:
  candidate=r.get('candidate_male',r['male'])
  if candidate in disabled or r['id'] in regions:
   r['candidate_male']=candidate;r['candidate_female']=r.get('candidate_female',r['female']);r['male']=None;r['female']=None;r['status']='pending_native_boolean_limit';r['reason']=regions.get(r['id'],disabled.get(candidate))
 reg['summary']=dict(Counter(r['status'] for r in reg['contacts']))
 return reg

def main():
 p=argparse.ArgumentParser();p.add_argument('--only',nargs='*');p.add_argument('--refresh-policy',action='store_true');args=p.parse_args();assert_research_unchanged()
 if not args.refresh_policy:
  for ident in args.only or [f'ASM-{i:03}' for i in range(1,10)]:register(ident)
 for path in sorted((OUT/'interfaces').glob('ASM-*.json')):
  dump(path,apply_policy(json.loads(path.read_text())))
 cat=json.loads((ROOT/'web/generated/catalog.json').read_text());regs=[json.loads(p.read_text()) for p in sorted((OUT/'interfaces').glob('ASM-*.json'))]
 usage={p['id']:[] for p in cat['parts']}
 for r in regs:
  for i in r['instances']:usage[i['part']].append(dict(assembly=r['assembly'],instance=i['id']))
 dump(OUT/'coverage.json',dict(parts=[dict(id=k,uses=v,status='assembly-specific compensation; see interfaces' if v else 'no registered mating context; original only') for k,v in usage.items()],assemblies=[dict(id=r['assembly'],summary=r['summary']) for r in regs],research_files_unchanged=assert_research_unchanged()))
if __name__=='__main__':main()
