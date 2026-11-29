"""Rasterize registered eye, lip and frame layers. Run with Python 3 and Pillow."""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageChops, ImageOps

HERE = Path(__file__).resolve().parent
OUT = Path.cwd() / "parts"
ORIGIN = (460, 380)
SIZE = (1000, 625)
SCALE = 2.5
LANCZOS = Image.Resampling.LANCZOS


def curve(start, *segments):
    points = [start]
    for ax, ay, bx, by, cx, cy in segments:
        x, y = points[-1]
        for i in range(1, 41):
            t = i / 40
            s = 1 - t
            points.append((s**3*x + 3*s*s*t*ax + 3*s*t*t*bx + t**3*cx,
                           s**3*y + 3*s*s*t*ay + 3*s*t*t*by + t**3*cy))
    return points


def polygon(points):
    mask = Image.new("L", SIZE)
    ImageDraw.Draw(mask).polygon(points, fill=255)
    return mask


def cut(rgb, mask):
    result = rgb.convert("RGBA")
    result.putalpha(mask)
    return result


def brush(points, width):
    mask = Image.new("L", SIZE)
    ImageDraw.Draw(mask).line(points, fill=255, width=width, joint="curve")
    return mask


def flip(im):
    return ImageOps.mirror(im).transform(SIZE,Image.Transform.AFFINE,(1,0,6,0,1,0))


def build(source):
    OUT.mkdir(parents=True, exist_ok=True)
    original = Image.open(source).convert("RGBA")
    ink = (44, 29, 30)
    lash_ink = Image.new("RGB", SIZE, ink)
    layout = []

    def save(name, im, role):
        reduced = im.resize((400,250), LANCZOS)
        bbox = reduced.getchannel("A").getbbox()
        x, y, r, b = bbox
        reduced.crop(bbox).save(OUT / (name + ".png"))
        layout.append(dict(id=name,file=name+".png",x=x+460,y=y+380,w=r-x,h=b-y,role=role))

    # Paths are traced at 2.5x. The far ends of the temple arms sit under the hair.
    rim_left = curve((271,137),(357,136,431,200,436,275),(443,357,380,431,282,434),
                     (189,439,122,377,118,293),(110,209,178,139,263,137),(266,137,269,137,271,137))
    rim = brush(rim_left, 7)
    rim = ImageChops.lighter(rim, flip(rim))
    bridge = polygon(curve((434,264),(452,263,464,252,486,251),(514,248,535,258,557,264),
                           (558,270,557,276,555,282),(514,268,475,263,437,284),
                           (434,281,434,272,434,264)))
    arm = polygon(curve((55,241),(70,244,91,240,113,240),(118,240,119,246,119,251),
                        (118,259,118,268,114,273),(98,274,84,272,73,273),
                        (63,268,59,252,55,241)))
    pad = polygon(curve((422,295),(435,291,449,309,445,332),(442,349,430,354,422,351),
                        (405,348,406,333,411,319),(414,309,418,300,422,295)))
    glasses_mask = ImageChops.lighter(rim,bridge)
    for addition in [arm,flip(arm)]:
        glasses_mask = ImageChops.lighter(glasses_mask,addition)
    frame = cut(Image.new("RGB", SIZE, (46,39,43)), glasses_mask)
    pad_tint = Image.new("RGB", SIZE, (139,126,131))
    for pad_shape in [pad, flip(pad)]:
        frame.alpha_composite(cut(pad_tint, pad_shape.point(lambda a: round(a * 0.42))))
        glasses_mask = ImageChops.lighter(glasses_mask,pad_shape)
    bridge_glint = brush(curve((447,267),(481,248,517,253,543,265)), 3)
    frame.alpha_composite(cut(Image.new("RGB",SIZE,(111,104,104)),
                              ImageChops.multiply(bridge_glint, bridge)))
    save("glasses",frame,"glasses")
    # The head maker can remove precisely this silhouette, including the lens pads.
    mask = Image.new("L",original.size)
    mask.paste(glasses_mask.resize((400,250),LANCZOS),ORIGIN)
    mask.save(Path.cwd() / "features-glasses-mask.png")

    upper = curve((608,245),(629,209,671,181,711,180),(762,176,826,204,837,252),
                  (839,265,835,278,829,291))
    lower = curve((608,245),(615,301,645,338,705,341),(769,347,805,329,829,291))
    opening = polygon(upper + lower[::-1])
    iris_mask = polygon(curve((712,168),(751,166,783,194,787,242),(794,293,768,339,716,342),
                              (669,345,642,311,640,263),(637,216,657,174,700,169),
                              (705,168,710,168,712,168)))
    white = Image.new("RGB", SIZE, (255,249,241))
    sclera_shadow = polygon(curve((598,153),(680,126,810,128,860,191),
                                  (859,267,838,297,830,297),
                                  (829,240,792,211,744,205),
                                  (688,196,631,224,598,265)))
    white.paste((221,207,203), (0,0,*SIZE), sclera_shadow)
    white = cut(white,opening)
    top_edge = curve((608,245),(629,202,660,174,702,162),
                     (749,149,794,168,818,192),
                     (829,202,838,203,850,195),
                     (848,206,843,213,837,218),
                     (848,228,862,229,879,218),
                     (874,233,864,244,855,249),
                     (850,270,836,289,824,299),
                     (832,283,838,265,837,252))
    top = cut(lash_ink,polygon(top_edge + upper[:-2][::-1]))
    bottom_shape = curve((620,287),(632,319,665,339,700,341),(724,344,752,342,783,331),
                         (786,333,788,340,791,343),(789,335,787,329,787,329),
                         (797,325,808,318,815,311),(799,330,780,337,762,341),
                         (758,341,759,348,759,351),(755,347,754,343,751,343),
                         (742,343,729,346,713,345),(705,345,701,349,698,351),
                         (699,349,700,346,700,345),(670,343,631,326,620,287))
    bottom = cut(Image.new("RGB",SIZE,(92,62,61)), polygon(bottom_shape))
    crease_path = curve((610,181),(635,154,670,138,711,137),
                        (752,136,792,149,821,169),
                        (786,150,751,141,711,141),
                        (671,142,638,156,610,181))
    crease = cut(Image.new("RGB",SIZE,(145,97,84)),
                 polygon(crease_path).point(lambda alpha: round(alpha*0.62)))
    closed_path = curve((609,271),(639,290,676,303,710,302),(768,302,818,289,850,263),
                        (860,254,866,247,874,242),(871,249,869,253,868,257),
                        (875,255,880,251,886,248),(879,258,867,269,854,277),
                        (860,277,863,277,867,276),(860,281,850,284,840,285),
                        (789,308,744,314,704,310),(668,307,633,291,609,271))
    closed = cut(lash_ink,polygon(closed_path))
    smile_closed = polygon(curve(
        (606,285),(645,244,701,216,751,226),
        (764,229,776,234,785,238),(790,239,794,233,797,229),
        (796,235,794,240,792,242),(801,245,809,249,815,252),
        (824,255,829,245,833,238),(832,246,830,253,825,257),
        (832,260,839,263,846,263),
        (857,264,871,256,882,246),(875,261,869,269,861,273),
        (869,275,875,272,881,268),(869,280,856,283,847,280),
        (814,272,795,251,751,241),(700,228,646,252,606,285)))
    smile_narrow = polygon(curve(
        (606,259),(634,215,691,188,739,199),(780,207,818,226,846,247),
        (859,248,872,240,884,231),(879,244,868,255,860,258),
        (871,259,878,255,883,252),(871,264,854,271,843,266),
        (812,252,783,224,738,212),(689,201,641,225,606,259)))
    # The bright lower lens follows the key illustration; its jade hue stays close to Kasane.
    iris = Image.new("RGB", SIZE, (29,44,40))
    iris_fill = ImageDraw.Draw(iris)
    iris_fill.ellipse((646,171,782,336), fill=(47,104,77))
    shade = polygon(curve((626,146),(664,135,766,130,800,165),
                          (801,226,795,244,790,260),
                          (761,255,741,257,721,266),
                          (694,278,669,279,637,271)))
    iris.paste((33,73,56),(0,0,*SIZE),shade)
    iris_fill.ellipse((690,203,741,278), fill=(23,47,39))
    iris_fill.ellipse((674,274,754,332), fill=(125,181,126))
    iris_fill.ellipse((686,197,711,226), fill=(255,253,244))
    iris_fill.ellipse((749,268,758,277), fill=(209,231,194))

    guides = {}
    for side,native in [("R","L"),("L","R")]:
        orient = (lambda im: im) if side=="R" else flip
        save("eyeWhite"+side,orient(white),"eyeWhite")
        iris_color = iris if side == "R" else ImageChops.offset(iris,-435,0)
        eye_iris = cut(iris_color,orient(iris_mask))
        cx,cy = (714,257) if side=="R" else (279,257)
        save("iris"+side,eye_iris,"iris")
        save("lowerLash"+side,orient(bottom),"lowerLash")
        save("upperLash"+side,orient(top),"upperLash")
        save("crease"+side,orient(crease),"crease")
        save("closed"+side,orient(closed),"closed")
        save("smileClosed"+side,orient(cut(lash_ink,smile_closed)),"smileClosed")
        save("smileNarrow"+side,orient(cut(lash_ink,smile_narrow)),"smileNarrow")
        # Each native eye curve has exactly one ordinate per original pixel column.
        guide_mask=orient(opening).resize((400,250),LANCZOS)
        columns=[]
        for x in range(400):
            yy=[y for y in range(60,150) if guide_mask.getpixel((x,y))>110]
            if yy:
                columns.append((x+460,min(yy)+380,max(yy)+380))
        xa,xb=columns[0][0],columns[-1][0]
        up=[p[1] for p in columns]
        guides["eye"+native]=dict(xa=xa,xb=xb,U=up,L=[p[2] for p in columns],
                                   iris=[460+cx/SCALE,380+cy/SCALE],lash=dict(xa=xa,Y=up))

    lips = polygon(curve((424,541),(450,553,475,557,496,553),
                         (523,556,552,550,571,539),
                         (571,549,537,562,498,560),
                         (461,564,433,553,424,541)))
    save("mouthClosed",cut(Image.new("RGB",SIZE,(101,55,49)),lips),"mouthClosed")
    for name,width,height in [("mouthOpen",61,34),("mouthSmall",42,13)]:
        # Transform a single oral cavity around the source neutral lip center (659,600).
        cx,cy=497,550
        def mouth_path(start,*items):
            raw=curve(start,*items)
            return [(cx+x*width,cy+y*height) for x,y in raw]
        border=polygon(mouth_path((-0.96,-0.25),(-0.82,-0.78,-0.44,-0.91,0,-0.88),
                                  (0.38,-0.9,0.82,-0.77,0.96,-0.26),
                                  (0.98,0.32,0.52,1.15,0,1.14),
                                  (-0.54,1.13,-0.99,0.29,-0.96,-0.25)))
        inside=polygon(mouth_path((-0.89,-0.21),(-0.77,-0.66,-0.37,-0.77,0,-0.74),
                                  (0.49,-0.76,0.79,-0.64,0.89,-0.22),
                                  (0.89,0.28,0.49,1.01,0,1.0),(-0.52,1.0,-0.90,0.25,-0.89,-0.21)))
        color=Image.new("RGB",SIZE,(118,53,58))
        tongue=polygon(mouth_path((-0.77,0.70),(-0.52,0.32,-0.18,0.40,0,0.48),
                                  (0.24,0.38,0.54,0.36,0.80,0.67),(0.46,1.38,-0.36,1.38,-0.77,0.7)))
        color.paste((221,134,126),(0,0,*SIZE),tongue)
        if name=="mouthOpen":
            tooth=polygon(mouth_path((-0.74,-0.64),(-0.3,-0.47,0.34,-0.48,0.72,-0.62),
                                     (0.48,-0.86,-0.5,-0.91,-0.74,-0.64)))
            color.paste((243,224,214),(0,0,*SIZE),tooth)
        art=cut(Image.new("RGB",SIZE,(76,41,38)),border)
        art.alpha_composite(cut(color,inside))
        save(name,art,name)

    # All expression lips are registered around the same neutral lip center.
    smile = polygon(curve((414,523),(450,543,521,549,577,521),
                          (559,560,532,578,496,579),(459,580,430,558,414,523)))
    smile_art = cut(Image.new("RGB",SIZE,(112,51,54)),smile)
    tongue = polygon(curve((449,558),(467,547,514,548,542,561),
                           (516,581,474,580,449,558)))
    smile_art.alpha_composite(cut(Image.new("RGB",SIZE,(225,138,131)),
                                  ImageChops.multiply(tongue,smile)))
    teeth = polygon(curve((424,530),(462,545,525,545,565,529),
                          (551,548,455,557,424,530)))
    smile_art.alpha_composite(cut(Image.new("RGB",SIZE,(255,241,222)),teeth))
    save("mouthSmile",smile_art,"mouthSmile")

    frown = polygon(curve((439,562),(461,551,474,535,496,536),
                          (517,534,535,551,555,561),(536,555,513,543,497,543),
                          (481,544,461,556,439,562)))
    smirk = polygon(curve((426,545),(463,551,483,558,510,550),
                          (534,544,551,532,568,524),(552,544,535,552,512,557),
                          (478,568,445,553,426,545)))
    lip_ink = Image.new("RGB",SIZE,(84,46,42))
    save("mouthFrown",cut(lip_ink,frown),"mouthFrown")
    save("mouthWink",cut(lip_ink,smirk),"mouthWink")
    round_lip = polygon(curve((497,515),(515,514,526,529,525,549),
                              (525,568,514,586,498,586),(480,586,468,571,468,550),
                              (468,530,478,516,497,515)))
    round_art = cut(Image.new("RGB",SIZE,(105,54,52)),round_lip)
    round_inner = polygon(curve((496,522),(511,520,519,534,519,551),
                                (518,567,509,580,498,580),(485,580,474,568,474,550),
                                (474,536,482,524,496,522)))
    round_art.alpha_composite(cut(Image.new("RGB",SIZE,(98,47,54)),round_inner))
    tongue = polygon(curve((476,561),(485,553,508,551,517,563),
                           (512,582,486,590,476,561)))
    round_art.alpha_composite(cut(Image.new("RGB",SIZE,(204,119,126)),
                                  ImageChops.multiply(tongue,round_inner)))
    save("mouthRound",round_art,"mouthRound")

    (Path.cwd() / "features-layout.json").write_text(json.dumps(layout,indent=2),encoding="utf-8")
    (Path.cwd() / "features-guides.json").write_text(json.dumps(guides,indent=2),encoding="utf-8")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("reference",type=Path)
    build(parser.parse_args().reference)
