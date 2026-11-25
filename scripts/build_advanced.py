"""Editable native FreeCAD research heads and a measured-building outline.

Run with FreeCAD bundled Python. Source facts and interpolations are separately
labelled in data/advanced-components.json and docs/advanced-components.md.
"""
import argparse
import json
from build_models import App, Part, Sketcher, ROOT, render


def expression(obj, prop, text):
    obj.setExpression(prop, text.replace('P.', 'Params.'))


def sketch(doc, name, points, plane='XZ', offset='0'):
    p=doc.Params
    factor='OutputScale' if hasattr(p,'OutputScale') else 'MmPerFen'
    scale=getattr(p,factor)
    obj=doc.addObject('Sketcher::SketchObject',name)
    coords=[tuple(float(eval(e,{'__builtins__':{}},{'P':p}))*scale for e in point) for point in points]
    for i,xy in enumerate(coords):
        q=coords[(i+1)%len(coords)]
        obj.addGeometry(Part.LineSegment(App.Vector(*xy,0),App.Vector(*q,0)),False)
    for i,point in enumerate(points):
        obj.addConstraint(Sketcher.Constraint('Coincident',i,2,(i+1)%len(points),1))
        for axis,v,e in zip(('X','Y'),coords[i],point):
            idx=obj.addConstraint(Sketcher.Constraint('Distance'+axis,i,1,v))
            if abs(v)>1e-9:expression(obj,f'Constraints[{idx}]',f'({e})*P.{factor}')
    if plane=='XZ':
        obj.Placement.Rotation=App.Rotation(App.Vector(1,0,0),90)
        thick='ThicknessMm' if hasattr(p,'OutputScale') else 'ThicknessFen'
        expression(obj,'Placement.Base.y',f'P.{thick}*P.{factor}/2')
    elif plane=='YZ':
        # Local x->global y, local y->global z, normal->global x.
        obj.Placement.Rotation=App.Rotation(App.Vector(1,1,1),120)
        expression(obj,'Placement.Base.x',f'({offset})*P.{factor}')
    else:expression(obj,'Placement.Base.z',f'({offset})*P.{factor}')
    doc.recompute()
    if not obj.FullyConstrained:raise ValueError(f'{name}: underconstrained')
    return obj


def extrusion(doc, section, name, length):
    obj=doc.addObject('Part::Extrusion',name)
    obj.Base=section;obj.DirMode='Normal';obj.Solid=True
    expression(obj,'LengthFwd',length);doc.recompute()
    return obj


def geometry(doc,spec):
    typ=spec['geometry']
    if typ in ('upper_ang','shoe_wedge'):
        bottom=lambda x:f'P.SeatFloorFen+(({x})-P.LowerBackFen)*P.RiseFen/P.RunFen'
        if typ=='upper_ang':
            pts=[('-P.BackReachFen',f'({bottom("-P.BackReachFen")})+P.BeamDepthFen'),('0',bottom('0')),('P.SeatStartFen',bottom('P.SeatStartFen')),('P.TipEndFen',bottom('P.SeatStartFen')),('P.TipEndFen','P.SeatLevelFen'),('P.SeatStartFen','P.SeatLevelFen')]
        else:
            front='P.FirstJumpFen+P.LowerHalfFen'
            pts=[('P.LowerBackFen','P.SeatFloorFen'),(front,'P.SeatFloorFen')]
            for i in range(1,4):
                t=i/3
                pts.append((f'({front})+(P.SeatStartFen-({front}))*{t}',f'P.SeatFloorFen+P.RollDropFen*{t*t}'))
            pts.append(('P.SeatStartFen',bottom('P.SeatStartFen')))
        section=sketch(doc,'NodeAngSide' if typ=='upper_ang' else 'ThreePetalShoeSide',pts)
        return extrusion(doc,section,'NodeUpperAng' if typ=='upper_ang' else 'NodeShoe','P.ThicknessFen*P.MmPerFen')
    elif typ=='flat_ang':
        section=sketch(doc,'HeadSide',[('0','0'),('P.LengthFen','0'),('P.LengthFen','P.HeightFen'),('0','P.TipFen')])
    elif typ=='ridged_ang':
        sections=[]
        for i in range(9):
            t=i/8
            edge=f'P.TipFen+(P.HeightFen-P.TipFen-P.RidgeFen)*{t}-4*P.ConcavityFen*{t*(1-t)}'
            centre=f'({edge})+P.RidgeFen*{t}'
            # At tip use collinear centre point to keep all sections five-sided.
            points=[('-P.ThicknessFen/2','0'),('P.ThicknessFen/2','0'),('P.ThicknessFen/2',edge),('0',centre),('-P.ThicknessFen/2',edge)]
            sections.append(sketch(doc,f'HeadSection{i}',points,'YZ',f'P.LengthFen*{t}'))
        obj=doc.addObject('Part::Loft','FacetedConcavityAndRidge');obj.Sections=sections;obj.Solid=True;obj.Ruled=True
        doc.recompute();return obj
    elif typ=='shuatou':
        section=sketch(doc,'HeadSide',[('0','P.BottomLiftFen'),('P.BevelFen','0'),('P.LengthFen','0'),('P.LengthFen','P.HeightFen'),('P.PlatformFen','P.HeightFen-P.TopDropFen'),('0','P.HeightFen-P.TopDropFen-P.PlatformDropFen')])
    elif typ=='huatozi':
        section=sketch(doc,'TwoPetals',[('0','P.RollDropFen'),('P.PetalFen','P.RollDropFen/4'),('2*P.PetalFen','0'),('P.LengthFen','0'),('P.LengthFen','P.HeightFen'),('0','P.HeightFen')])
    elif typ=='pin':
        section=sketch(doc,'PinSection',[('-P.WidthFen/2','-P.ThicknessFen/2'),('P.WidthFen/2','-P.ThicknessFen/2'),('P.WidthFen/2','P.ThicknessFen/2'),('-P.WidthFen/2','P.ThicknessFen/2')],'XY')
        return extrusion(doc,section,'StraightPin','P.LengthFen*P.MmPerFen')
    elif typ=='fengguosi':
        a='P.TenonLengthMm';b=f'{a}+P.ShoulderMm';c=f'{b}+P.RearBodyMm';d=f'{c}+P.NotchWidthMm'
        pts=[('0','P.HeightMm*.405'),(a,'P.HeightMm*.405'),(a,'P.HeightMm/7'),(b,'P.HeightMm/7'),(b,'0'),(c,'0'),(c,'P.NotchHeightMm'),(d,'P.NotchHeightMm'),(d,'0'),('P.LengthMm','0'),('P.LengthMm','P.HeightMm/21'),('P.LengthMm-510','P.HeightMm/2'),(d,'P.HeightMm*.81'),(c,'P.HeightMm'),(b,'P.HeightMm'),(b,'P.HeightMm*5/6'),(a,'P.HeightMm*5/6'),(a,'P.HeightMm*.405+P.TenonHeightMm'),('0','P.HeightMm*.405+P.TenonHeightMm')]
        section=sketch(doc,'MeasuredEnvelopeInterpretedProfile',pts)
        return extrusion(doc,section,'OutlineOnly','P.ThicknessMm*P.OutputScale')
    else:raise ValueError(typ)
    obj=extrusion(doc,section,'HeadBlank','P.ThicknessFen*P.MmPerFen')
    if typ=='shuatou':
        for sign,name in [(1,'Left'),(-1,'Right')]:
            pts=[('0',f'{sign}*P.CoreWidthFen/2'),('P.BevelFen',f'{sign}*P.ThicknessFen/2'),('0',f'{sign}*P.ThicknessFen/2')]
            tool=extrusion(doc,sketch(doc,name+'Cheek',pts,'XY','-1'),name+'CheekTool','(P.HeightFen+2)*P.MmPerFen')
            cut=doc.addObject('Part::Cut','Trim'+name);cut.Base=obj;cut.Tool=tool;cut.Refine=True;doc.recompute();obj=cut
    return obj


def verify(doc,obj):
    doc.recompute()
    if any('Error' in o.State or 'Invalid' in o.State for o in doc.Objects):raise ValueError('feature error')
    shape=obj.Shape
    assert shape.isValid() and len(shape.Solids)==1 and shape.Solids[0].isClosed() and shape.Volume>0
    assert all(o.FullyConstrained for o in doc.Objects if o.TypeId=='Sketcher::SketchObject')


def card(s):
    ident=s['id']
    lines=[f"# {ident} {s['name']}",'',f"版本0.1.0；{s['status']}；尚未打印验证。",'',f"资产类别：{s['asset_class']}；体系：{s['tradition']}。",f"范围：{s['geometry_scope']}。",'',f"[FreeCAD 源件]({ident}.FCStd) · [STEP](../../exports/{ident}/{ident}.step) · [STL](../../exports/{ident}/{ident}.stl) · [四视图](../../previews/{ident}/views.png)",'',f"证据：{s['evidence']}；定位：{s['source_pages']}。"]
    lines += [f"- [{ref['title']}]({ref['url']})" for ref in s['source_references']]
    lines += ['','## 参数和已验证规格','','打开 Params 修改后重计算；没有脚本依赖的自定义几何。下列已验证值为离散检查点，尚未认证任意连续区间或新的历史规格。','',s['scale_note'],'','| 参数 | 默认值 | 单位 | 已验证值 | 含义与依据 |','| --- | --- | --- | --- | --- |']
    for k,v in s['parameters'].items():lines.append(f"| `{k}` / {v['label']} | {v['value']} | {v['unit']} | {', '.join(map(str,v['validated_values']))} | {v['description']} |")
    lines+=['',('本节点验证S/M缩尺及RiseFen=25/30的斜度变化。派生包络尺寸由表达式计算；两件共享参数需同步，不将这些检查点认定为历史形制规格。' if s.get('research_doc') else '同一形制的尺寸规格与输出缩尺分别管理。昂栓宽4与5是文献范围内的两种宽度规格；其他厚度、棱高等变化仅验证参数驱动，不自动认定为历史规格。'),'',s['axes'],'','## 推定与省略','']
    lines += ['- '+note for note in s['assumptions']]
    lines += ['','## 检查','','保存后重开，在两种输出尺度和关键形制参数检查点重计算；BRep、封闭实体、草图约束、STEP重读及STL闭合见 [独立报告](../../reports/advanced-independent-validation.json)。','研究草模的几何有效性不代表历史形制、木工配合或承载已经验证。建模依据及下一步见 [第二批研究](../../docs/advanced-components.md)。','']
    if s.get('research_doc'):
        lines += ['', '[具体节点研究](../../docs/'+s['research_doc']+')；共享出跳与斜度变化需同时调整两件。表达式派生参数在属性编辑器中只读。', '']
    return '\n'.join(lines)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--only',nargs='*');args=parser.parse_args()
    specs=json.loads((ROOT/'data/advanced-components.json').read_text())
    if args.only:
        assert set(args.only)<={s['id'] for s in specs}, 'Unknown IDs'
        specs=[s for s in specs if s['id'] in args.only]
    from parameter_rules import validate_parameters
    for s in specs:validate_parameters(s)
    for s in specs:
        ident=s['id'];doc=App.newDocument(ident.replace('-','_'));doc.Label=f"{ident} {s['name']} [{s['status']}]"
        p=doc.addObject('App::FeaturePython','Params')
        for k,v in s['parameters'].items():p.addProperty('App::PropertyFloat',k,'Dimensions',v['description']);setattr(p,k,v['value'])
        for k,v in s['parameters'].items():
            if v.get('expression'):
                expression(p,k,v['expression']);p.setEditorMode(k,1)
        doc.recompute()
        for k,v in [('ComponentID',ident),('ModelVersion',s['version']),('AssetClass',s['asset_class']),('Status',s['status']),('Tradition',s['tradition']),('GeometryScope',s['geometry_scope']),('Evidence',s['evidence']),('Assumptions','\n'.join(s['assumptions']))]:p.addProperty('App::PropertyString',k,'Evidence');setattr(p,k,v)
        result=geometry(doc,s);result.Label=f"{ident} {s['name']}"
        verify(doc,result)
        for o in doc.Objects:
            if 'Visibility' in o.PropertiesList:o.Visibility=False
        result.Visibility=True
        folder=ROOT/'models'/ident;out=ROOT/'exports'/ident;preview=ROOT/'previews'/ident
        for d in (folder,out,preview):d.mkdir(parents=True,exist_ok=True)
        doc.saveAs(str(folder/f'{ident}.FCStd'))
        result.Shape.exportStep(str(out/f'{ident}.step'))
        step=out/f'{ident}.step';step.write_text('\n'.join(line.rstrip() for line in step.read_text().splitlines())+'\n')
        import MeshPart
        mesh=MeshPart.meshFromShape(Shape=result.Shape,LinearDeflection=.06,AngularDeflection=.15,Relative=False)
        assert mesh.isSolid();mesh.write(str(out/f'{ident}.stl'))
        render(result.Shape,preview/'views.png',f"{ident} | {s['english']} | RESEARCH")
        (folder/'README.md').write_text(card(s))
        App.closeDocument(doc.Name);print('BUILT',ident,flush=True)


if __name__=='__main__':main()
