"""Native local mating-wall compensation; keeps research CAD byte-for-byte intact.

Binds the nominal contact patch, extrudes outward, and moves that cutter inward
by the requested FINAL-mm gap. At zero gap the cutter stays outside the solid.
"""
import argparse,json,hashlib
from collections import Counter
from pathlib import Path
from build_models import App,Part,ROOT,render
from build_doukou import export_step
from build_complex import valid
from register_production import assert_research_unchanged,dump,sha
from validate_complex import close_all
import AssemblyApp
import MeshPart

def prop(o,name,val,group='Production',description=''):
 o.addProperty('App::PropertyFloatConstraint' if name in ['FitClearanceMm','BlindDepthAllowanceMm','OutputScaleFactor'] else 'App::PropertyFloat',name,group,description)
 setattr(o,name,(val,.1,10,.1) if name=='OutputScaleFactor' else (val,0,1,.01) if name in ['FitClearanceMm','BlindDepthAllowanceMm'] else val)

def apply_compensation(doc,group,refs,finals,contacts):
 binders={};operations=[];tools={}
 def bind(k,face):
  key=(k,face)
  if key not in binders:
   o=doc.addObject('PartDesign::SubShapeBinder',f'Face_{k}_{face}');o.Support=[(refs[k],['Face'+str(face)])];group.addObject(o);binders[key]=o
  return binders[key]
 for r in contacts:
  if not r['male']:continue
  assert r.get('compensation_method','face_affine') in ['face_affine','rounded_patch'],'Unknown machining strategy'
  k=r['male'];j=r['id'];male=bind(k,r['male_face']);female=bind(r['female'],r['female_face']);doc.recompute()
  patch=doc.addObject('Part::Common','Contact_'+j);patch.Base=male;patch.Tool=female;patch.Refine=True;group.addObject(patch);doc.recompute();assert patch.Shape.Area>1e-6,(j,'empty binding')
  # A face-face common may also contain loose edge intersections. Extruding
  # those would add open shells to the cutter. Bind FACES ONLY, natively.
  region=doc.addObject('PartDesign::SubShapeBinder','PatchFaces_'+j);region.Support=[(patch,['Face'+str(i+1) for i in range(len(patch.Shape.Faces))])];group.addObject(region);doc.recompute()
  if r.get('compensation_method')=='rounded_patch':
   from local_fit_tools import rounded_patch
   tool=rounded_patch(doc,group,region,refs[k].Shape,r)
  else:
   bb=region.Shape.optimalBoundingBox(False);centre=bb.Center
   expanded=doc.addObject('App::Link','EdgeRelief_'+j);expanded.setLink(region);expanded.LinkTransform=True;group.addObject(expanded)
   for ax,n in zip('xyz',r['normal']):
    size=getattr(bb,ax.upper()+'Length')
    e=f'1+2*PrintProfile.FitClearanceMm*PrintProfile.EdgeReliefFactor/({size}*PrintProfile.OutputScaleFactor)' if abs(n)<1e-6 and size>1e-6 else '1'
    expanded.setExpression('ScaleVector.'+ax,e)
    expanded.setExpression('LinkPlacement.Base.'+ax,f'{getattr(centre,ax)}*PrintProfile.OutputScaleFactor*(1-EdgeRelief_{j}.ScaleVector.{ax})')
   tool=doc.addObject('Part::Extrusion','GapTool_'+j);tool.Base=expanded;tool.DirMode='Custom';tool.Dir=App.Vector(*r['normal']);tool.Solid=True
   tool.setExpression('LengthFwd',f'PrintProfile.FitClearanceMm*{r["clearance_fraction"]}+PrintProfile.ToolOutwardMm')
   for ax,n in zip('xyz',r['normal']):tool.setExpression('Placement.Base.'+ax,f'{n}*(PrintProfile.FitClearanceMm==0 ? 0.00001 : -PrintProfile.FitClearanceMm*{r["clearance_fraction"]})')
   group.addObject(tool)
  tools.setdefault(k,[]).append(tool);operations.append(dict(interface=j,male=k,female=r['female'],feature='Fit_'+k,method=r.get('compensation_method','face_affine'),machining_reason=r.get('machining_reason'),automatic_assignment=r.get('automatic_assignment'),tool=tool.Name,patch=patch.Name,fraction=r['clearance_fraction'],normal=r['normal'],sample=r['sample']))
 for k,cutters in tools.items():
  if len(cutters)==1:combined=cutters[0]
  else:
   combined=doc.addObject('Part::MultiFuse','CombinedTools_'+k);combined.Shapes=cutters;combined.Refine=True;group.addObject(combined);doc.recompute()
  cut=doc.addObject('Part::Cut','Fit_'+k);cut.Base=finals[k];cut.Tool=combined;cut.Refine=True;group.addObject(cut);doc.recompute();assert valid(cut.Shape),(k,'combined compensation invalid')
  finals[k]=cut
 return operations

def rebind_nominal(doc,source,reg):
 for item in reg['instances']:
  link=doc.getObject('Nominal_'+item['id']);link.setLink(None);link.setLink(source.getObject(item['id']));link.LinkTransform=True;link.setExpression('Scale','PrintProfile.OutputScaleFactor')
 doc.recompute()

def build(ident,edge_relief=.5):
 assert_research_unchanged();registry=ROOT/'data/production/interfaces'/f'{ident}.json';reg=json.loads(registry.read_text())
 for p,h in reg['source_files'].items():assert sha(ROOT/p)==h,('source changed; re-register interfaces',p)
 cfg=json.loads((ROOT/'data/assemblies'/f'{ident}.json').read_text())
 from object_roles import assert_current_eligibility
 assert_current_eligibility(cfg,reg,ROOT)
 source=App.openDocument(str(ROOT/'assemblies'/ident/f'{ident}.FCStd'));source.recompute()
 folder=ROOT/'production'/ident;folder.mkdir(parents=True,exist_ok=True);doc=App.newDocument('Production_'+ident.replace('-','_'));doc.Label=ident+' 打印配合试样';doc.saveAs(str(folder/f'.{ident}-staging.FCStd'))
 p=doc.addObject('App::FeaturePython','PrintProfile');p.Label='打印参数 · 最终毫米总间隙'
 for name,val,note in [('FitClearanceMm',0,'总间隙毫米；双侧各一半，单侧全部；先缩尺后补偿'),('BlindDepthAllowanceMm',0,'盲孔深度余量；本装配没有已登记盲孔，非零值不会自动修改未知接口'),('OutputScaleFactor',1,'相对于研究装配保存尺寸的倍数；间隙不随此参数缩放'),('ExplodeStepMm',0,'最终毫米分层间距；只移动最终显示实例'),('EdgeReliefFactor',edge_relief,'配合区切口边缘让位量=总间隙×此比例，仅扩大切口足迹，不整体缩小零件'),('ToolOutwardMm',.01,'布尔工具外伸量，不是配合间隙')]:prop(p,name,val,description=note)
 p.setEditorMode('ToolOutwardMm',1);p.setEditorMode('BlindDepthAllowanceMm',1)
 for name,val in [('SourceAssembly',ident),('InterfaceRegistrySHA256',sha(registry)),('ProfileStatus','未校准试样；不代表整组可装配'),('GapDefinition','total final millimetres; symmetric walls half each, single wall full')]:p.addProperty('App::PropertyString',name,'Evidence');setattr(p,name,val)
 group=doc.addObject('App::DocumentObjectGroup','Compensation');group.Label='来源外链、配合面及原生补偿树'
 root=doc.addObject('Assembly::AssemblyObject','Assembly');root.Type='Assembly';root.Label=cfg['name']+' · 生产试样'
 refs={};finals={};binders={};operations=[]
 for item in reg['instances']:
  k=item['id'];o=doc.addObject('App::Link','Nominal_'+k);o.setLink(source.getObject(k));o.LinkTransform=True;o.setExpression('Scale','PrintProfile.OutputScaleFactor');group.addObject(o);refs[k]=o;finals[k]=o
 doc.recompute()
 operations=apply_compensation(doc,group,refs,finals,reg['contacts'])
 for item in reg['instances']:
  k=item['id'];o=doc.addObject('App::Link',k);o.setLink(finals[k]);o.LinkTransform=True;o.Label=item['name']+' · 生产实例';root.addObject(o);o.setExpression('LinkPlacement.Base.z',f'{item["layer"]}*PrintProfile.ExplodeStepMm')
 doc.recompute()
 for o in doc.Objects:
  if 'Visibility' in o.PropertiesList:o.Visibility=False
 root.Visibility=True
 for i in reg['instances']:doc.getObject(i['id']).Visibility=True
 doc.saveAs(str(folder/f'{ident}-production.FCStd'))
 p.FitClearanceMm=.2;doc.recompute()
 assert not [o.Name for o in doc.Objects if 'Invalid' in o.State or 'Error' in o.State], 'invalid .2 profile recomputation'
 shapes={i['id']:doc.getObject(i['id']).Shape for i in reg['instances']}
 for k,s in shapes.items():assert valid(s),(ident,k,'gap .2 invalid')
 doc.saveAs(str(folder/f'{ident}-gap020.FCStd'));out=folder/'gap020';out.mkdir(exist_ok=True);(out/'parts').mkdir(exist_ok=True)
 for stale in (out/'parts').glob('*.stl'):
  if stale.stem not in shapes:stale.unlink()
 compound=Part.makeCompound(list(shapes.values()));export_step(compound,out/f'{ident}.step')
 for k,s in shapes.items():
  m=MeshPart.meshFromShape(Shape=s,LinearDeflection=.04,AngularDeflection=.15,Relative=False);assert m.isSolid(),k;m.write(str(out/'parts'/f'{k}.stl'))
 render(compound,out/'views.png',ident+' | PRODUCTION TRIAL | total clearance 0.20 mm')
 info=dict(assembly=ident,profile='gap020',FitClearanceMm=.2,BlindDepthAllowanceMm=0,OutputScaleFactor=1,operations=operations,interface_summary=reg['summary'],original_instance_count=len(shapes),research_scene_instance_count=reg.get('research_scene_instance_count',len(shapes)),excluded_instances=reg.get('excluded_instances',[]),supported_wall_regions=len(operations),source_files=reg['source_files'],registry_sha256=sha(registry),calibrated=False,printed=False,blind_interfaces_registered=0,scope='Local fit-wall trial; bearing/stop datum protected; full assembly sequence unverified')
 dump(folder/'manifest.json',info)
 (folder/'README.md').write_text(f'''# {ident} 参数化生产试样

研究原模型保持不变。默认生产仅包含资格允许的构件，排除关系辅助块和未确认耍头包络；排除明细见manifest.json。此子集不代表完整斗拱，原研究场景及候选仅供研究。打开{ident}-production.FCStd默认总间隙0，{ident}-gap020.FCStd保存为总间隙0.2mm试样。修改PrintProfile.FitClearanceMm后重计算；重新导出STL才能反映更改。预导出gap020/parts只对应0.2mm、OutputScaleFactor=1。

总间隙定义：相对双侧每侧一半；单侧接触面取全值。先按OutputScaleFactor缩尺，再按最终毫米进行局部切除；不按整件比例缩小。当前{len(operations)}个已登记侧面区域，{len(shapes)}个实例，未支持与保护面见interfaces.json。

PrintProfile.BlindDepthAllowanceMm是显式盲孔接口的独立深度余量；本装配没有已登记盲孔，非零不会套用到未知节点。盲孔参数示例见独立试样。原生侧面切除保留支承标高，不保证支承面积完全不变。

本模型尚未设备/材料校准；没有全局收缩、象脚或切片补偿，不代表整组已能装配。接口插入检查为单对离散路径检查，不是完整装配顺序证明。

完整依赖包必须保留production、assemblies、models目录。源件版本变化后应重新登记面与检查，不应沿用旧面序号。
''')
 (folder/'interfaces.json').write_bytes(registry.read_bytes());close_all();
 staging=folder/f'.{ident}-staging.FCStd'
 if staging.exists():staging.unlink()
 assert_research_unchanged();print('BUILT',ident,len(operations),'wall regions;',len(shapes),'instances',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--only',nargs='*');a=p.parse_args()
 for i in a.only or [f'ASM-{i:03}' for i in range(1,10)]:build(i)
