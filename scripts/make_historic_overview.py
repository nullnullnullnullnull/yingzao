"""Arrange existing CAD-rendered views; creates no new model geometry."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1]
def main():
 out=Image.new('RGB',(1700,1260),'#f5f2eb');d=ImageDraw.Draw(out)
 font=lambda n:ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Unicode.ttf',n)
 d.text((35,24),'营造 · 四处实物古建铺作研究 · 第一轮',font=font(34),fill='#302b25')
 d.text((35,78),'FreeCAD 原生参数与装配 · 53 个专用模板 · 122 个实例 · 待集中核实',font=font(23),fill='#62594e')
 for n,(ident,title,count) in enumerate([('ASM-006','镇国寺万佛殿',33),('ASM-007','独乐寺山门',23),('ASM-008','保国寺大殿',33),('ASM-009','佛光寺东大殿',33)]):
  x=35+(n%2)*835;y=135+(n//2)*525;d.rounded_rectangle((x,y,x+800,y+500),radius=12,fill='#fffdf8',outline='#ded7cb')
  im=Image.open(R/'previews'/ident/'assembled.png').crop((140,180,800,610));im.thumbnail((740,350));out.paste(im,(x+(800-im.width)//2,y+15))
  d.text((x+20,y+382),ident+'  '+title+f' · {count} 实例',font=font(26),fill='#302b25')
  d.text((x+20,y+429),'A 实测转引 / B 文献复原 / C 图线推导 / D 暂拟',font=font(21),fill='#765b3c')
 d.text((35,1200),'各图独立缩放。轴位、隐藏榫卯及暂拟尺寸待核；未实物打印或承载验证。',font=font(22),fill='#765b3c')
 out.save(R/'previews/historic-overview.png')
if __name__=='__main__':main()
