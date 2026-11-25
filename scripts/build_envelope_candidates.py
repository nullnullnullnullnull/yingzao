"""Independent D-grade parameter studies and native FreeCAD assembly comparisons.

No historic default file is overwritten. Native Common retains the old D-grade
assembly cuts; these are not new measured joints or manufacturing approvals.
"""
import argparse,json,hashlib
from pathlib import Path
from build_models import App,Part,ROOT,profile,expr,render
from build_doukou import export_step
from build_complex import valid
from validate_complex import close_all
from export_web import final
import AssemblyApp,MeshPart

def dump(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def difference(a,b):
 box=lambda s:[getattr(s.optimalBoundingBox(False),k) for k in ['XMin','YMin','ZMin','XMax','YMax','ZMax']]
 return dict(old_volume_mm3=a.Volume,new_volume_mm3=b.Volume,removed_mm3=a.cut(b).Volume,added_mm3=b.cut(a).Volume,old_bounds=box(a),new_bounds=box(b))
def build(spec,asm,revision='profile-d1',protect_seats=False):
 ident=spec['id'];folder=ROOT/'models'/ident/'candidates'/revision;folder.mkdir(parents=True,exist_ok=True)
 d=App.newDocument(ident.replace('-','_')+'_'+revision.replace('-','_'));p=d.addObject('App::FeaturePython','Params');d.Label=ident+' D级轮廓参数试探'
 values={k:v['value'] for k,v in spec['parameters'].items()};values.update(HeadLength=values['Thickness']*1.2,HeadDrop=values['Height']*.3,RearLength=values['Length']*.25,RearLift=values['Height']*.08)
 if protect_seats:values['SeatMargin']=values['Thickness']*.05
 descriptions=dict(HeadLength='前端收杀长；D级假设，0<值<Length/4',HeadDrop='前端底部抬升；D级假设，0<值<Height/2',RearLength='后尾逻辑区段长；D级假设，HeadLength<Length-RearLength',RearLift='后端底部收杀；D级假设，0<值<Height/2')
 if protect_seats:
  for key in ['HeadLength','HeadDrop']:descriptions[key]+='；当前节点头部被接触保护区覆盖；默认邻域内修改只改变隐藏轮廓，不改变最终实体。'
 if protect_seats:descriptions['SeatMargin']='原接触保护区向外保留量；实物毫米，非打印间隙，非历史尺寸'
 for k,v in values.items():p.addProperty('App::PropertyFloat',k,'Dimensions',descriptions.get(k,'沿用包络，实物毫米；OutputScale为独立倍数'));setattr(p,k,v)
 for k,e in [('MmPerFen','OutputScale'),('ThicknessFen','Thickness'),('BodyLength','Length-HeadLength-RearLength')]:p.addProperty('App::PropertyFloat',k,'Derived');p.setExpression(k,'Params.'+e if '-' not in e else 'Params.Length-Params.HeadLength-Params.RearLength')
 for k,v in [('ObjectRole','envelope'),('EvidenceGrade','D'),('ModelVersion',revision.replace('profile','candidate')),('ManufacturingRole','research_sample_only'),('SourcePart',ident),('FinalObject','Stock'),('EvidenceScope','候选参数试探，不是该建筑历史形制结论；无翼形或隐藏尾榫复原')]:p.addProperty('App::PropertyString',k,'Evidence');setattr(p,k,v)
 d.recompute()
 side=profile(d,'SideProfile',[('-P.Length/2','P.RearLift'),('-P.Length/2+P.RearLength','0'),('P.Length/2-P.HeadLength','0'),('P.Length/2','P.HeadDrop'),('P.Length/2','P.Height'),('-P.Length/2','P.Height')],vertical=True)
 stock=d.addObject('Part::Extrusion','ProfileBlank' if protect_seats else 'Stock');stock.Base=side;stock.DirMode='Normal';stock.Solid=True;expr(stock,'LengthFwd','P.Thickness*P.OutputScale');d.recompute();assert valid(stock.Shape)
 zones=[]
 if protect_seats:
  from protect_envelope_seats import protect
  stock,zones=protect(d,stock,spec,asm);assert valid(stock.Shape)
 path=folder/f'{ident}-candidate.FCStd';d.saveAs(str(path));close_all();d=App.openDocument(str(path));d.recompute();base=d.Stock.Shape.copy();tests=[];effects={}
 for k in ['Length','Thickness','Height','HeadLength','HeadDrop','RearLength','RearLift','OutputScale']+(['SeatMargin'] if protect_seats else []):
  old=getattr(d.Params,k);before_profile=d.ProfileBlank.Shape.Volume if protect_seats else base.Volume;setattr(d.Params,k,old*1.1);d.recompute();assert valid(d.Stock.Shape),(ident,k);effects[k]=dict(stock_changed=abs(d.Stock.Shape.Volume-base.Volume)>1e-6,profile_changed=abs((d.ProfileBlank.Shape.Volume if protect_seats else d.Stock.Shape.Volume)-before_profile)>1e-6);assert effects[k]['profile_changed'] or k=='SeatMargin',(ident,k,'profile parameter inactive');tests.append(k);setattr(d.Params,k,old);d.recompute()
 d.Params.OutputScale=.1;d.recompute();assert abs(d.Stock.Shape.Volume/base.Volume-8)<1e-6;d.Params.OutputScale=.05;d.recompute()
 for o in d.Objects:
  if 'Visibility' in o.PropertiesList:o.Visibility=o==d.Stock
 d.save();export_step(d.Stock.Shape,folder/f'{ident}-candidate.step');m=MeshPart.meshFromShape(Shape=d.Stock.Shape,LinearDeflection=.04,AngularDeflection=.15,Relative=False);assert m.isSolid();m.write(str(folder/f'{ident}-candidate.stl'));render(d.Stock.Shape,folder/'views.png',ident+' | D HYPOTHESIS | NOT HISTORIC CERTIFICATION')
 old=App.openDocument(str(ROOT/'models'/ident/f'{ident}.FCStd'));delta=difference(final(old).Shape,d.Stock.Shape)
 # Native comparison assembly links the saved source assembly, preserving all
 # other world shapes and retaining its interpreted cuts through Common.
 source=App.openDocument(str(ROOT/'assemblies'/asm/f'{asm}.FCStd'));source.recompute();cfg=json.loads((ROOT/'data/assemblies'/f'{asm}.json').read_text());out=ROOT/'assemblies'/asm/'candidates'/revision;out.mkdir(parents=True,exist_ok=True)
 c=App.newDocument(asm.replace('-','_')+'_'+revision.replace('-','_'));c.saveAs(str(out/f'{asm}-candidate.FCStd'));root=c.addObject('Assembly::AssemblyObject','Assembly');root.Type='Assembly';group=c.addObject('App::DocumentObjectGroup','ResearchIntersections');layout=c.addObject('App::FeaturePython','Layout');layout.addProperty('App::PropertyFloat','ExplodeStepMm','Display');layout.ExplodeStepMm=0
 if protect_seats:layout.addProperty('App::PropertyFloat','OutputScale','Display');layout.OutputScale=.05
 item=next(i for i in cfg['instances'] if i['part']==ident);raw=c.addObject('App::Link','CandidateStock');raw.setLink(d.Stock);raw.LinkTransform=True;raw.LinkPlacement=App.Placement(App.Vector(*[float(item[k])*cfg['mm_per_fen'] for k in ['x','y','z']]),App.Rotation(App.Vector(0,0,1),item['rotation_z']));group.addObject(raw)
 if protect_seats:
  raw.setExpression('Scale',f'Layout.OutputScale/{d.Name}#Params.OutputScale')
  for axis in 'xyz':raw.setExpression('LinkPlacement.Base.'+axis,f'({item[axis]})*Layout.OutputScale')
 baseline=c.addObject('App::Link','BaselineShua');baseline.setLink(source.getObject(item['id']));baseline.LinkTransform=True;group.addObject(baseline)
 if protect_seats:baseline.setExpression('Scale',f'Layout.OutputScale/{source.Name}#Layout.OutputScale')
 cut=c.addObject('Part::Common','RetainedResearchCuts');cut.Base=raw;cut.Tool=baseline;cut.Refine=True;group.addObject(cut);c.recompute();assert valid(cut.Shape),(ident,'candidate assembly cuts invalid')
 for i in cfg['instances']:
  o=c.addObject('App::Link',i['id']);o.setLink(cut if i['id']==item['id'] else source.getObject(i['id']));o.LinkTransform=True;root.addObject(o)
  if protect_seats and i['id']!=item['id']:o.setExpression('Scale',f'Layout.OutputScale/{source.Name}#Layout.OutputScale')
  o.setExpression('LinkPlacement.Base.z',f'{i["layer"]}*Layout.ExplodeStepMm')
 c.recompute()
 for o in c.Objects:
  if 'Visibility' in o.PropertiesList:o.Visibility=False
 root.Visibility=True
 for i in cfg['instances']:c.getObject(i['id']).Visibility=True
 c.save();world_delta=difference(source.getObject(item['id']).Shape,c.getObject(item['id']).Shape)
 compare=[]
 for i in cfg['instances']:
  if i['id']==item['id']:continue
  change=difference(source.getObject(i['id']).Shape,c.getObject(i['id']).Shape);assert change['added_mm3']<1e-5 and change['removed_mm3']<1e-5;compare.append(i['id'])
 contact=[]
 for i in cfg['instances']:
  if i['id']==item['id']:continue
  a=source.getObject(i['id']).Shape;b=source.getObject(item['id']).Shape;n=c.getObject(item['id']).Shape
  if a.distToShape(b)[0]<1e-5:contact.append(dict(instance=i['id'],old_distance_mm=a.distToShape(b)[0],new_distance_mm=a.distToShape(n)[0],new_overlap_mm3=a.common(n).Volume))
 shapes=[c.getObject(i['id']).Shape for i in cfg['instances']];render(Part.makeCompound(shapes),out/'views.png',asm+' | D CANDIDATE | LEGACY DEFAULT RETAINED');close_all()
 (folder/'parameters.json').write_text(json.dumps(dict(values=values,units='physical mm except OutputScale',rules=['Length>0; Thickness>0; Height>0; OutputScale>0','0<HeadLength<Length/4','0<RearLength<Length-HeadLength','0<HeadDrop<Height/2; 0<RearLift<Height/2']+(['SeatMargin>=0; fixed registered seat coordinates require revalidation after dimension edits'] if protect_seats else []),evidence='D; every added shape value is a hypothesis, not traced measurement',descriptions=descriptions,protected_zones=zones,scope='固定研究装配保护区；尺寸修改须复核' if protect_seats else '独立轮廓试探'),ensure_ascii=False,indent=2)+'\n')
 (folder/'README.md').write_text(f'# {ident} · {revision}\n\nD级参数试探，非实测复原。默认模型仍为原包络；不加入默认生产。头身尾为同一件的逻辑区域。Params 可编辑，OutputScale独立。新增尺寸全为设计假设，禁止当作图版量测。\n\n前端下收杀与后端下收杀仅用于验证参数分区；未复原雕形、翼宽和尾榫。装配候选由原生 Common 继承旧D级研究切口，其他实例保留。完整参数、有效范围见 parameters.json；越界配置必须重新检查。\n')
 if protect_seats:
  with (folder/'README.md').open('a') as note:note.write('\n本版增加全高原接触保护区，Params.SeatMargin为保护区边缘保留量，非配合间隙。当前头部参数在默认邻域只改变隐藏轮廓，最终形状由保护区保持；后尾无接触区仍有收杀。原接触区不参与收杀，原历史参数及D级证据不变。保护坐标来源于当前装配，改规格后必须重新登记，不能视为所有尺寸均适配。profile-d1保留为旧版，存在接触丢失。\n')
 result=dict(part=ident,assembly=asm,id=revision,grade='D',historical_shape_verified=False,default_replaced=False,production_eligible=False,cad=path.relative_to(ROOT).as_posix(),assembly_cad=(out/f'{asm}-candidate.FCStd').relative_to(ROOT).as_posix(),parameter_tests=tests,parameter_effects=effects,protected_zones=zones,scale_volume_ratio=8,stock_delta=delta,assembly_delta=world_delta,unchanged_other_instances=compare,contacts=contact)
 print('CANDIDATE',ident,'verified',flush=True);return result
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--repair-seats',action='store_true');parser.add_argument('--only',nargs='+',choices=['ZG','DL','BG','FG']);args=parser.parse_args()
 if not args.repair_seats and (ROOT/'data/envelopes/seat-repair-baseline.json').exists():parser.error('D1 is an archived baseline and cannot be overwritten; use --repair-seats to rebuild D2')
 parts={p['id']:p for p in json.loads((ROOT/'data/historic-components.json').read_text())}
 results=json.loads((ROOT/'reports/envelopes/candidates.json').read_text()) if args.repair_seats else []
 selected=[(c,a) for c,a in zip(['ZG','DL','BG','FG'],['ASM-006','ASM-007','ASM-008','ASM-009']) if not args.only or c in args.only]
 for case,asm in selected:
  revision='profile-d2' if args.repair_seats else 'profile-d1'
  results=[r for r in results if not(r['part']==case+'-SHUA' and r['id']==revision)]
  results.append(build(parts[case+'-SHUA'],asm,revision,args.repair_seats))
 if args.repair_seats:
  for r in results:
   if r['part'].split('-')[0] in {c for c,a in selected} and r['id']=='profile-d1':r['superseded_by']='profile-d2';r['review_status']='lost_contact_research_only'
 dump(ROOT/'reports/envelopes/candidates.json',results)
