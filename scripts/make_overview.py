"""Assemble a stage overview from the FreeCAD-derived preview images."""

import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
FONT="/System/Library/Fonts/Supplemental/Arial Unicode.ttf"


def main():
    specs=json.loads((ROOT/"data/components.json").read_text())
    canvas=Image.new("RGB",(1720,1100),"#f5f2eb")
    draw=ImageDraw.Draw(canvas)
    font=lambda n:ImageFont.truetype(FONT,n)
    draw.text((44,22),"营造 · 首轮基础构件",font=font(38),fill="#302b25")
    draw.text((44,78),"FreeCAD 参数化研究模型  |  3 个比例样块 · 4 类枓 · 5 类栱",font=font(22),fill="#62594e")
    groups=[("尺度示意",[s for s in specs if s["kind"]=="reference"]),
            ("枓类草模",[s for s in specs if s["kind"]=="dou"]),
            ("栱类草模",[s for s in specs if s["kind"]=="gong"])]
    for row,(label,items) in enumerate(groups):
        y=140+row*295
        draw.text((44,y),label,font=font(22),fill="#4b4135")
        for col,spec in enumerate(items):
            x=44+col*330
            draw.rounded_rectangle((x,y+38,x+310,y+275),radius=12,fill="#fffdf8",outline="#ded7cb")
            image=Image.open(ROOT/"previews"/spec["id"]/"views.png").crop((160,180,770,600))
            image.thumbnail((286,190))
            canvas.paste(image,(x+(310-image.width)//2,y+43))
            draw.text((x+15,y+231),f"{spec['id']}  {spec['name']}",font=font(18),fill="#302b25")
    draw.text((44,1045),"阶段展示：九个实际构件均为研究草模；细部待考证，尚未打印验证。各格独立适配显示，非同一比例。",font=font(20),fill="#765b3c")
    canvas.save(ROOT/"previews/overview.png")


if __name__=="__main__":main()
