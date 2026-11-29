"""Prepare the Stack-chan sprite, its swivel joint, and registered display expressions."""
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
WIDTH = 158
PARTS = Path.cwd() / "parts"
SCALE = 4
DISPLAY = (242, 243, 241)


# Traces on the 3x detail of the approved style key at (225, 640).
HEAD = [
    (51,278),(54,260),(60,245),(69,231),(152,136),(171,117),(189,108),
    (207,103),(234,100),(454,94),(484,95),(502,100),(519,110),(532,123),
    (542,139),(549,158),(594,399),(597,424),(595,443),(588,459),(575,474),
    (554,492),(531,507),(506,516),(481,522),(456,524),(455,508),(390,510),
    (300,514),(251,518),(228,525),(218,531),(211,549),(184,553),(149,553),
    (129,549),(113,542),(100,532),(91,518),(84,502),(54,316)
]
BASE = [
    (207,527),(227,518),(251,511),(456,501),(461,505),(461,560),
    (489,569),(516,579),(525,588),(527,636),(524,648),(518,654),
    (402,662),(375,661),(368,665),(246,675),(151,647),(141,639),
    (137,630),(137,581),(140,573),(147,566),(158,562),(206,556)
]


def registered_parts():
    with Image.open(HERE.parent / "style" / "chiwa-style-key.png") as key:
        detail = key.crop((225,640,445,890)).convert("RGBA").resize((660,750), Image.Resampling.BICUBIC)

    def cut(outline):
        mask = Image.new("L", detail.size)
        ImageDraw.Draw(mask).polygon(outline, fill=255)
        part = detail.copy()
        part.putalpha(ImageChops.multiply(detail.getchannel("A"), mask))
        return part

    head = cut(HEAD)
    base = cut(BASE)
    neck = Image.new("RGBA", detail.size)
    ImageDraw.Draw(neck).polygon([(210,491),(455,477),(456,516),(217,539),(210,548)],
                                fill=(184,165,168,255),outline=(37,28,32,255),width=7)
    neck.alpha_composite(base)
    box = (49,90,602,678)
    return tuple(part.crop(box).resize((WIDTH,170),Image.Resampling.LANCZOS) for part in (head,neck))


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
    head, base = registered_parts()
    head.save(PARTS/"robotHead.png")
    base.save(PARTS/"robotBase.png")
    sprite = Image.alpha_composite(base,head)
    sprite.save(PARTS/"stackchan.png")
    for name in ("Smile","Surprise","Worried","Wink"):
        display_patch(sprite,name)


if __name__ == "__main__":
    build()
