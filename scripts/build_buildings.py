"""Native FreeCAD whole-building research models, not verified joinery.

Run with FreeCAD's bundled Python. Every displayed solid is a saved native
feature or an internal App::Link; no browser-side architecture is generated.
"""
import json
import math
from pathlib import Path
from build_models import App, Part, ROOT, profile, expr
import AssemblyApp

DATA = ROOT / 'data/buildings/FG.json'
LAYERS = ['柱与柱额', '铺作类型研究', '明栿与天花承托', '草栿与山面梁架', '槫与角梁', '椽列', '平闇与门窗', '围护示意']


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


class Building:
    def __init__(self, config, version):
        self.config, self.version = config, version
        self.doc = App.newDocument(version['id'].replace('-', '_'))
        self.doc.Label = config['name'] + ' · ' + version['name']
        self.p = self.doc.addObject('App::FeaturePython', 'Params')
        for key, v in version['parameters'].items():
            self.p.addProperty('App::PropertyFloat', key, 'Historical_mm', v['description'])
            setattr(self.p, key, v['value'])
        for key, e in {
            'MmPerFen': 'OutputScale', 'ThicknessFen': 'MaterialWidth',
            'HallWidth': '2*EndBay+5*MidBay', 'HallDepth': '4*DepthBay',
            'RoofHalfY': '2*DepthBay+Reach', 'RoofHalfX': 'HallWidth/2+Reach',
            'RidgeHalf': '1.5*MidBay+RidgeExtension',
            'EaveZ': 'ColumnHeight+BracketHeight',
            'RidgeZ': 'EaveZ+RoofRise',
            'GrassZ': 'EaveZ+90*Fen',
            'UpperZ': 'RidgeZ-RoofRise*DepthBay/2/RoofHalfY-UpperFold',
        }.items():
            self.p.addProperty('App::PropertyFloat', key, 'Derived')
            self.p.setExpression(key, self.formula(e))
        self.p.addProperty('App::PropertyString', 'AssetClass', 'Evidence'); self.p.AssetClass = '专用模型'
        self.p.addProperty('App::PropertyString', 'ResearchScope', 'Evidence')
        self.p.setExpression('PurlinStep','Params.DepthBay/2');self.p.setEditorMode('PurlinStep',1)
        self.p.ResearchScope = '规整研究解释；未核榫卯；不是现状/唐代原状认证；按data/buildings/FG.json查逐参数出处'
        for key,value in [('Explode',0),('LayerSpacing',1500)]:
            self.p.addProperty('App::PropertyFloat',key,'Display');setattr(self.p,key,value)
        self.root = self.doc.addObject('Assembly::AssemblyObject', 'Assembly')
        self.root.Type = 'Assembly'; self.root.Label = self.doc.Label
        self.groups = []
        for i, label in enumerate(LAYERS):
            g = self.doc.addObject('App::DocumentObjectGroup', f'Layer{i}')
            g.Label = label; self.root.addObject(g); self.groups.append(g)
        self.construction = self.doc.addObject('App::DocumentObjectGroup', 'Construction')
        self.members, self.prototypes = [], {}

    @staticmethod
    def formula(e):
        import re
        return re.sub(r'\b([A-Z][A-Za-z0-9]*)\b', r'Params.\1', str(e))

    def set(self, obj, prop, e, scaled=True):
        obj.setExpression(prop, f'({self.formula(e)})' + ('*Params.OutputScale' if scaled else ''))

    def raw_box(self, ident, length, width, height, x, y, z):
        o = self.doc.addObject('Part::Box', ident)
        for k, e in [('Length', length), ('Width', width), ('Height', height), ('Placement.Base.x', x), ('Placement.Base.y', y), ('Placement.Base.z', z)]:
            self.set(o, k, e)
        self.construction.addObject(o)
        return o

    def member(self, obj, ident, name, layer, geometry='D', sources=None, notes='', gaps=None):
        self.groups[layer].addObject(obj); obj.Label = name
        for key, value in [('StableId', ident), ('GeometryGrade', geometry), ('DimensionGrade', '混合B/C/D；逐参数查FG.json'),
                           ('EvidenceSources', ' / '.join(sources or ['BFG-LIANG', self.version['basis']])),
                           ('EvidenceNotes', notes or '文献结构关系；截面/层位/重复形状与接头为本项目推断，未核榫卯。'),
                           ('GapIds', ','.join(gaps or ['G02', 'G04', 'G05'])), ('AssetClass', '专用模型')]:
            obj.addProperty('App::PropertyString', key, 'Evidence'); setattr(obj, key, value)
        self.members.append(dict(id=ident, object=obj.Name, name=name, layer=layer, geometryGrade=geometry,
                                 dimensionGrade='混合B/C/D', sources=sources or ['BFG-LIANG', self.version['basis']],
                                 notes=obj.EvidenceNotes, gaps=gaps or ['G02', 'G04', 'G05']))
        return obj

    def box(self, ident, name, layer, length, width, height, x, y, z, **meta):
        return self.member(self.raw_box(ident, length, width, height, x, y, z), ident, name, layer, **meta)

    def beam(self, ident, name, layer, a, b, width='BeamWidth', height='BeamHeight', moon_span=None, **meta):
        # A centered native stock, rotated by native expression around X cross d.
        # This aligns X to the endpoint vector without a Python geometry proxy.
        dx, dy, dz = [f'(({v})-({u}))' for u, v in zip(a, b)]
        length = f'sqrt({dx}^2+{dy}^2+{dz}^2)'
        if moon_span:
            pts=[(-.5,-.15),(-.35,-.4),(-.15,-.5),(.15,-.5),(.35,-.4),(.5,-.15),(.5,.1),(.35,.4),(.15,.5),(-.15,.5),(-.35,.4),(-.5,.1)]
            coords=[(self.formula(f'{x}*({moon_span})').replace('Params.','P.'),self.formula(f'{z}*({height})').replace('Params.','P.')) for x,z in pts]
            sk=profile(self.doc,ident+'_MoonProfile',coords,vertical=True)
            self.set(sk,'Placement.Base.y',f'({width})/2')
            self.construction.addObject(sk)
            stock=self.doc.addObject('Part::Extrusion',ident+'_Stock');stock.Base=sk;stock.DirMode='Normal';stock.Solid=True
            self.set(stock,'LengthFwd',width);self.construction.addObject(stock)
        else:
            stock = self.raw_box(ident + '_Stock', length, width, height, f'-({length})/2', f'-({width})/2', f'-({height})/2')
        o = self.doc.addObject('Part::Compound', ident); o.Links = [stock]
        for axis, u, v in zip('xyz', a, b): self.set(o, 'Placement.Base.' + axis, f'(({u})+({v}))/2')
        for axis, e in [('x', '0'), ('y', f'-{dz}+1e-12'), ('z', dy)]: self.set(o, 'Placement.Rotation.Axis.' + axis, e, False)
        self.set(o, 'Placement.Rotation.Angle', f'acos({dx}/({length}))', False)
        return self.member(o, ident, name, layer, **meta)

    def round(self, ident, name, layer, a, b, radius, top_radius=None, **meta):
        dx, dy, dz = [f'(({v})-({u}))' for u, v in zip(a, b)]
        length = f'sqrt({dx}^2+{dy}^2+{dz}^2)'
        o = self.doc.addObject('Part::Cone' if top_radius else 'Part::Cylinder', ident)
        self.set(o, 'Height', length)
        if top_radius:
            self.set(o, 'Radius1', radius); self.set(o, 'Radius2', top_radius)
        else: self.set(o, 'Radius', radius)
        for axis, e in zip('xyz', a): self.set(o, 'Placement.Base.' + axis, e)
        for axis, e in [('x', f'-{dy}+1e-12'), ('y', dx), ('z', '0')]: self.set(o, 'Placement.Rotation.Axis.' + axis, e, False)
        self.set(o, 'Placement.Rotation.Angle', f'acos({dz}/({length}))', False)
        return self.member(o, ident, name, layer, **meta)

    def bracket_template(self, kind):
        if kind in self.prototypes: return self.prototypes[kind]
        bits = []
        def block(name, l, w, h, x, y, z):
            o = self.raw_box('T_' + kind + '_' + name, l, w, h, x, y, z); bits.append(o)
        block('Root', '28*Fen', '28*Fen', '15*Fen', '-14*Fen', '-14*Fen', '0')
        outer = kind.startswith('O')
        corner = kind.endswith('Corner')
        # All eight families are deliberately simplified interpretive templates.
        for n in range(4):
            reach = (n + 1) * 23.5
            z = 15 + n * 24
            is_ang = outer and n >= 2 and kind != 'OInter'
            pts = [('-44*Fen', f'{z+12}*Fen'), (f'{reach}*Fen', f'{z}*Fen'), (f'{reach}*Fen', f'{z+15}*Fen'), ('-44*Fen', f'{z+27}*Fen')] if is_ang else [('-44*Fen', f'{z+5}*Fen'), ('-34*Fen', f'{z}*Fen'), (f'{reach-10}*Fen', f'{z}*Fen'), (f'{reach}*Fen', f'{z+5}*Fen'), (f'{reach}*Fen', f'{z+15}*Fen'), ('-44*Fen', f'{z+15}*Fen')]
            sk = profile(self.doc, 'T_' + kind + f'_Profile{n}',
                         [(self.formula(x).replace('Params.', 'P.'), self.formula(z).replace('Params.', 'P.')) for x,z in pts], vertical=True)
            stock = self.doc.addObject('Part::Extrusion', 'T_' + kind + f'_Arm{n}')
            stock.Base, stock.DirMode, stock.Solid = sk, 'Normal', True
            expr(stock, 'LengthFwd', 'P.MaterialWidth*P.OutputScale')
            self.construction.addObject(sk); self.construction.addObject(stock); bits.append(stock)
            block(f'Dou{n}', '20*Fen', '20*Fen', '9*Fen', f'{reach-10}*Fen', '-10*Fen', f'{z+15}*Fen')
            if n in [1, 3]:
                block(f'Cross{n}', '10*Fen', f'{62 if n==1 else 104}*Fen', '15*Fen', f'{reach-5}*Fen', f'-{31 if n==1 else 52}*Fen', f'{z}*Fen')
            if corner:
                block(f'CornerArm{n}', '10*Fen', f'{reach+44}*Fen', '15*Fen', '-5*Fen', '-44*Fen', f'{z}*Fen')
        block('Top', '108*Fen', '10*Fen', '9*Fen', '-14*Fen', '-5*Fen', '108*Fen')
        o = self.doc.addObject('Part::Compound', 'Template_' + kind); o.Links = bits
        o.Label = kind + ' · 简化专用铺作模板（内部几何D）'; self.construction.addObject(o)
        self.prototypes[kind] = o
        return o

    def bracket(self, ident, kind, x, y, z, angle):
        proto = self.bracket_template(kind)
        o = self.doc.addObject('App::Link', ident); o.setLink(proto); o.LinkTransform = True
        for axis, e in zip('xyz', [x, y, z]): self.set(o, 'LinkPlacement.Base.' + axis, e)
        o.LinkPlacement.Rotation = App.Rotation(App.Vector(0, 0, 1), angle)
        names = {'OHead':'外檐柱头', 'OInter':'外檐补间', 'OCorner':'外檐转角', 'IHead':'内槽柱头', 'ISide':'内槽山面柱头', 'IInter':'内槽补间', 'ICorner':'内槽转角', 'Cross':'梁上十字'}
        return self.member(o, ident, names[kind] + '铺作 · 类型化推断', 1,
                           notes='类型分类依梁思成；内部形状、昂尾和安放高程为D。研究模板不替代逐朵实测；与ASM-009仅关联，不认证其整殿适用性。')

    @staticmethod
    def x(i):
        if i == 0: return '-HallWidth/2'
        if i == 7: return 'HallWidth/2'
        return f'({i}-3.5)*MidBay'

    @staticmethod
    def y(j): return f'({j}-2)*DepthBay'

    @staticmethod
    def birth(i):
        # Cumulative 2.5, 3.5, 4.5 fen from the central regular columns.
        return {0:'10.5*Fen', 1:'6*Fen', 2:'2.5*Fen', 3:'0', 4:'0', 5:'2.5*Fen', 6:'6*Fen', 7:'10.5*Fen'}[i]

    def skeleton(self):
        self.columns = []
        for j in range(5):
            for i in range(8):
                outer = j in [0, 4] or i in [0, 7]
                inner = (j in [1, 3] and 1 <= i <= 6) or (j == 2 and i in [1, 6])
                if not (outer or inner): continue
                x, y, birth = self.x(i), self.y(j), self.birth(i)
                leanx = 'SideLean' if i == 0 else '-SideLean' if i == 7 else '0'
                leany = 'SideLean' if j == 0 else '-SideLean' if j == 4 else '0'
                topx, topy, topz = f'({x})+({leanx})', f'({y})+({leany})', f'ColumnHeight+({birth})'
                radius = 'ColumnRadius' if outer else 'InnerRadius'
                self.round(f'COL_X{i}_Y{j}', f'{"外檐" if outer else "内槽"}柱 X{i}/Y{j}', 0,
                           [x, y, '0'], [topx, topy, topz], radius, top_radius=f'{radius}-10', geometry='C',
                           notes='回形柱网依原调查；位置为规整推导。柱径用原调查约数，统一收分、侧脚及生起为推断；非逐柱实测。')
                corner = i in [0, 7] and j in [0, 4]
                ik = i in [1, 6] and j in [1, 3]
                kind = 'OCorner' if corner else 'OHead' if outer else 'ICorner' if ik else 'ISide' if i in [1, 6] else 'IHead'
                angle = -90 if j in [0, 1] else 90 if j in [3, 4] else 180 if i < 4 else 0
                self.bracket(f'DG_X{i}_Y{j}', kind, topx, topy, topz, angle)
                self.columns.append((i, j, x, y, birth))
        # Continuous eave and inner rings, separated at model grid points.
        for ring, cols, ys in [('O', range(8), [0, 4]), ('I', range(1, 7), [1, 3])]:
            for j in ys:
                for i in list(cols)[:-1]:
                    x0, x1, y = self.x(i), self.x(i+1), self.y(j)
                    self.beam(f'FANG_{ring}_X{i}_Y{j}', '柱间阑额 · 推断截面', 0,
                              [x0, y, f'ColumnHeight+({self.birth(i)})-250'], [x1, y, f'ColumnHeight+({self.birth(i+1)})-250'], 'MaterialWidth', '400')
                    self.bracket(f'DG_{ring}_BETWEEN_X{i}_Y{j}', 'OInter' if ring=='O' else 'IInter', f'(({x0})+({x1}))/2', y,
                                 f'ColumnHeight+(({self.birth(i)})+({self.birth(i+1)}))/2', -90 if j<2 else 90)
            for i in ([0, 7] if ring=='O' else [1, 6]):
                for j in range(0 if ring=='O' else 1, 4 if ring=='O' else 3):
                    x, y0, y1 = self.x(i), self.y(j), self.y(j+1)
                    self.beam(f'FANG_{ring}_Y{j}_X{i}', '山面阑额 · 推断截面', 0,
                              [x, y0, f'ColumnHeight+({self.birth(i)})-250'], [x, y1, f'ColumnHeight+({self.birth(i)})-250'], 'MaterialWidth', '400')
                    self.bracket(f'DG_{ring}_BETWEEN_Y{j}_X{i}', 'OInter' if ring=='O' else 'IInter', x, f'(({y0})+({y1}))/2', f'ColumnHeight+({self.birth(i)})', 180 if i<4 else 0)

    def frames(self):
        # Front/rear outer-slot breast beams; core clear span does not gain columns.
        for i in range(1, 7):
            x = self.x(i)
            for s in [-1, 1]:
                a, b = f'{2*s}*DepthBay', f'{s}*DepthBay'
                self.beam(f'MING_RU_X{i}_{s}', '外槽明乳栿 · 月梁包络', 2,
                          [x,a,'ColumnHeight+50*Fen'], [x,b,'ColumnHeight+50*Fen'], 'BeamWidth', '21*Fen',moon_span='DepthBay')
                self.beam(f'GRASS_RU_X{i}_{s}', '外槽草乳栿', 3, [x,a,'EaveZ'], [x,b,'EaveZ'], 'BeamWidth', 'BeamHeight')
                self.box(f'GRASS_SUPPORT_X{i}_{s}', '草栿方木敦㮇 · 推断层位', 3, 'BeamWidth', 'BeamWidth', 'GrassZ-EaveZ-BeamHeight',
                         f'({x})-BeamWidth/2', f'{s}*DepthBay-BeamWidth/2', 'EaveZ+BeamHeight/2')
        for i in range(2, 6):
            x = self.x(i)
            self.beam(f'MING_FOUR_X{i}', '内槽四椽明栿 · 月梁包络', 2, [x,'-DepthBay','ColumnHeight+50*Fen'], [x,'DepthBay','ColumnHeight+50*Fen'],moon_span='2*DepthBay')
            self.bracket(f'DG_BEAM_CROSS_X{i}', 'Cross', x, '0', 'ColumnHeight+50*Fen+BeamHeight/2', 0)
            self.beam(f'GRASS_FOUR_X{i}', '内槽四椽草栿', 3, [x,'-DepthBay','GrassZ'], [x,'DepthBay','GrassZ'])
            self.upper_frame(f'MAIN_X{i}', x)
        for s, i, outer, main in [(-1,1,0,2),(1,6,7,5)]:
            for j in [1,2,3]:
                y = self.y(j)
                self.beam(f'MING_SIDE_{s}_Y{j}', '山面外槽明乳栿', 2,
                          [self.x(outer),y,'ColumnHeight+50*Fen'], [self.x(i),y,'ColumnHeight+50*Fen'], 'BeamWidth','21*Fen',moon_span='EndBay')
                self.beam(f'GRASS_SIDE_{s}_Y{j}', '山面外槽草乳栿', 3,
                          [self.x(outer),y,'EaveZ'], [self.x(i),y,'EaveZ'])
                self.beam(f'DING_{s}_Y{j}', '山面丁栿 · 三道关系研究', 3,
                          [self.x(main),y,'GrassZ+BeamHeight/2'], [self.x(i),y,'GrassZ+BeamHeight/2-300'])
                self.box(f'DING_SUPPORT_{s}_Y{j}', '丁栿枋木支承 · 推断', 3, 'BeamWidth','BeamWidth','GrassZ-EaveZ-300',
                         f'({self.x(i)})-BeamWidth/2',f'({y})-BeamWidth/2','EaveZ')
            xr = f'{s}*RidgeHalf'
            self.beam(f'TAIPING_{s}', '山面太平梁 · 脊端承托研究', 3, [xr,'-DepthBay','UpperZ-450'], [xr,'DepthBay','UpperZ-450'])
            for side in [-1,1]:
                self.box(f'TAIPING_SUPPORT_{s}_{side}', '太平梁下推断支承', 3,'BeamWidth','BeamWidth','UpperZ-450-BeamHeight-GrassZ+300',
                         f'({xr})-BeamWidth/2',f'{side}*DepthBay-BeamWidth/2','GrassZ+BeamHeight/2-300')
            self.forks(f'HIP_{s}',xr)
        # Ceiling longitudinal supporting members, native geometry separate from panels.
        for j in [-1,0,1]:
            y=f'{j}*DepthBay'
            self.beam(f'CEIL_LONG_{j+1}', '平棊枋 · 暂拟分段', 2,
                      ['-2.5*MidBay',y,'ColumnHeight+CeilingHeight'], ['2.5*MidBay',y,'ColumnHeight+CeilingHeight'], 'MaterialWidth','15*Fen')

    def upper_frame(self, ident, x):
        for s in [-1,1]:
            self.box(f'UP_SUPPORT_{ident}_{s}', '平梁下敦㮇 · 推断截面', 3, 'BeamWidth','BeamWidth','UpperZ-GrassZ-450-BeamHeight',
                     f'({x})-BeamWidth/2',f'{s}*DepthBay/2-BeamWidth/2','GrassZ+BeamHeight/2')
        self.beam('PING_'+ident,'平梁',3,[x,'-DepthBay/2','UpperZ-450'],[x,'DepthBay/2','UpperZ-450'])
        self.forks(ident,x)

    def forks(self,ident,x):
        for s in [-1,1]:
            self.beam(f'FORK_{ident}_{s}','大叉手 · 推断截面与接头',3,
                      [x,f'{s}*DepthBay/2','UpperZ-150'],[x,'0','RidgeZ-300'],'MaterialWidth','15*Fen')

    def roof_z(self, y_abs, folded=False):
        return f'RidgeZ-RoofRise*({y_abs})/RoofHalfY' + ('-UpperFold' if folded else '')

    def roof_x(self,y_abs):
        return f'RidgeHalf+(RoofHalfX-RidgeHalf)*({y_abs})/RoofHalfY'

    def roof(self):
        # Ridge plus five longitudinal rows per side; hipped end rows are separate.
        rows = ['0','DepthBay/2','DepthBay','1.5*DepthBay','2*DepthBay','RoofHalfY']
        for k, y in enumerate(rows):
            for s in ([1] if k==0 else [-1,1]):
                z=self.roof_z(y,k==1); x=self.roof_x(y)
                self.round(f'PURLIN_{k}_{s}','圆槫 · 研究布置',4,[f'-({x})',f'{s}*({y})',z],[x,f'{s}*({y})',z],'PurlinRadius',geometry='C')
        for sx in [-1,1]:
            for k,y in enumerate(rows[1:],1):
                x=self.roof_x(y); z=self.roof_z(y,k==1)
                self.round(f'SIDE_PURLIN_{sx}_{k}','山面圆槫 · 推断布置',4,[f'{sx}*({x})',f'-({y})',z],[f'{sx}*({x})',y,z],'PurlinRadius')
            for sy in [-1,1]:
                self.beam(f'HIP_MAIN_{sx}_{sy}','大角梁 · 屋角结构示意',4,
                          [f'{sx}*({self.roof_x("1.5*DepthBay")})',f'{sy}*1.5*DepthBay',f'({self.roof_z("1.5*DepthBay")})-150'],
                          [f'{sx}*RoofHalfX',f'{sy}*RoofHalfY','EaveZ-150'],'450','500')
                self.beam(f'HIP_CHILD_{sx}_{sy}','子角梁 · 暂拟起翘',4,
                          [f'{sx}*(RoofHalfX-1600)',f'{sy}*(RoofHalfY-1600)','EaveZ+500'],
                          [f'{sx}*(RoofHalfX+350)',f'{sy}*(RoofHalfY+350)','EaveZ+200'],'250','300')
        # Segment rafters at each purlin row so the upper fold remains visible.
        n=math.ceil(2*self.p.RoofHalfX/self.p.RafterSpacing)
        for index in range(n+1):
            x=f'(-1+2*{index}/{n})*RoofHalfX'
            for sy in [-1,1]:
                for k in range(len(rows)-1):
                    # At hip ends, the ridgeward start follows the hip boundary.
                    ya,yb=rows[k],rows[k+1]
                    # Max y needed at this x; coordinates remain expression driven.
                    boundary=f'max(0;(abs({x})-RidgeHalf)*RoofHalfY/(RoofHalfX-RidgeHalf))'
                    # Include only nonzero members using default values for topology.
                    xx=(-1+2*index/n)*self.p.RoofHalfX
                    cut=max(0,(abs(xx)-self.p.RidgeHalf)*self.p.RoofHalfY/(self.p.RoofHalfX-self.p.RidgeHalf))
                    vals=[0,self.p.DepthBay/2,self.p.DepthBay,1.5*self.p.DepthBay,2*self.p.DepthBay,self.p.RoofHalfY]
                    if cut>=vals[k+1]-1:continue
                    start=f'max({ya};{boundary})'
                    za=self.roof_z(start,k==1);zb=self.roof_z(yb,k+1==1)
                    self.round(f'RAF_FRONT_{index}_{sy}_{k}','前后坡圆椽 · 椽列推断',5,
                               [x,f'{sy}*({start})',f'({za})+PurlinRadius+RafterRadius'],[x,f'{sy}*({yb})',f'({zb})+PurlinRadius+RafterRadius'],'RafterRadius')
        # Hip end rafters cover the triangular ends, independently hideable.
        for index in range(-24,25):
            y=f'{index}/25*RoofHalfY'; ya=f'abs({y})'
            for sx in [-1,1]:
                self.round(f'RAF_END_{sx}_{index+24}','山面圆椽 · 椽列推断',5,
                           [f'{sx}*({self.roof_x(ya)})',y,f'({self.roof_z(ya)})+PurlinRadius+RafterRadius'],
                           [f'{sx}*RoofHalfX',y,'EaveZ+PurlinRadius+RafterRadius'],'RafterRadius')
        # Four native extruded roof polygons; outline/curve is schematic.
        for sy in [-1,1]:
            for k in range(len(rows)-1):
                ya,yb=rows[k],rows[k+1]
                self.roof_panel(f'ROOF_FB_{sy}_{k}',[
                    (f'-({self.roof_x(ya)})',f'{sy}*({ya})',self.roof_z(ya,k==1)),
                    (self.roof_x(ya),f'{sy}*({ya})',self.roof_z(ya,k==1)),
                    (self.roof_x(yb),f'{sy}*({yb})',self.roof_z(yb,k+1==1)),
                    (f'-({self.roof_x(yb)})',f'{sy}*({yb})',self.roof_z(yb,k+1==1))])
        for sx in [-1,1]:
            self.roof_panel(f'ROOF_END_{sx}',[(f'{sx}*RidgeHalf','0','RidgeZ'),(f'{sx}*RoofHalfX','-RoofHalfY','EaveZ'),(f'{sx}*RoofHalfX','RoofHalfY','EaveZ')])

    def roof_panel(self,ident,points):
        # A native planar Part::Polygon with expression-bound coordinates, extruded.
        # FreeCAD's polygon feature supports vector-list but not point expressions;
        # use a ruled loft between thin native polygon sketches in a vertical plane
        # for the FB strips, and a native sketch transformed for triangular ends.
        # Each surface is a plane for each span (no web geometry reconstruction).
        coords=[]
        for p in points:
            coords.append(App.Vector(*[self.p.OutputScale * self.eval(e) for e in p]))
            coords[-1].z+=(self.p.PurlinRadius+2*self.p.RafterRadius)*self.p.OutputScale
        origin=coords[0];u=coords[1]-origin;u.normalize()
        normal=(coords[1]-origin).cross(coords[-1]-origin);normal.normalize();v=normal.cross(u)
        sk=self.doc.addObject('Sketcher::SketchObject',ident+'_Outline')
        import Sketcher
        # Plane pose and vertices are rebuilt from parameters by this script.
        # Marked D, while all timber primitives remain natively driven.
        for n,c in enumerate(coords):
            nxt=coords[(n+1)%len(coords)]
            q,r=c-origin,nxt-origin
            edge=sk.addGeometry(Part.LineSegment(App.Vector(q.dot(u),q.dot(v),0),App.Vector(r.dot(u),r.dot(v),0)),False)
            sk.addConstraint(Sketcher.Constraint('Block',edge))
        sk.Placement=App.Placement(origin,App.Rotation(u,v,normal,'ZXY'))
        self.construction.addObject(sk)
        raw=self.doc.addObject('Part::Extrusion',ident+'_Stock');raw.Base=sk;raw.Dir=App.Vector(0,0,1);raw.DirMode='Custom';raw.Solid=True
        raw.setExpression('LengthFwd',f'Params.RoofThickness*{self.p.OutputScale}')
        self.construction.addObject(raw)
        o=self.doc.addObject('App::Link',ident);o.setLink(raw);o.LinkTransform=True
        o.setExpression('Scale',f'Params.OutputScale/{self.p.OutputScale}')
        self.member(o,ident,'瓦面分片 · 示意',7,sources=['PROJECT'],gaps=['G06'],notes='示意平面分片，不模拟瓦垄。修改骨架参数后需运行脚本重建屋面轮廓；原生草图保留可编辑。')

    def eval(self,e):
        # FreeCAD's native expression engine evaluates physical scalar parameters.
        return float(self.doc.getObject('Params').evalExpression(self.formula(e)))

    def enclosure(self):
        self.box('BASE','台基 · 示意',7,'HallWidth+1600','HallDepth+1600','600','-HallWidth/2-800','-HallDepth/2-800','-600',sources=['PROJECT'],gaps=['G06'])
        self.box('WALL_BACK','后檐墙 · 示意',7,'HallWidth','WallThickness','ColumnHeight','-HallWidth/2','HallDepth/2-WallThickness/2','0',sources=['PROJECT'],gaps=['G06'])
        for s in [-1,1]:
            self.box(f'WALL_SIDE_{s}','山墙 · 示意',7,'WallThickness','HallDepth','ColumnHeight',f'{s}*HallWidth/2-WallThickness/2','-HallDepth/2','0',sources=['PROJECT'],gaps=['G06'])
        for i in range(1,6):
            self.box(f'DOOR_{i}','前檐板门 · 基本形制',6,'MidBay-600','100','ColumnHeight-500',f'({self.x(i)})+300','-HallDepth/2','0',gaps=['G06'],notes='中五间板门位置有据；门枋、板厚、钉饰与开口细节简化。')
        for i in [0,6]:
            self.box(f'WINDOW_SILL_{i}','尽间槛墙 · 示意',7,'EndBay','WallThickness','1500',self.x(i),'-HallDepth/2','0',sources=['PROJECT'],gaps=['G06'])
            for k in range(15):
                self.box(f'WINDOW_BAR_{i}_{k}','尽间直棂窗 · 推断截面',6,'80','100','ColumnHeight-1800',f'({self.x(i)})+EndBay*({k}+1)/16','-HallDepth/2','1500',gaps=['G06'])
        # Separate ceiling panels so half-section and selection remain useful.
        for i in range(7):
            for j in range(4):
                self.box(f'CEILING_{i}_{j}','平闇素板 · 细格简化',6,'EndBay' if i in [0,6] else 'MidBay','DepthBay','60',self.x(i),self.y(j),'ColumnHeight+CeilingHeight+160',gaps=['G05','G06'],notes='平闇位置及天花承托关系有据；首版以分间素板表达，细格及盝顶过渡未逐件复原。')
        for s in [-1,1]:
            self.round(f'RIDGE_FINIAL_{s}','脊端饰物 · 示意包络',7,[f'{s}*RidgeHalf','0','RidgeZ'],[f'{s}*RidgeHalf','0','RidgeZ+1400'],'400',top_radius='100',sources=['PROJECT'],gaps=['G06'])

    def build(self):
        self.doc.recompute()
        self.skeleton(); self.doc.recompute()
        self.frames(); self.doc.recompute()
        self.roof(); self.enclosure(); self.doc.recompute()
        for member in self.members:
            obj=self.doc.getObject(member['object'])
            prop='LinkPlacement.Base.z' if obj.TypeId=='App::Link' else 'Placement.Base.z'
            expressions={key.lstrip('.'):value for key,value in obj.ExpressionEngine}
            old=expressions.get(prop,expressions.get('Placement.Base.z','0'))
            obj.setExpression(prop,f'({old})+{member["layer"]}*Params.LayerSpacing*Params.Explode*Params.OutputScale')
        self.doc.recompute()
        for o in self.doc.Objects:
            if 'Visibility' in o.PropertiesList: o.Visibility=False
        self.root.Visibility=True
        for g in self.groups:g.Visibility=True
        for m in self.members:self.doc.getObject(m['object']).Visibility=True
        folder=ROOT/'assemblies/buildings'/self.version['id'];folder.mkdir(parents=True,exist_ok=True)
        path=folder/(self.version['id']+'.FCStd');self.doc.saveAs(str(path))
        dump(folder/'members.json',dict(building=self.config['id'],variant=self.version['id'],revision=self.version['revision'],layers=LAYERS,members=self.members,
                                      historical_inventory_verified=False,historical_joinery_verified=False,printed=False))
        (folder/'README.md').write_text(f"# {self.doc.Label}\n\n专用参数化研究装配；{len(self.members)}个模型实例，非已核历史构件总数。\n\n全部几何使用FreeCAD原生特征，铺作模板内部链接，自包含；无外部CAD依赖。Params为实物毫米，OutputScale默认0.02（1:50）。屋面示意轮廓随脚本重建；其他原生表达式驱动的木构随参数重算。\n\n形制、定位、截面和隐藏接头分别记录，不能用于未经复核的木工加工或承载设计。保留交叠，不作伪精确榫卯。STEP与STL仅为未加工研究几何，未加入打印配合。\n\n来源及补足见docs/buildings/FG.md和data/buildings/FG.json；构件清单见members.json；数字检查见reports/buildings/。\n")
        App.closeDocument(self.doc.Name)
        print('SAVED',self.version['id'],len(self.members),flush=True)


if __name__=='__main__':
    cfg=json.loads(DATA.read_text())
    for variant in cfg['variants']:Building(cfg,variant).build()
