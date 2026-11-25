"""Build four evidence-tagged historical studies exclusively in native FreeCAD.

Physical parameters and layout coordinates are millimetres, output scale separate.
Crossing cuts are geometric research interpretations, never measured joinery.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
from build_models import App,Part,ROOT,profile,box,expr,subtract,fuse,render
from build_doukou import loaded,export_step
from build_complex import valid,aabb_overlap
import AssemblyApp
import MeshPart
from shared_templates import CASE_IDS
REGISTRY=ROOT/'data/historic-components.json'

def dump(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def hide(doc,final):
 for o in doc.Objects:
  if 'Visibility' in o.PropertiesList:o.Visibility=False
 final.Visibility=True

def outline(doc,name,L,W,z,lobed=False):
 if not lobed:return profile(doc,name,[(f'-({L})/2',f'-({W})/2'),(f'({L})/2',f'-({W})/2'),(f'({L})/2',f'({W})/2'),(f'-({L})/2',f'({W})/2')],z=z)
 pts=[]
 for i in range(64):
  a=2*math.pi*(i+.125)/64;r=1-.07*(1-math.cos(8*a))/2
  pts.append((f'({L})*{math.cos(a)*r/2:.12g}',f'({W})*{math.sin(a)*r/2:.12g}'))
 return profile(doc,name,pts,z=z)

def geometry(doc,s):
 g=s['geometry'];p=doc.Params
 if g in ['dou','lobed']:
  a=outline(doc,'Bottom','P.BottomLength','P.BottomWidth','0',g=='lobed')
  b=outline(doc,'Shoulder','P.Length','P.Width','P.Shoulder',g=='lobed')
  c=outline(doc,'Top','P.Length','P.Width','P.Height',g=='lobed')
  solid=doc.addObject('Part::Loft','DouBlank');solid.Sections=[a,b,c];solid.Solid=True;solid.Ruled=True;doc.recompute()
  for axis in ['X','Y']:
   tool=box(doc,'Slot'+axis,'P.Length+2' if axis=='X' else 'P.Slot','P.Slot' if axis=='X' else 'P.Width+2','P.Ear+1','-P.Length/2-1' if axis=='X' else '-P.Slot/2','-P.Slot/2' if axis=='X' else '-P.Width/2-1','P.Height-P.Ear')
   solid=subtract(doc,solid,tool,'Cut'+axis)
  return solid
 if g=='box':return box(doc,'Stock','P.Length','P.Thickness','P.Height','-P.Length/2','-P.Thickness/2','0')
 if g=='gong':
  lo='-P.Rear' if hasattr(p,'Rear') else '-P.Length/2';hi='P.Front' if hasattr(p,'Front') else 'P.Length/2'
  # Both side and height curves deliberately simple and openly marked D.
  pts=[(lo,'P.Drop'),(f'({lo})+P.Roll','0'),(f'({hi})-P.Roll','0'),(hi,'P.Drop'),(hi,'P.TipHeight'),('P.Thickness/2','P.TipHeight'),('P.Thickness/2','P.Height'),('-P.Thickness/2','P.Height'),('-P.Thickness/2','P.TipHeight'),(lo,'P.TipHeight')]
  if abs(p.Height-p.TipHeight)<1e-6:pts=pts[:5]+[(lo,'P.TipHeight')]
 elif g=='ang':
  pts=[('-P.Rear','P.Slope*(P.Seat+P.Rear)'),('P.Seat','0'),('P.Front','0'),('P.Front','P.Tip'),('P.Front-P.Thickness*.3','P.Height'),('P.Seat','P.Height'),('-P.Rear','P.Height+P.Slope*(P.Seat+P.Rear)')]
 else:raise ValueError(g)
 side=profile(doc,'SideProfile',pts,vertical=True)
 solid=doc.addObject('Part::Extrusion','Stock');solid.Base=side;solid.DirMode='Normal';solid.Solid=True;expr(solid,'LengthFwd','P.Thickness*P.OutputScale');doc.recompute();return solid

def card(s):
 from component_cards import render_card
 return render_card(s,ROOT)

def templates(only=None):
 from workflow_metadata import validate_historic
 from component_cards import plan_card
 specs=validate_historic(ROOT)
 selected=[s for s in specs if not only or s['id'] in only]
 if only and set(only)-{s['id'] for s in selected}:raise ValueError('Unknown historic IDs: '+', '.join(sorted(set(only)-{s['id'] for s in selected})))
 cards={s['id']:plan_card(s,ROOT) for s in selected}
 results=[]
 for s in selected:
  if only and s['id'] not in only:continue
  if s.get('shared_template'):
   from shared_templates import rebuild_variant
   results.append(rebuild_variant(s['id']));continue
  i=s['id'];doc=App.newDocument(i.replace('-','_'));doc.Label=s['name'];p=doc.addObject('App::FeaturePython','Params')
  for k,v in s['parameters'].items():p.addProperty('App::PropertyFloat',k,'Dimensions',v['description']);setattr(p,k,v['value'])
  for k,e in [('MmPerFen','OutputScale'),('ThicknessFen','Thickness' if hasattr(p,'Thickness') else 'Slot')]:
   p.addProperty('App::PropertyFloat',k,'Compatibility');p.setExpression(k,'Params.'+e);p.setEditorMode(k,2)
  for k,v in [('ModelVersion','0.1.0'),('AssetClass',s['asset_class']),('ObjectRole',s.get('object_role','component_research')),('GeometryFamily',s.get('geometry_family',s['geometry'])),('EvidenceScope',s.get('evidence_scope',s['geometry_scope'])),('ManufacturingRole',s.get('manufacturing_role','component_trial')),('Evidence',s['evidence']),('CoordinateUnit','mm'),('Assumptions','\n'.join(s['assumptions']))]:p.addProperty('App::PropertyString',k,'Evidence');setattr(p,k,v)
  if hasattr(p,'Length') and hasattr(p,'Rear') and hasattr(p,'Front'):
   p.setExpression('Length','Params.Rear+Params.Front');p.setEditorMode('Length',1)
  doc.recompute()
  final=geometry(doc,s);final.Label=s['name']+'（未加工研究模板）';hide(doc,final);assert valid(final.Shape),i
  folder=ROOT/'models'/i;out=ROOT/'exports'/i;pre=ROOT/'previews'/i
  for f in [folder,out,pre]:f.mkdir(parents=True,exist_ok=True)
  doc.saveAs(str(folder/f'{i}.FCStd'));App.closeDocument(doc.Name)
  doc=App.openDocument(str(folder/f'{i}.FCStd'));final=next(o for o in doc.Objects if 'Shape' in o.PropertiesList and 'Visibility' in o.PropertiesList and o.Visibility)
  cases=[]
  for scale in [.05,.1]:
   doc.Params.OutputScale=scale;doc.recompute();assert valid(final.Shape),i
   assert all(o.FullyConstrained for o in doc.Objects if o.TypeId=='Sketcher::SketchObject'),i
   b=final.Shape.optimalBoundingBox(False);cases.append(dict(output_scale=scale,bbox_mm=[b.XLength,b.YLength,b.ZLength],volume_mm3=final.Shape.Volume))
  for a,b in zip(cases[1]['bbox_mm'],cases[0]['bbox_mm']):assert abs(a-2*b)<1e-4,i
  key='Rear' if hasattr(doc.Params,'Rear') else 'Length';original=getattr(doc.Params,key);vol=final.Shape.Volume
  setattr(doc.Params,key,original+20);doc.recompute();assert valid(final.Shape) and abs(final.Shape.Volume-vol)>1e-5,i
  setattr(doc.Params,key,original);doc.Params.OutputScale=.05;doc.recompute();hide(doc,final)
  # Save source at the same scale as all default exports.
  doc.save();export_step(final.Shape,out/f'{i}.step');m=MeshPart.meshFromShape(Shape=final.Shape,LinearDeflection=.06,AngularDeflection=.2,Relative=False);assert m.isSolid();m.write(str(out/f'{i}.stl'))
  render(final.Shape,pre/'views.png',i+' | physical mm / scale 1:20 | RESEARCH')
  (folder/'README.md').write_text(cards[i]);results.append(dict(id=i,cases=cases,perturbed_parameter=key,fully_constrained=True,valid=True,printed=False));App.closeDocument(doc.Name);print('TEMPLATE',i,flush=True)
 if only:
  previous=json.loads((ROOT/'reports/historic-templates-validation.json').read_text());results=[r for r in previous if r['id'] not in only]+results;results.sort(key=lambda r:r['id'])
 dump(ROOT/'reports/historic-templates-validation.json',results)

def assembly(ident):
 from workflow_metadata import validate_historic
 validate_historic(ROOT)
 cfg=json.loads((ROOT/'data/assemblies'/f'{ident}.json').read_text());folder=ROOT/'assemblies'/ident;folder.mkdir(parents=True,exist_ok=True)
 sources={p:loaded(p) for p in sorted({i['part'] for i in cfg['instances']})};doc=App.newDocument(ident.replace('-','_'));doc.Label=cfg['name'];doc.saveAs(str(folder/f'{ident}.FCStd'))
 root=doc.addObject('Assembly::AssemblyObject','Assembly');root.Type='Assembly';root.Label=cfg['name']
 group=doc.addObject('App::DocumentObjectGroup','Machining');layout=doc.addObject('App::FeaturePython','Layout')
 for k,v in [('OutputScale',.05),('ExplodeFen',0),('MmPerFen',.05)]:layout.addProperty('App::PropertyFloat',k,'Display');setattr(layout,k,v)
 layout.setExpression('MmPerFen','Layout.OutputScale');layout.setEditorMode('MmPerFen',2)
 layout.addProperty('App::PropertyString','Unit','Display');layout.Unit='mm; OutputScale dimensionless; ExplodeFen is legacy name for physical mm'
 raws={};finals={};ops=[];ordered=sorted(cfg['instances'],key=lambda i:(i['priority'],i['id']))
 for item in ordered:
  i=item['id'];source,stock=sources[item['part']];raw=doc.addObject('App::Link','Raw_'+i);raw.setLink(stock);raw.LinkTransform=True;group.addObject(raw)
  raw.LinkPlacement=App.Placement(App.Vector(),App.Rotation(App.Vector(0,0,1),item['rotation_z']));raw.setExpression('Scale',f'Layout.OutputScale/{source.Name}#Params.OutputScale')
  for a in 'xyz':raw.setExpression('LinkPlacement.Base.'+a,f'({item[a]})*Layout.OutputScale')
  raws[i]=raw
 doc.recompute()
 # Coaxial diagonal/horizontal intersections need opposed half-width cheeks.
 # Both cutters depend on RAW peers, preventing circular dependencies. This is
 # explicit D-grade research joinery, not an inference of historic mortises.
 prepared=dict(raws)
 for ai,a in enumerate(ordered):
  for b in ordered[ai+1:]:
   ia,ib=a['id'],b['id'];sa,sb=raws[ia].Shape,raws[ib].Shape
   if a['rotation_z'] or b['rotation_z'] or not (ia.startswith('Ang') or ib.startswith('Ang')):continue
   if ia.startswith('D') or ib.startswith('D') or ia.startswith('Tail') or ib.startswith('Tail'):continue
   if not aabb_overlap(sa,sb) or sa.common(sb).Volume<1e-6:continue
   if valid(sa.cut(sb)) and valid(sb.cut(sa)):continue
   for current_id,peer,side in [(ia,ib,1),(ib,ia,-1)]:
    band=doc.addObject('Part::Box','CheekBand_'+current_id+'_'+peer);group.addObject(band)
    for prop,e in {'Length':'20000*Layout.OutputScale','Width':'20000*Layout.OutputScale','Height':'20000*Layout.OutputScale','Placement.Base.x':'-10000*Layout.OutputScale','Placement.Base.y':('0' if side>0 else '-20000*Layout.OutputScale'),'Placement.Base.z':'-10000*Layout.OutputScale'}.items():band.setExpression(prop,e)
    tool=doc.addObject('Part::Common','CheekTool_'+current_id+'_'+peer);tool.Base=raws[peer];tool.Tool=band;tool.Refine=True;group.addObject(tool);doc.recompute()
    cut=doc.addObject('Part::Cut','CheekCut_'+current_id+'_'+peer);cut.Base=prepared[current_id];cut.Tool=tool;cut.Refine=True;group.addObject(cut);doc.recompute();assert valid(cut.Shape),(current_id,peer,'cheek')
    prepared[current_id]=cut;ops.append(dict(instance=current_id,partner=peer,feature=cut.Name,grade='D',interpretation='opposed half-width research cheek; raw-peer tool; not historic joinery'))
 for item in ordered:
  i=item['id'];current=prepared[i];start=raws[i].Shape.Volume;n=0
  for other,owner in finals.items():
   if not aabb_overlap(current.Shape,owner.Shape):continue
   overlap=current.Shape.common(owner.Shape).Volume
   if overlap<1e-6:continue
   candidate=current.Shape.cut(owner.Shape)
   if not valid(candidate):raise RuntimeError(f'{ident}/{i} cut by {other}: {len(candidate.Solids)} solids; remaining {candidate.Volume/start:.3f}')
   cut=doc.addObject('Part::Cut',f'Cut_{i}_{n}');cut.Base=current;cut.Tool=owner;cut.Refine=True;cut.Label=f'{item["name"]} / 暂拟交口与{other}';group.addObject(cut);doc.recompute();assert valid(cut.Shape)
   ops.append(dict(instance=i,partner=other,feature=cut.Name,removed_volume_mm3=overlap,grade='D',interpretation='research fit, not verified historic joinery'));current=cut;n+=1
  finals[i]=current
  link=doc.addObject('App::Link',i);link.setLink(current);link.LinkTransform=True;link.Label=item['name'];root.addObject(link)
  link.setExpression('LinkPlacement.Base.z',f'{item["layer"]}*Layout.ExplodeFen*Layout.OutputScale')
  link.addProperty('App::PropertyString','EvidenceGrade','Evidence');link.EvidenceGrade='混合证据；布置D，详见案例参数表'
  print('INSTANCE',ident,i,round(current.Shape.Volume/start,3),flush=True)
 doc.recompute()
 for o in doc.Objects:
  if 'Visibility' in o.PropertiesList:o.Visibility=False
 root.Visibility=True;layout.Visibility=False
 for item in cfg['instances']:doc.getObject(item['id']).Visibility=True
 doc.save();shapes=[doc.getObject(i['id']).Shape.copy() for i in cfg['instances']]
 export_step(Part.makeCompound(shapes),folder/f'{ident}.step');(folder/'parts').mkdir(exist_ok=True)
 for i,shape in zip(cfg['instances'],shapes):
  mesh=MeshPart.meshFromShape(Shape=shape,LinearDeflection=.06,AngularDeflection=.2,Relative=False);assert mesh.isSolid();mesh.write(str(folder/'parts'/f'{i["id"]}.stl'))
 pre=ROOT/'previews'/ident;pre.mkdir(parents=True,exist_ok=True);render(Part.makeCompound(shapes),pre/'assembled.png',ident+' | RESEARCH / scale 1:20')
 layout.ExplodeFen=cfg['exploded_step_fen'];doc.recompute();doc.saveAs(str(folder/f'{ident}-exploded.FCStd'))
 render(Part.makeCompound([doc.getObject(i['id']).Shape for i in cfg['instances']]),pre/'exploded.png',ident+' | EXPLODED RESEARCH')
 bom=[dict(part=p,quantity=count,source=f'models/{p}/{p}.FCStd',sha256=hashlib.sha256((ROOT/'models'/p/f'{p}.FCStd').read_bytes()).hexdigest(),instances=[i['id'] for i in cfg['instances'] if i['part']==p],machining_in_assembly=True,**{'class':'standard' if p in CASE_IDS else 'special'}) for p,count in Counter(i['part'] for i in cfg['instances']).items()]
 dump(folder/'bom.json',bom);dump(folder/'machining.json',dict(assembly=ident,operations=ops,historical_joinery_verified=False,parts_stl='parts/*.stl; mm; assembled coordinates; no print clearances'))
 (folder/'README.md').write_text(f'''# {cfg['name']}

{len(shapes)}个实例；BOM为本轮建模清单，未核历史总件数。具体轴位未落实，未打印验证。

[总装]({ident}.FCStd) · [分层]({ident}-exploded.FCStd) · [STEP]({ident}.step) · [BOM](bom.json) · [加工记录](machining.json)

[逐案证据与缺口](../../docs/{cfg['research_doc']}) · [检查报告](../../reports/{ident}-independent-validation.json)

全部几何由FreeCAD原生草图、拉伸、放样与布尔特征创建。Assembly为原生装配，外链毛坯及可重算Part::Cut保存在Machining。切口是D级研究适配，不代表已掌握传统榫卯。外链模型必须连同models目录保存。

Layout.OutputScale独立控制1:20/1:10缩尺；ExplodeFen为兼容旧图录的字段名，值表示物理毫米分层间距，默认总装0、分层350。模板OutputScale只改变导出大小，几何历史参数单位为毫米。

源件下载为未加工模板；parts目录为加工后实例STL，保留总装坐标，无打印公差。

'''+ '\n'.join('- '+a for a in cfg['assumptions'])+'\n')
 for name in list(App.listDocuments()):App.closeDocument(name)
 print('BUILT',ident,len(shapes),len(ops),flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--parts',action='store_true');p.add_argument('--only',nargs='*');a=p.parse_args()
 if a.parts:templates(a.only)
 else:
  for i in a.only or ['ASM-006','ASM-007','ASM-008','ASM-009']:assembly(i)
