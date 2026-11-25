"""Compose a contact sheet of actual FreeCAD-derived previews."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]

def main():
    specs=json.loads((ROOT/'data/advanced-components.json').read_text())
    canvas=Image.new('RGB',(1600,1120),'#f5f2eb');draw=ImageDraw.Draw(canvas)
    font=lambda n:ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Unicode.ttf',n)
    draw.text((40,24),'营造 · 昂、耍头与附属构件研究',font=font(34),fill='#302b25')
    draw.text((40,78),'FreeCAD 原生参数模型 · 宋式局部研究 / 奉国寺专用轮廓',font=font(22),fill='#62594e')
    for i,s in enumerate(specs):
        x=40+(i%3)*515;y=132+(i//3)*445
        draw.rounded_rectangle((x,y,x+490,y+420),radius=12,fill='#fffdf8',outline='#ded7cb')
        image=Image.open(ROOT/'previews'/s['id']/'views.png').crop((150,220,785,585));image.thumbnail((465,300))
        canvas.paste(image,(x+(490-image.width)//2,y+25))
        draw.text((x+18,y+325),s['id']+' '+s['name'],font=font(20),fill='#302b25')
        draw.text((x+18,y+365),s['geometry_scope'],font=font(17),fill='#765b3c')
    draw.text((40,1062),'各格独立适配，非同一比例。研究解释与省略详见构件卡；尚未打印验证。',font=font(21),fill='#765b3c')
    canvas.save(ROOT/'previews/advanced-overview.png')

if __name__=='__main__':main()
