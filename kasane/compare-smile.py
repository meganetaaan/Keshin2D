from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
f=ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc",17)
sheet=Image.new("RGB",(1000,410),"#f5eddf");d=ImageDraw.Draw(sheet)
for i,(folder,label) in enumerate([("expression-final","修正前"),("smile-final","修正後")]):
 im=Image.open(Path(folder)/"expression-smile.png").convert("RGBA").crop((335,319,665,561)).resize((500,367),Image.Resampling.LANCZOS)
 sheet.paste(im,(500*i,40),im);d.text((500*i+15,7),label,font=f,fill="#332e29")
sheet.save("delivery/verification/smile-lashes.jpg",quality=96)
