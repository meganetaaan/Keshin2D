"""Register Stack-chan's feet to the hoodie in the original portrait coordinates."""
import json
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
PARTS = ROOT / "models/kasane/parts"
MOUNT = ROOT / "production/stackchan"

def build():
    sprite = Image.open(PARTS / "stackchan.png").convert("RGBA")
    width,height = sprite.size
    feet = sprite.getchannel("A").crop((0,round(height*.9),width,height))
    left,_,right,_ = feet.point(lambda a: 255 if a >= 140 else 0).getbbox()
    anchor_x,anchor_y = 393,822
    sprite_x,sprite_y = anchor_x-(left+right)//2,anchor_y-height+1

    body = next(p for p in json.loads((ROOT/"production/head/layout.json").read_text("utf8")) if p["id"]=="body")
    silhouette = Image.new("L",(1312,1199))
    silhouette.paste(Image.open(PARTS/body["file"]).getchannel("A"),(body["x"],body["y"]))
    mask = Image.new("L",silhouette.size)
    draw = ImageDraw.Draw(mask)
    span = (right-left)/2
    draw.ellipse((anchor_x-span,anchor_y-11,anchor_x+span+4,anchor_y+5),fill=110)
    mask=ImageChops.multiply(mask.filter(ImageFilter.GaussianBlur(3)),silhouette)
    box=mask.getbbox()
    shadow=Image.new("RGBA",(box[2]-box[0],box[3]-box[1]),(43,33,37))
    shadow.putalpha(mask.crop(box))
    shadow.save(PARTS/"shoulderShadow.png")
    layout=[
        dict(id="shoulderShadow",file="shoulderShadow.png",x=box[0],y=box[1],w=shadow.width,h=shadow.height),
    ]
    for part in ("robotBase", "robotHead", "robotSmile", "robotSurprise", "robotWorried", "robotWink"):
        layout.append(dict(id=part,file=part+".png",x=sprite_x,y=sprite_y,w=width,h=height))
    (MOUNT/"layout.json").write_text(json.dumps(layout,indent=2)+"\n","utf8")

if __name__=="__main__":
    build()
