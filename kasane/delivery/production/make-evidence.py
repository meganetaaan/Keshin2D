"""Make a GIF and two contact sheets from the running browser's captured frames."""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageStat, ImageChops

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("frames", type=Path)
    args = parser.parse_args()
    frames = args.frames
    output = Path(__file__).resolve().parents[1] / "verification"
    output.mkdir(exist_ok=True)
    def load(name):
        with Image.open(frames / (name + ".jpg")) as img:
            return img.convert("RGB")
    def sheet(pairs, cols, outfile, face=False):
        tile = (255,210) if face else (225,205)
        rows = (len(pairs)+cols-1)//cols
        canvas = Image.new("RGB",(cols*tile[0],rows*(tile[1]+29)), "#f4f1e7")
        draw = ImageDraw.Draw(canvas)
        font=ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc",15)
        for i,(name,label) in enumerate(pairs):
            img = load(name)
            if face:
                w,h=img.size
                img=img.crop((w*.5-h*.222,h*.25,w*.5+h*.222,h*.62))
            thumb=ImageOps.contain(img,tile,method=Image.Resampling.LANCZOS)
            x=(i%cols)*tile[0]; y=(i//cols)*(tile[1]+29)
            canvas.paste(thumb,(x+(tile[0]-thumb.width)//2,y+(tile[1]-thumb.height)//2))
            draw.text((x+10,y+tile[1]+2),label,fill="#302f2a",font=font)
        canvas.save(output / outfile,quality=90)
    sheet([("leftUp","左上"),("up","上"),("rightUp","右上"),("left","左"),("front","正面"),("right","右"),("leftDown","左下"),("down","下"),("rightDown","右下")],3,"directions.jpg")
    sheet([("front","眼鏡あり"),("bare","眼鏡なし"),("gazeLeft","視線・左"),("gazeRight","視線・右"),("gazeUp","視線・上"),("gazeDown","視線・下"),("half","半目"),("closed","閉じ目"),("openMouth","開口")],3,"expressions.jpg",True)
    ref=Image.open(output.parent/"production/reference.png").convert("RGBA")
    front=load("front")
    w,h=front.size
    scale=h/1150
    radius=196
    ref_box=(659-radius,463-radius,659+radius,463+radius)
    preview_crop=(w/2-radius*scale,h/2+(463-radius-611)*scale,
                  w/2+radius*scale,h/2+(463+radius-611)*scale)
    compare=Image.new("RGB",(640,350),"#eee8dc")
    orig=ref.crop(ref_box).resize((320,320),Image.Resampling.LANCZOS)
    compare.paste(orig,(0,0),orig)
    compare.paste(front.crop(preview_crop).resize((320,320),Image.Resampling.LANCZOS),(320,0))
    label=ImageDraw.Draw(compare)
    font=ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc",15)
    shoulder_sheet=Image.new("RGB",(780,262),"#eee8dc")
    labels=ImageDraw.Draw(shoulder_sheet)
    for index,(name,caption) in enumerate([("shoulder-off","非表示"),("shoulder-on","肩に乗せた状態"),("leftUp","顔を左上に向けた状態")]):
        shoulder=load(name).crop((w/2+(250-659)*scale,h/2+(563-611)*scale,
                                  w/2+(555-659)*scale,h/2+(832-611)*scale))
        shoulder_sheet.paste(shoulder.resize((260,228),Image.Resampling.LANCZOS),(260*index,0))
        labels.text((260*index+10,234),caption,font=font,fill="#302f2a")
    shoulder_sheet.save(output/"shoulder.jpg",quality=95)
    label.text((12,325),"添付の元絵",fill="#302f2a",font=font)
    label.text((332,325),"ブラウザの正面表示",fill="#302f2a",font=font)
    compare.save(output/"reference-comparison.jpg",quality=94)
    for name in ("bare","talk","openMouth"):
        im=load(name)
        points=[(x,y) for x in range(w//2-25,w//2+25)
                      for y in range(round(h*.47),round(h*.52)) if im.getpixel((x,y))[1]<116]
        xs,ys=zip(*points)
        print(name,"mouth ink bbox",min(xs),min(ys),max(xs),max(ys))
    animation = [ImageOps.contain(load(p.stem),(480,480),method=Image.Resampling.LANCZOS) for p in sorted(frames.glob("frame*.jpg"))]
    atlas=Image.new("RGB",(animation[0].width*4,animation[0].height*2))
    for i,frame in enumerate(animation[::max(1,len(animation)//8)][:8]):
        atlas.paste(frame,((i%4)*frame.width,(i//4)*frame.height))
    palette=atlas.quantize(colors=256,method=Image.Quantize.MEDIANCUT)
    indexed=[frame.quantize(palette=palette,dither=Image.Dither.NONE) for frame in animation]
    times=json.loads((frames / "timings.json").read_text())
    lengths=[max(30,b-a) for a,b in zip(times,times[1:])]+[150]
    indexed[0].save(output/"kasane.gif",save_all=True,append_images=indexed[1:],duration=lengths,loop=0,optimize=True)
    print(f"{len(indexed)} browser captures, GIF duration {sum(lengths)/1000:.1f}s")
    for name,base in [("left","front"),("right","front"),("gazeLeft","bare"),("gazeRight","bare"),("half","bare"),("closed","bare"),("openMouth","bare"),("blink","bare"),("talk","bare"),("wind","bare")]:
        difference=ImageChops.difference(load(name),load(base))
        print(name, [round(x,3) for x in ImageStat.Stat(difference).mean])
if __name__=="__main__":
    main()
