"""Native parameter templates and in-assembly machining for three research dougong.

Unmachined FCStd templates remain reusable. Actual component geometry is the
native Cut dependency tree in each assembly; no BRep snapshots or proxies.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from build_models import App, Part, ROOT, profile, expr, box, make_gong, render
from build_doukou import export_step, loaded
import AssemblyApp
import MeshPart

REGISTRY=ROOT/'data/complex-components.json'


def valid(shape):
    return not shape.isNull() and shape.isValid() and len(shape.Solids)==1 and shape.Solids[0].isClosed() and shape.Volume>1e-6


def stock_geometry(doc,s):
    kind=s['geometry'];p=doc.Params
    if kind=='hua':return make_gong(doc,{'id':'GONG-001'})
    if kind=='box':return box(doc,'Stock','P.LengthFen','P.ThicknessFen','P.HeightFen','-P.LengthFen/2','-P.ThicknessFen/2','0')
    if kind=='pin':return box(doc,'Pin','P.WidthFen','P.ThicknessFen','P.LengthFen','-P.WidthFen/2','-P.ThicknessFen/2','0')
    if kind=='ang':
        pts=[('-P.BodyProjectionFen','P.SlopeRatio*P.BodyProjectionFen'),('0','0'),('P.HeadFen','0'),('P.HeadFen','P.TipFen'),('P.SeatHalfFen','P.HeightFen'),('-P.SeatHalfFen','P.HeightFen'),('-P.SeatHalfFen','P.HeightFen+P.SlopeRatio*P.SeatHalfFen'),('-P.BodyProjectionFen','P.HeightFen+P.SlopeRatio*P.BodyProjectionFen')]
    elif kind=='composite':
        rear='P.FrontFen-P.LengthFen'
        pts=[(rear,'P.RollDropFen'),(f'{rear}+4','P.RollDropFen*4/9'),(f'{rear}+8','P.RollDropFen/9'),(f'{rear}+12','0'),('P.FrontFen-8','0'),('P.FrontFen-4','P.RollDropFen/4'),('P.FrontFen','P.RollDropFen'),('P.FrontFen','P.HeightFen'),(rear,'P.HeightFen')]
    elif kind=='shuatou':
        pts=[('-P.RearFen','0'),('P.FrontFen-P.BevelFen','0'),('P.FrontFen','P.BottomLiftFen'),('P.FrontFen','P.HeightFen-P.TopDropFen-P.PlatformDropFen'),('P.FrontFen-P.PlatformFen','P.HeightFen-P.TopDropFen'),('0','P.HeightFen'),('-P.RearFen','P.HeightFen')]
    else:raise ValueError(kind)
    section=profile(doc,'SideProfile',pts,vertical=True)
    solid=doc.addObject('Part::Extrusion','Stock');solid.Base=section;solid.DirMode='Normal';solid.Solid=True
    expr(solid,'LengthFwd','P.ThicknessFen*P.MmPerFen');doc.recompute();return solid


def template_card(s):
    i=s['id'];rows=[f"# {i} {s['name']}",'',f"FreeCAD参数模板，版本0.1.0。类别：{s['asset_class']}。未打印验证。",'',f"[FCStd]({i}.FCStd) · [STEP](../../exports/{i}/{i}.step) · [STL](../../exports/{i}/{i}.stl) · [四视图](../../previews/{i}/views.png)",'','装配下载及逐件STL为加工后的实例；本页单件是未加工模板，不能混淆。','',f"证据：{s['evidence']}；{s['source_pages']}。",'','| 参数 | 默认 | 单位 | 依据与含义 |','| --- | --- | --- | --- |']
    for k,v in s['parameters'].items():rows.append(f"| `{k}` / {v['label']} | {v['value']} | {v['unit']} | {v['description']} |")
    rows+=['','在Params修改并重计算；原生草图完全约束。RollCount为拓扑只读。只验证默认形制、1/2 mm/材分及一个几何扰动点；不认证任意参数区间。身长120/240/150/270/170、昂栓80/95/115、暗栔46/76、衬方90/120分别用命名规格登记，保留同族参数及生成规则。','',s['axes'],'','## 解释与省略','']+['- '+t for t in s['assumptions']]
    rows+=['','[研究、数量与加工边界](../../docs/assemblies/complex-dougong.md)；[模板检查](../../reports/complex-templates-validation.json)。','']
    return '\n'.join(rows)


def build_templates():
    reports=[]
    from parameter_rules import validate_parameters
    specs=json.loads(REGISTRY.read_text())
    for s in specs:validate_parameters(s)
    for s in specs:
        if s.get('shared_template'):
            from shared_templates import rebuild_variant
            reports.append(rebuild_variant(s['id']));continue
        i=s['id'];doc=App.newDocument(i.replace('-','_'));doc.Label=i+' '+s['name'];p=doc.addObject('App::FeaturePython','Params')
        for k,v in s['parameters'].items():
            p.addProperty('App::PropertyInteger' if k=='RollCount' else 'App::PropertyFloat',k,'Dimensions',v['description']);setattr(p,k,v['value'])
            if k=='RollCount':p.setEditorMode(k,1)
        for k,v in [('ModelVersion','0.1.0'),('ComponentID',i),('AssetClass',s['asset_class']),('Evidence',s['evidence']),('Assumptions','\n'.join(s['assumptions']))]:p.addProperty('App::PropertyString',k,'Evidence');setattr(p,k,v)
        final=stock_geometry(doc,s);assert valid(final.Shape),i
        for o in doc.Objects:
            if 'Visibility' in o.PropertiesList:o.Visibility=False
        final.Visibility=True;final.Label=s['name']+'（未加工模板）'
        folder=ROOT/'models'/i;out=ROOT/'exports'/i;preview=ROOT/'previews'/i
        for f in [folder,out,preview]:f.mkdir(parents=True,exist_ok=True)
        doc.saveAs(str(folder/f'{i}.FCStd'));App.closeDocument(doc.Name)
        doc=App.openDocument(str(folder/f'{i}.FCStd'));p=doc.Params;final=next(o for o in doc.Objects if 'Shape' in o.PropertiesList and 'Visibility' in o.PropertiesList and o.Visibility)
        cases=[]
        for scale in [1,2]:
            p.MmPerFen=scale;doc.recompute();assert valid(final.Shape),i
            assert all(o.FullyConstrained for o in doc.Objects if o.TypeId=='Sketcher::SketchObject')
            b=final.Shape.BoundBox;cases.append(dict(mm_per_fen=scale,bbox_mm=[b.XLength,b.YLength,b.ZLength],volume_mm3=final.Shape.Volume))
        for a,b in zip(cases[1]['bbox_mm'],cases[0]['bbox_mm']):assert abs(a-2*b)<1e-5
        key='BodyProjectionFen' if hasattr(p,'BodyProjectionFen') else 'LengthFen' if hasattr(p,'LengthFen') else 'RearFen'
        original=getattr(p,key);setattr(p,key,original+4);doc.recompute();assert valid(final.Shape)
        variation_volume=final.Shape.Volume;setattr(p,key,original);doc.recompute();assert abs(variation_volume-final.Shape.Volume)>1e-4
        export_step(final.Shape,out/f'{i}.step')
        mesh=MeshPart.meshFromShape(Shape=final.Shape,LinearDeflection=.1,AngularDeflection=.2,Relative=False);assert mesh.isSolid();mesh.write(str(out/f'{i}.stl'))
        step=Part.read(str(out/f'{i}.step'));assert valid(step) and abs(step.Volume-final.Shape.Volume)<1e-3
        render(final.Shape,preview/'views.png',i+' | PARAMETRIC STOCK | 2 mm/fen')
        (folder/'README.md').write_text(template_card(s))
        reports.append(dict(id=i,reopened_cases=cases,perturbed_parameter=key,perturbation=4,fully_constrained=True,step_valid=True,stl_closed=True,printed=False))
        App.closeDocument(doc.Name);print('TEMPLATE',i,flush=True)
    (ROOT/'reports/complex-templates-validation.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2)+'\n')


def aabb_overlap(a,b):
    x,y=a.BoundBox,b.BoundBox
    return min(x.XMax,y.XMax)>max(x.XMin,y.XMin)+1e-7 and min(x.YMax,y.YMax)>max(x.YMin,y.YMin)+1e-7 and min(x.ZMax,y.ZMax)>max(x.ZMin,y.ZMin)+1e-7


def build_assembly(ident):
    cfg=json.loads((ROOT/'data/assemblies'/f'{ident}.json').read_text())
    folder=ROOT/'assemblies'/ident;folder.mkdir(parents=True,exist_ok=True)
    sources={part:loaded(part) for part in sorted({i['part'] for i in cfg['instances']})}
    doc=App.newDocument(ident.replace('-','_'));doc.Label=cfg['name'];doc.saveAs(str(folder/f'{ident}.FCStd'))
    root=doc.addObject('Assembly::AssemblyObject','Assembly');root.Type='Assembly';root.Label=cfg['name']
    group=doc.addObject('App::DocumentObjectGroup','Machining');group.Label='原生毛坯与装配加工（装配状态固定）'
    layout=doc.addObject('App::FeaturePython','Layout')
    for k,v in [('MmPerFen',2),('ExplodeFen',0)]:layout.addProperty('App::PropertyFloat',k,'Display');setattr(layout,k,v)
    layout.addProperty('App::PropertyFloat','SideReliefFen','Joinery','计心昂身两侧各深一材分，位置为本轮解释');layout.SideReliefFen=1
    finals={};joints=[];raws={};ordered=sorted(cfg['instances'],key=lambda i:(i['priority'],i['id']))
    for item in ordered:
        i=item['id'];source,stock=sources[item['part']]
        raw=doc.addObject('App::Link','Raw_'+i);raw.setLink(stock);raw.LinkTransform=True;raw.Label=item['name']+' 毛坯';group.addObject(raw)
        raw.LinkPlacement=App.Placement(App.Vector(),App.Rotation(App.Vector(0,0,1),item['rotation_z']))
        raw.setExpression('Scale',f'Layout.MmPerFen/{source.Name}#Params.MmPerFen')
        for axis in ['x','y','z']:raw.setExpression(f'LinkPlacement.Base.{axis}',f'({item[axis]})*Layout.MmPerFen')
        raws[i]=raw
    doc.recompute()
    for item in ordered:
        i=item['id'];raw=raws[i];source=sources[item['part']][0]
        current=raw;start_volume=raw.Shape.Volume;cut_count=0
        for partner,owner in finals.items():
            if not aabb_overlap(current.Shape,owner.Shape):continue
            overlap=current.Shape.common(owner.Shape).Volume
            if overlap<1e-6:continue
            candidate=current.Shape.cut(owner.Shape)
            if not valid(candidate):
                raise RuntimeError(f'{ident}/{i} cut by {partner}: {len(candidate.Solids)} solids; overlap {overlap:.6f}')
            cut=doc.addObject('Part::Cut',f'Cut_{i}_{cut_count}');cut.Base=current;cut.Tool=owner;cut.Refine=True;cut.Label=f'{item["name"]} / 与{partner}适配切口';group.addObject(cut);doc.recompute()
            assert valid(cut.Shape),(ident,i,partner)
            joints.append(dict(instance=i,partner=partner,feature=cut.Name,removed_volume_mm3=overlap));current=cut;cut_count+=1
        if item['role']=='下昂':
            # Opposed one-fen side reliefs let the chengfang retain continuous
            # cheeks. This explicit partial-depth joint avoids severing either
            # longitudinal member with a full-width subtraction.
            ref=f'{source.Name}#Params'
            for target in cfg.get('relief_targets',['ChenFang']):
                for side in [-1,1]:
                    band=doc.addObject('Part::Box',f'SideBand_{i}_{target}_{"L" if side<0 else "R"}');group.addObject(band)
                    dimensions={'Length':f'({ref}.BodyProjectionFen+{ref}.HeadFen+2)*Layout.MmPerFen',
                                'Width':'Layout.SideReliefFen*Layout.MmPerFen',
                                'Height':f'({ref}.HeightFen+{ref}.SlopeRatio*{ref}.BodyProjectionFen+2)*Layout.MmPerFen',
                                'Placement.Base.x':f'({item["x"]}-{ref}.BodyProjectionFen-1)*Layout.MmPerFen',
                                'Placement.Base.y':f'(-{ref}.ThicknessFen/2)*Layout.MmPerFen' if side<0 else f'({ref}.ThicknessFen/2-Layout.SideReliefFen)*Layout.MmPerFen',
                                'Placement.Base.z':f'({item["z"]}-1)*Layout.MmPerFen'}
                    for key,e in dimensions.items():band.setExpression(key,e)
                    doc.recompute()
                    tool=doc.addObject('Part::Common',f'SideReliefTool_{i}_{target}_{"L" if side<0 else "R"}');tool.Base=raws[target];tool.Tool=band;tool.Refine=True;group.addObject(tool);doc.recompute()
                    overlap=current.Shape.common(tool.Shape).Volume
                    if overlap>1e-6:
                        candidate=current.Shape.cut(tool.Shape);assert valid(candidate),(i,'side relief')
                        cut=doc.addObject('Part::Cut',f'SideRelief_{i}_{target}_{"L" if side<0 else "R"}');cut.Base=current;cut.Tool=tool;cut.Refine=True;group.addObject(cut);doc.recompute()
                        joints.append(dict(instance=i,partner=target+' / opposed one-fen relief',feature=cut.Name,removed_volume_mm3=overlap));current=cut;cut_count+=1
        fixed=doc.addObject('Part::Compound','Machined_'+i);fixed.Links=[current];fixed.Label=item['name']+' 加工结果';group.addObject(fixed);doc.recompute();assert valid(fixed.Shape),i
        if fixed.Shape.Volume<.12*start_volume:raise RuntimeError(f'{i}: excessive removal')
        finals[i]=fixed
        shown=root.newObject('App::Link',i);shown.setLink(fixed);shown.LinkTransform=True;shown.Label=item['name']
        shown.setExpression('LinkPlacement.Base.z',f'Layout.ExplodeFen*{item["layer"]}*Layout.MmPerFen')
        print(ident,i,'cuts',cut_count,flush=True)
    doc.recompute()
    for o in doc.Objects:
        if 'Visibility' in o.PropertiesList:o.Visibility=False
    root.Visibility=True
    for item in cfg['instances']:doc.getObject(item['id']).Visibility=True
    doc.save()
    shapes=[doc.getObject(i['id']).Shape for i in cfg['instances']];joined=Part.makeCompound(shapes)
    export_step(joined,folder/f'{ident}.step')
    stls=folder/'parts';stls.mkdir(exist_ok=True)
    for item in cfg['instances']:
        mesh=MeshPart.meshFromShape(Shape=finals[item['id']].Shape,LinearDeflection=.12,AngularDeflection=.2,Relative=False)
        assert mesh.isSolid();mesh.write(str(stls/f'{item["id"]}.stl'))
    preview=ROOT/'previews'/ident;preview.mkdir(parents=True,exist_ok=True)
    render(joined,preview/'assembled.png',ident+' | '+str(cfg['puzuo'])+' puzuo | RESEARCH ASSEMBLY')
    layout.ExplodeFen=cfg['exploded_step_fen'];doc.recompute()
    render(Part.makeCompound([doc.getObject(i['id']).Shape for i in cfg['instances']]),preview/'exploded.png',ident+' | EXPLODED MACHINED INSTANCES')
    doc.saveAs(str(folder/f'{ident}-exploded.FCStd'))
    metadata={s['id']:s for s in json.loads(REGISTRY.read_text())+json.loads((ROOT/'data/components.json').read_text())}
    bom=[]
    for part,count in Counter(i['part'] for i in cfg['instances']).items():
        path=ROOT/'models'/part/f'{part}.FCStd'
        bom.append(dict(part=part,quantity=count,source=str(path.relative_to(ROOT)),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),instances=[i['id'] for i in cfg['instances'] if i['part']==part],machining_in_assembly=True,**{'class':'standard' if '标准构件' in metadata[part]['asset_class'] else 'special'}))
    (folder/'bom.json').write_text(json.dumps(bom,ensure_ascii=False,indent=2)+'\n')
    (folder/'machining.json').write_text(json.dumps(dict(assembly=ident,operations=joints,stock_geometry='models/<id>/<id>.FCStd',machined_geometry='Machined_<instance> in assembly FCStd',parts_stl='parts/<instance>.stl; mm; assembled coordinates'),ensure_ascii=False,indent=2)+'\n')
    (folder/'README.md').write_text(f'''# {ident} {cfg['name']}

版本0.1.0，补间重栱计心数字研究装配。{len(cfg['instances'])}实例：{sum(cfg['source_inventory'].values())}件对应栱枓清单，另有{sum(i['context'] for i in cfg['instances'])}段方材展示。尚未打印验证。

[FreeCAD总装]({ident}.FCStd) · [分层]({ident}-exploded.FCStd) · [STEP]({ident}.step) · [BOM](bom.json) · [原生加工记录](machining.json)

[资料、数量和解释](../../docs/assemblies/complex-dougong.md) · [独立验证](../../reports/{ident}-independent-validation.json)

在FreeCAD打开总装，Assembly下是加工后实例；Machining组保留每件原生毛坯外链和Part::Cut加工树。原件模板仍在../../models。必须保留全部目录依赖。

Layout.MmPerFen控制缩尺（默认2，另验1），ExplodeFen控制分层（默认0、分层12）。加工始终在总装坐标中计算，分层只移动最终结果，不会让加工孔口消失。改变模板尺寸需重新检查整个装配。

每实例加工后STL在parts/，单位毫米，保留总装坐标；切片时需各件移至打印平台。这些是研究导出，没有打印公差与实物配合验证。独立模型下载是未加工模板，不能代替装配内加工后的形状。

数量对照匹配不等于传统空间位置、榫卯和受力已核定；长昂身的投影解释、斜率、原生适配切口、左右方材截段的限制见研究文档。未含柱身、屋架、压昂尾和连续枋中央交口。

![总装](../../previews/{ident}/assembled.png)
![分层](../../previews/{ident}/exploded.png)

复现：FreeCAD内置Python运行scripts/build_complex.py --only {ident}，再运行scripts/validate_complex.py --only {ident}。模板先运行scripts/build_complex.py --parts；网页最后运行scripts/export_web.py。
''')
    for name in list(App.listDocuments()):App.closeDocument(name)
    print('BUILT',ident,'instances',len(shapes),'native cuts',len(joints),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--parts',action='store_true');parser.add_argument('--only',nargs='*');args=parser.parse_args()
    if args.parts:build_templates()
    else:
        for ident in args.only or ['ASM-003','ASM-004','ASM-005']:build_assembly(ident)
