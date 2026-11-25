"""Reopen and independently check the whole-building research sources.

Intersections are reported, never silently machined into invented joinery.
"""
import json
import hashlib
import shutil
import tempfile
from pathlib import Path
from itertools import combinations
from build_models import App, Part, ROOT
import AssemblyApp
from build_buildings import dump


def bbox(shape):
    b=shape.optimalBoundingBox(False)
    return [b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax]


def sizes(shape):
    b=shape.BoundBox
    return [b.XLength,b.YLength,b.ZLength]


def open_model(folder):
    registry=json.loads((folder/'members.json').read_text())
    doc=App.openDocument(str(folder/(registry['variant']+'.FCStd')))
    doc.recompute()
    assert doc.Assembly.TypeId=='Assembly::AssemblyObject'
    assert doc.Params.Explode==0
    assert not [o.Name for o in doc.Objects if 'Invalid' in o.State or 'Error' in o.State]
    return doc,registry


def verify(folder):
    doc,reg=open_model(folder); ident=reg['variant']
    objects={m['id']:doc.getObject(m['object']) for m in reg['members']}
    assert len(objects)==len(reg['members'])
    for key,o in objects.items():
        assert o.Shape.isValid() and len(o.Shape.Solids)>0 and all(s.isClosed() and s.Volume>0 for s in o.Shape.Solids),key
        assert o.StableId==key and o.GeometryGrade in ['A','B','C','D'],key
    assert sum(key.startswith('COL_') for key in objects)==36
    assert len([o for o in doc.Objects if o.Name.startswith('Template_')])==8
    assert all(o.FullyConstrained for o in doc.Objects if o.TypeId=='Sketcher::SketchObject')
    # Saved high bracket positions must not be lost when adding explode expressions.
    assert objects['DG_X0_Y0'].Shape.BoundBox.ZMin>doc.Params.ColumnHeight*doc.Params.OutputScale*.9
    shapes={key:o.Shape.copy() for key,o in objects.items()}
    centres={key:o.Shape.BoundBox.Center for key,o in objects.items()}
    scale=doc.Params.OutputScale
    doc.Params.OutputScale=scale/2;doc.recompute()
    for key,o in objects.items():
        assert o.Shape.isValid(),('half-scale',key)
        assert abs(o.Shape.Volume*8/shapes[key].Volume-1)<1e-5,('volume scaling',key)
        assert all(abs(a*2-b)<1e-4 for a,b in zip(bbox(o.Shape),bbox(shapes[key]))),('coordinate scaling',key)
    doc.Params.OutputScale=scale;doc.recompute()
    # Parameter perturbation tests span/height/direction, not just a stored volume.
    tests=[]
    for parameter,delta,probe in [('MidBay',50,'MING_FOUR_X2'),('DepthBay',50,'GRASS_RU_X3_-1'),('RoofRise',100,'FORK_MAIN_X3_-1')]:
        old=getattr(doc.Params,parameter);oldbox=bbox(objects[probe].Shape)
        setattr(doc.Params,parameter,old+delta);doc.recompute()
        assert objects[probe].Shape.isValid()
        newbox=bbox(objects[probe].Shape)
        assert any(abs(a-b)>1e-5 for a,b in zip(oldbox,newbox)),(parameter,probe)
        tests.append(dict(parameter=parameter,delta_mm=delta,probe=probe,changed=True))
        setattr(doc.Params,parameter,old);doc.recompute()
    doc.Params.Explode=1;doc.recompute()
    for m in reg['members']:
        o=objects[m['id']];shift=o.Shape.BoundBox.Center-centres[m['id']]
        assert abs(shift.x)<1e-5 and abs(shift.y)<1e-5 and abs(shift.z-m['layer']*doc.Params.LayerSpacing*scale)<1e-4,m['id']
        assert abs(o.Shape.Volume-shapes[m['id']].Volume)<1e-3,m['id']
    doc.Params.Explode=0;doc.recompute()
    # Check all primary timber pairs; rafter tiling and schematic skin are separate.
    primary=[m for m in reg['members'] if m['layer'] in [0,2,3,4]]
    overlaps=[];candidates=0
    for a,b in combinations(primary,2):
        sa,sb=shapes[a['id']],shapes[b['id']]
        ba,bb=sa.BoundBox,sb.BoundBox
        if min(ba.XMax,bb.XMax)-max(ba.XMin,bb.XMin)<=1e-6 or min(ba.YMax,bb.YMax)-max(ba.YMin,bb.YMin)<=1e-6 or min(ba.ZMax,bb.ZMax)-max(ba.ZMin,bb.ZMin)<=1e-6:continue
        candidates+=1;v=sa.common(sb).Volume
        if v>1e-5:overlaps.append(dict(a=a['id'],b=b['id'],volume_at_output_scale_mm3=round(v,6),status='未加工交叠；需节点图复核，不是已核榫卯'))
    compound=Part.makeCompound(list(shapes.values()))
    result=dict(variant=ident,member_count=len(objects),native_assembly=True,self_contained_internal_links=True,
                source_sha256=hashlib.sha256((folder/(ident+'.FCStd')).read_bytes()).hexdigest(),
                all_saved_members_valid_closed=True,columns=36,bracket_families=8,source_scale=scale,
                bbox_at_output_scale_mm=bbox(compound),parameter_checks=tests,half_scale_coordinates_and_volumes=True,
                native_explosion_preserves_shapes=True,primary_timber_pair_count=len(primary)*(len(primary)-1)//2,
                broad_phase_candidates=candidates,positive_volume_primary_intersections=overlaps,
                collision_scope='全部柱额/明草栿/槫角梁之间。铺作内部、铺作接头、椽列和平闇围护交口尚未逐一检查；不是整殿零干涉认证。',
                historical_inventory_verified=False,historical_joinery_verified=False,structural_analysis=False,printed=False,
                schematic_roof_outline_requires_rebuild_after_historical_parameter_edits=True,
                arbitrary_parameter_ranges_verified=False)
    App.closeDocument(doc.Name)
    with tempfile.TemporaryDirectory(prefix='yingzao-building-') as tmp:
        copied=Path(tmp)/ident;shutil.copytree(folder,copied)
        reopened,rr=open_model(copied)
        assert len(rr['members'])==len(reg['members'])
        for m in rr['members']:assert reopened.getObject(m['object']).Shape.isValid()
        App.closeDocument(reopened.Name)
    result['moved_directory_reopen']=True
    dump(ROOT/'reports/buildings'/(ident+'-validation.json'),result)
    print('VERIFIED',ident,len(objects),'members;',len(overlaps),'unmachined primary intersections',flush=True)
    return shapes


if __name__=='__main__':
    cfg=json.loads((ROOT/'data/buildings/FG.json').read_text())
    variants={v['id']:verify(ROOT/'assemblies/buildings'/v['id']) for v in cfg['variants']}
    a,b=variants.values();assert set(a)==set(b)
    diffs=[]
    for key in a:
        changed=max(abs(x-y) for x,y in zip(bbox(a[key]),bbox(b[key])))>1e-4 or abs(a[key].Volume-b[key].Volume)>1e-4
        diffs.append(dict(id=key,changed=changed,left_bbox_mm=bbox(a[key]),right_bbox_mm=bbox(b[key]),left_volume_mm3=a[key].Volume,right_volume_mm3=b[key].Volume))
    dump(ROOT/'reports/buildings/FG-differences.json',dict(left='FG-2007',right='FG-TALK',stable_ids_match=True,members=diffs,
                                                        note='默认输出缩尺1:50下源模型比较；坐标或体积变化，不代表历史真实性优劣。'))
