"""Compose the three CAD-derived stage previews; no new 3D geometry."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1]

def main():
    out=Image.new('RGB',(1920,790),'#f5f2eb');d=ImageDraw.Draw(out)
    font=lambda n:ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Unicode.ttf',n)
    d.text((40,25),'营造 · 五、六、七铺作补间重栱计心',font=font(36),fill='#302b25')
    d.text((40,82),'FreeCAD 原生装配 · 完整长身参数构件 · 分层及逐实例加工导出',font=font(22),fill='#62594e')
    for col,(ident,title,count,core) in enumerate([('ASM-003','五铺作 · 单抄单下昂',54,44),('ASM-004','六铺作 · 单抄双下昂',68,54),('ASM-005','七铺作 · 双抄双下昂',90,74)]):
        x=40+col*625;y=135;d.rounded_rectangle((x,y,x+605,710),radius=12,fill='#fffdf8',outline='#ded7cb')
        im=Image.open(R/'previews'/ident/'assembled.png').crop((140,180,800,610));im.thumbnail((575,405));out.paste(im,(x+(605-im.width)//2,y+25))
        d.text((x+20,565),ident+'  '+title,font=font(23),fill='#302b25')
        d.text((x+20,610),f'{count} 个实例：清单 {core} + 方材展示 {count-core}',font=font(20),fill='#62594e')
        d.text((x+20,652),'原生加工树 · 封闭实体 · 面接触连通',font=font(18),fill='#765b3c')
    d.text((40,745),'研究解释与加工边界见构件卡；非同一显示比例，尚未实物打印或承载验证。',font=font(21),fill='#765b3c')
    out.save(R/'previews/complex-overview.png')

if __name__=='__main__':main()
