"""Build Kasane's registered torso, head underpainting, hair locks and brows.

Inputs are registered on the reference's 1312 × 1199 transparent canvas.
Requires Python, Pillow, NumPy and OpenCV.
"""
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
PARTS = HERE.parents[1] / "models/kasane/parts"
PARTS.mkdir(exist_ok=True, parents=True)

def load(path):
    return np.array(Image.open(path).convert("RGBA"))

src = load(HERE.parent / "reference.png")
bald = load(HERE / "blank.png")
clean = load(HERE / "no-glasses.png")
hair = load(HERE / "hair.png")
H, W = src.shape[:2]
y, x = np.mgrid[:H, :W]
layout = []

def save(name, rgba, alpha, z, pivot):
    rgba = rgba.copy()
    alpha = np.clip(alpha, 0, 255).astype(np.uint8)
    # Generated transparent canvases may contain isolated low-alpha pixels.
    alpha[alpha < 7] = 0
    rgba[:, :, 3] = alpha
    im = Image.fromarray(rgba)
    left, top, right, bottom = im.getbbox()
    im.crop((left, top, right, bottom)).save(PARTS / (name + ".png"))
    layout.append(dict(id=name, role=name, file=name+".png", x=left, y=top,
                       w=right-left,h=bottom-top,z=z,pivot=pivot))

def polygon(points):
    mask = np.zeros((H, W), np.uint8)
    cv2.fillPoly(mask, [np.round(points).astype(np.int32)], 255,
                 lineType=cv2.LINE_AA)
    return mask

def mix(a,b,f):
    return np.uint8(np.round(a * (1-f[:,:,None]) + b * f[:,:,None]))

# The jaw line and both ends of the hoodie are extracted separately. A short
# extension behind the chin lets the face move without uncovering the canvas.
jaw_x = [510,525,540,555,575,595,615,635,650,659,669,685,705,724,744,765,780,790,810]
jaw_y = [552,569,600,622,639,649,659,669,675,676,674,669,658,647,636,619,598,576,548]
jaw_line = np.interp(np.arange(W),jaw_x,jaw_y)
for i in range(554,766):
    expected = round(jaw_line[i])
    lo = expected-3
    jaw_line[i] = lo + np.argmin(bald[lo:expected+4,i,0]) + 1
face_region = (y <= jaw_line[None,:]) | ((y<595)&((x<525)|(x>790)))
face_alpha = bald[:,:,3] * face_region
face_alpha[(x<449)|(x>862)|(y<189)] = 0
save("faceBase", bald, face_alpha, 20, [658,532])

torso = mix(bald,src,np.clip((y-680)/18,0,1))
take = (y>=640) & ~face_region
torso[:,:,3] = np.where(take,torso[:,:,3],0)
neck = np.zeros_like(src)
neck_m = polygon([(600,617),(718,617),(722,667),(720,694),(596,694),(594,669)])
for row in range(616,695):
    neck[row,594:723,:3] = bald[684,594:723,:3]
neck[:,:,3] = neck_m
torso = np.array(Image.alpha_composite(Image.fromarray(neck),Image.fromarray(torso)))
save("body",torso,torso[:,:,3],0,[658,718])

# Use the generated cutout for the strand silhouettes. Restore reference
# texture across the large visible surfaces, retaining reconstructed pixels
# under glasses and around each bang's inner edge.
alpha = hair[:,:,3].copy()
opaque = np.uint8(alpha>120)
count, labels, stats, _ = cv2.connectedComponentsWithStats(opaque,8)
largest = 1+np.argmax(stats[1:,cv2.CC_STAT_AREA])
kept = cv2.dilate(np.uint8(labels==largest),np.ones((5,5),np.uint8))
alpha *= kept
interior = cv2.distanceTransform(np.uint8(alpha>200),cv2.DIST_L2,5)
restore = np.clip((interior-3)/6,0,1)
restore[(y>382)&(y<415)&(x>504)&(x<806)] = 0
restore[(y>423)&(y<566)&(x>460)&(x<858)] = 0
restore[(y>620)&(x>470)&(x<850)] = 0
restore = cv2.GaussianBlur(restore,(0,0),3) * np.clip((interior-1)/4,0,1)
art = mix(hair,src,restore)

def cubic(a,b,c,d):
    t = np.linspace(0,1,100)[:,None]
    return (1-t)**3*a + 3*(1-t)**2*t*b + 3*(1-t)*t*t*c + t**3*d

def curve(a,b,c,d):
    return cubic(*(np.asarray(p) for p in (a,b,c,d))).tolist()

def left_of(points):
    return polygon([(0,0),*points,(0,H)]) > 127

# These boundaries follow painted strand seams from crown to free edge.
outer_l = curve((682,183),(632,142),(495,196),(492,424)) + curve((492,424),(489,480),(495,508),(522,549))
outer_r = curve((683,184),(753,132),(856,287),(840,456)) + curve((840,456),(837,491),(819,525),(790,553))
mid_l = curve((682,186),(631,186),(571,355),(568,454))
mid_r = curve((683,185),(713,191),(737,282),(727,307)) + curve((727,307),(725,362),(716,434),(687,466))
left = left_of([(682,0),*outer_l,(545,H)])
right = ~left_of([(683,0),*outer_r,(775,H)])
center_l = left_of([(682,0),*mid_l,(563,H)])
center_r = ~left_of([(683,0),*mid_r,(687,H)])
side_l = polygon([*curve((681,183),(596,142),(470,259),(436,382)),
                  *curve((436,382),(406,464),(410,571),(511,595)),
                  *curve((511,595),(483,579),(464,548),(461,522)),
                  (469,475),(486,477),(528,543),(530,463),(620,287)])
side_r = polygon([*curve((685,183),(774,139),(848,254),(868,370)),
                  *curve((868,370),(892,457),(912,553),(811,589)),
                  *curve((811,589),(842,569),(858,540),(857,515)),
                  (849,477),(833,477),(790,540),(781,460),(729,287)])
back = ((left&(side_l==0))|(right&(side_r==0))|(y>555))
ahoge = polygon([(540,0),(735,0),(735,123),(716,131),
                  *curve((716,131),(707,156),(692,171),(685,182)),
                  *curve((685,182),(694,157),(697,148),(692,134)),
                  (680,120),(610,119),(557,142),(540,139)])>127
behind_jaw = (y>568)&(x>505)&(x<809)
index = np.select([ahoge,back|behind_jaw|(y>600),left,right,center_l,center_r],
                  [6,0,1,2,3,4],default=5)
index[(y<184)&~ahoge] = 0
index[(side_l>0)&left&(y>555)] = 1
index[(side_r>0)&right&(y>555)] = 2

# The lower rows of both ears belong to the face. Preserve exactly the side
# strand in front of each ear, even when it originally passed under a temple.
ear_paths = [
    [(438,443),(505,443),(499,467),(501,485),(508,501),(518,512),(527,519),
     (516,514),(505,507),(502,503),(508,516),(519,528),(524,532),(513,524),
     (507,520),(513,530),(521,537),(511,531),(501,518),(496,507),(492,496),
     (488,486),(484,481),(479,478),(472,477),(468,479),(465,483),(462,490),
     (460,501),(461,517),(465,530),(469,538),(480,549),(497,562),(514,574),
     (520,577),(522,588),(435,590)],
    [(876,443),(807,443),(811,467),(812,478),(811,493),(807,504),(800,514),
     (808,510),(816,501),(811,514),(804,523),(796,530),(804,525),(811,518),
     (818,508),(823,496),(830,485),(836,480),(841,477),(846,478),(850,481),
     (854,487),(857,498),(857,515),(855,528),(849,539),(838,550),(821,563),
     (805,575),(796,578),(791,588),(878,590)],
]
for side,points in enumerate(ear_paths):
    boundary = polygon(points)
    x1,x2 = (451,531) if side==0 else (786,865)
    zone = np.uint8((y>451)&(y<582)&(x>x1)&(x<x2))
    fade = np.clip(cv2.distanceTransform(zone,cv2.DIST_L2,5)/8,0,1)
    alpha = np.uint8(np.round((1-fade)*alpha+fade*boundary))
    art = mix(art,clean,fade)

entries = [
    ("hairBack",10,[658,215]),("hairL",50,[580,190]),("hairR",51,[756,190]),
    ("hairFringeL",52,[658,191]),("hairFringeR",53,[701,190]),
    ("hairFringeC",54,[680,192]),("hairAhoge",55,[686,163]),
]
for i,(name,z,pivot) in enumerate(entries):
    own = np.uint8((index==i)&(alpha>0))
    mask = alpha * own
    # Extend each seam under its next front-facing lock with the nearest
    # texture of this lock. The face opening remains fully transparent.
    dist,nearest = cv2.distanceTransformWithLabels(1-own,cv2.DIST_L2,5,
                                   labelType=cv2.DIST_LABEL_PIXEL)
    apron = ((index>i)&(alpha>0)&(dist<11))
    nearest_y,nearest_x = np.nonzero(own)
    rgb = art.copy()
    if apron.any():
        take = nearest[apron]-1
        rgb[apron]=art[nearest_y[take],nearest_x[take]]
        mask[apron]=alpha[apron]
    if i==0:
        backing = load(HERE / "rear.png")
        # The reference neck is in front of the nape. Leave room for it
        # underneath the moving head in the viewer's fixed torso draw order.
        cap = polygon([(306,98),(1000,98),(1000,700),(724,700),
                       *curve((724,700),(724,652),(749,631),(724,626)),
                       *curve((724,626),(691,617),(627,617),(592,626)),
                       *curve((592,626),(571,632),(594,665),(594,700)),(306,700)])
        inside = cv2.erode(backing[:,:,3],np.ones((11,11),np.uint8))
        backing[:,:,3] = np.minimum(cap,inside)
        rgb[:,:,3] = mask
        rgb = np.array(Image.alpha_composite(Image.fromarray(backing),Image.fromarray(rgb)))
        mask = rgb[:,:,3]
    save(name,rgb,mask,z,pivot)

# The eyebrows cross over the hair in the original illustration. Their masks
# follow the upper and lower taper of each stroke in the artwork.
for side,top,bottom in [
    ("L",curve((514,405),(551,385),(595,385),(619,404)),
         curve((619,404),(590,393),(550,391),(514,405))),
    ("R",curve((697,404),(726,385),(767,383),(802,405)),
         curve((802,405),(768,391),(729,393),(697,404))),
]:
    mask = polygon(top+bottom)
    weight = np.clip((162-src[:,:,0].astype(float))/75,0,1)
    save("brow"+side,src,mask*weight,60,[570 if side=="L" else 749,396])

(HERE/"layout.json").write_text(json.dumps(layout,ensure_ascii=False,indent=2),encoding="utf8")
