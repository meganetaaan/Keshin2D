"""Prepare the Stack-chan sprite, its swivel joint, and registered display expressions."""
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
WIDTH = 158
PARTS = HERE.parents[1] / "models/kasane/parts"
SCALE = 4
DISPLAY = (242, 243, 241)


def joint(sprite):
    width, height = sprite.size
    seam = [(0,133),(25,133),(29,129),(33,129),(37,128),(44,122),
            (48,121),(77,119),(100,117),(117,115),(119,115),
            (119,125),(124,125),(158,126)]
    mask = Image.new("L",(width*SCALE,height*SCALE))
    polygon = [(0,0),(width*SCALE,0)] + [(x*SCALE,y*SCALE) for x,y in reversed(seam)]
    ImageDraw.Draw(mask).polygon(polygon,fill=255)
    mask = mask.resize(sprite.size, Image.Resampling.LANCZOS)
    alpha = sprite.getchannel("A")
    head = sprite.copy()
    head.putalpha(ImageChops.multiply(alpha,mask))
    base = sprite.copy()
    base.putalpha(ImageChops.subtract(alpha,head.getchannel("A")))
    backing = Image.new("RGBA",sprite.size)
    pen = ImageDraw.Draw(backing)
    for x in range(30,118):
        border=next((y for y in range(108,135) if mask.getpixel((x,y))<128),131)
        r,g,b,_=sprite.getpixel((x,border+3))
        pen.line((x,border-9,x,border+1),fill=(r,g,b,255))
    backing.alpha_composite(base)
    backing.save(PARTS/"robotBase.png")
    head.save(PARTS/"robotHead.png")


def display_patch(sprite, name):
    patch = Image.new("RGB",sprite.size)
    # The sampled rows bracket all three original white marks on the LCD.
    for x in range(64,128):
        top = sprite.getpixel((x,37))
        bottom = sprite.getpixel((x,76))
        for y in range(38,76):
            t = (y-37)/39
            patch.putpixel((x,y), tuple(round(a*(1-t)+b*t) for a,b in zip(top[:3],bottom[:3])))
    mask = Image.new("L",sprite.size)
    ImageDraw.Draw(mask).rectangle((66,40,125,73),fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(.65))
    art = patch.resize((sprite.width*SCALE,sprite.height*SCALE),Image.Resampling.BICUBIC)
    pen = ImageDraw.Draw(art)

    def xy(x,y):
        return (round((x+(y-53)*.19)*SCALE),round((y-(x-78)*.035)*SCALE))
    def stroke(points,thickness=2.8):
        points=[xy(*point) for point in points]
        width=round(thickness*SCALE)
        pen.line(points,fill=DISPLAY,width=width,joint="curve")
        for px,py in (points[0],points[-1]):
            r=width//2
            pen.ellipse((px-r,py-r,px+r,py+r),fill=DISPLAY)
    def dot(x,y,r):
        px,py=xy(x,y)
        a=round(r*SCALE)
        pen.ellipse((px-a,py-a,px+a,py+a),fill=DISPLAY)
    def arc(cx):
        stroke([(cx-5,55),(cx-3.5,52.7),(cx-1.5,51.1),(cx,50.7),
                (cx+1.5,51.1),(cx+3.5,52.7),(cx+5,55)])
    smile=[(86,63),(90,65.5),(93,66.5),(96,66.7),(99,66.1),(103,64),(105,62)]
    if name=="Smile":
        arc(78); arc(112); stroke(smile)
    elif name=="Surprise":
        dot(78,51.5,3.6); dot(112,51.5,3.6)
        cx,cy=xy(95,63)
        pen.ellipse((cx-3.6*SCALE,cy-4.6*SCALE,cx+3.6*SCALE,cy+4.6*SCALE),
                    outline=DISPLAY,width=round(2.0*SCALE))
    elif name=="Worried":
        stroke([(73,53),(78,51),(83,47.8)],2.5)
        stroke([(107,47.8),(112,51),(117,53)],2.5)
        dot(78,55,1.7); dot(112,55,1.7)
        stroke([(87,66),(91,63.7),(95,63),(99,63.7),(103,66)],2.4)
    elif name=="Wink":
        arc(78); dot(112,52.2,2.8); stroke(smile)
    else:
        raise ValueError(name)
    art = art.resize(sprite.size,Image.Resampling.LANCZOS)
    art.putalpha(mask)
    art.save(PARTS/("robot"+name+".png"))


def build():
    with Image.open(HERE / "robot.png") as original:
        robot = original.convert("RGBA")
    alpha = robot.getchannel("A")
    left, top, right, bottom = alpha.point(lambda value: 255 if value >= 128 else 0).getbbox()
    robot = robot.crop((left - 3, top - 3, right + 3, bottom + 3))
    height = round(WIDTH * robot.height / robot.width)
    sprite = robot.resize((WIDTH, height), Image.Resampling.LANCZOS)
    sprite.save(PARTS/"stackchan.png")
    joint(sprite)
    for name in ("Smile","Surprise","Worried","Wink"):
        display_patch(sprite,name)


if __name__ == "__main__":
    build()
