"""Export the five captured poses and compose their face comparison."""
import argparse
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
poses = [("neutral","通常"),("smile","笑顔"),("surprise","驚き"),("worried","困り顔"),("wink","ウインク")]

def export(frames):
    directory = root / "expressions"
    directory.mkdir(exist_ok=True)
    sheet = Image.new("RGB", (1200, 324), "#f3eee2")
    draw = ImageDraw.Draw(sheet)
    companions = Image.new("RGB",(5*198,225),"#f3eee2")
    companion_labels = ImageDraw.Draw(companions)
    font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 19)
    baseline = None
    for i,(name,label) in enumerate(poses):
        img = Image.open(frames / ("expression-"+name+".png")).convert("RGBA")
        if img.getchannel("A").getextrema() != (0,255):
            raise ValueError("Expected transparency in " + name)
        img.save(directory / (label+".png"))
        shoulder = img.crop((181,504,379,702))
        companions.paste(shoulder,(i*198,0),shoulder)
        companion_labels.text((i*198+99,210),label,font=font,fill="#302c26",anchor="mm")
        portrait = img.crop((285,222,715,714))
        if baseline is None:
            baseline = portrait.convert("RGB")
        elif not ImageChops.difference(baseline,portrait.convert("RGB")).getbbox():
            raise ValueError("Identical expression " + name)
        portrait.thumbnail((240,278), Image.Resampling.LANCZOS)
        x = i*240
        sheet.paste(portrait,(x,5),portrait)
        draw.text((x+120,298),label,font=font,fill="#302c26",anchor="mm")
    sheet.save(root / "verification/presets.jpg",quality=94)
    companions.save(root / "verification/companion-faces.png")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("frames",type=Path)
    export(parser.parse_args().frames)
