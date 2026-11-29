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
PARTS = Path.cwd() / "parts"
PARTS.mkdir(exist_ok=True, parents=True)

def load(path):
    return np.array(Image.open(path).convert("RGBA"))

W, H = 1312, 1199
y, x = np.mgrid[:H, :W]
layout = []


def register(filename, horizontal_scale, source_x, target_x, source_rows, target_rows):
    art = load(HERE / filename)
    map_x = (source_x + (x - target_x) / horizontal_scale).astype(np.float32)
    map_y = np.interp(y, target_rows, source_rows).astype(np.float32)
    return cv2.remap(art, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)


# Match the eye line, chin, collar and hem independently so changing the
# standing height of the new drawing doesn't move the tracked facial features.
bald = register("cel-body.png", 0.866, 653, 658,
                [-140, 68, 389, 472, 516, 625, 716, 844, 1179, 1250],
                [0, 197, 475, 546, 578, 676, 762, 877, 1167, 1230])
hair = register("cel-hair.png", 0.863, 658, 656,
                [-10, 54, 131, 217, 354, 545, 589, 666, 777, 1200],
                [0, 58, 120, 183, 304, 461, 498, 575, 674, 1199])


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


# The jaw line and both ends of the hoodie are extracted separately. A short
# extension behind the chin lets the face move without uncovering the canvas.
jaw_x = 658 + 0.866 * (np.arange(500, 811, 10) - 653)
jaw_ink = [498, 517, 535, 549, 560, 568, 576, 582, 589, 594, 600,
           605, 609, 614, 618, 621, 620, 617, 613, 609, 604, 598,
           593, 586, 580, 572, 563, 553, 541, 524, 503, 508]
jaw_y = np.interp(np.array(jaw_ink) + 4, [472, 516, 625, 716], [546, 578, 676, 762])
jaw_line = np.interp(np.arange(W), jaw_x, jaw_y)
face_region = (y <= jaw_line[None,:]) | ((y<595)&((x<525)|(x>790)))
face_alpha = bald[:,:,3] * face_region
face_alpha[(x<449)|(x>862)|(y<189)] = 0
save("faceBase", bald, face_alpha, 20, [658,532])

torso = bald.copy()
take = (y>=640) & (y > jaw_line[None,:] + 2)
torso[:,:,3] = np.where(take,torso[:,:,3],0)
neck = np.zeros_like(bald)
neck_m = polygon([(600,617),(713,617),(714,667),(714,694),(603,694),(602,669)])
for row in range(616,695):
    neck[row,594:723,:3] = bald[684,594:723,:3]
neck[:,:,3] = neck_m
# A turn lifts the nape away from the left collar. Keep the recessed
# shadow on the torso so it still covers the join when the hair moves.
collar_back = Image.new("RGBA", (W, H), (66, 40, 33, 0))
collar_back.putalpha(Image.fromarray(polygon([
    (551, 652), (562, 632), (588, 618), (610, 616),
    (617, 626), (615, 665), (594, 678), (564, 671),
])))
collar_back.alpha_composite(Image.fromarray(neck))
torso = np.array(Image.alpha_composite(collar_back, Image.fromarray(torso)))
save("body",torso,torso[:,:,3],0,[658,718])

# Remove isolated transparent-edge speckles before splitting the painted wig.
alpha = hair[:,:,3].copy()
opaque = np.uint8(alpha>120)
count, labels, stats, _ = cv2.connectedComponentsWithStats(opaque,8)
largest = 1+np.argmax(stats[1:,cv2.CC_STAT_AREA])
kept = cv2.dilate(np.uint8(labels==largest),np.ones((5,5),np.uint8))
alpha *= kept
art = hair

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
        # The hidden nape takes the flat cast shadow of the visible back locks.
        shade = backing[:, :, 0] > 99
        backing[:, :, :3] = np.where(shade[:, :, None], [107, 62, 47], [66, 40, 33])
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
    ink = np.full_like(bald, (70, 43, 35, 255))
    save("brow"+side,ink,mask,60,[570 if side=="L" else 749,396])

(Path.cwd() / "head-layout.json").write_text(json.dumps(layout,ensure_ascii=False,indent=2),encoding="utf8")
