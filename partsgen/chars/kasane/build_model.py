"""Assemble registered source textures into the Keshin2D canonical coordinate system."""
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
# The chin (659,677) is registered to the engine's neutral chin (1500,1167).


HEAD = {
    "body": ("シャツ", "上半身", 0),
    "shoulderShadow": ("肩の接地影", "上半身/肩の相棒", 1),
    "robotBase": ("相棒の台座", "上半身/肩の相棒", 2),
    "robotHead": ("相棒の頭", "上半身/肩の相棒", 3),
    "hairBack": ("後頭部", "後ろ髪", 10),
    "faceBase": ("輪郭ベース", "頭/顔/輪郭", 20),
    "hairL": ("前髪6R", "頭/前髪", 50),
    "hairR": ("前髪7L", "頭/前髪", 51),
    "hairFringeL": ("前髪2R", "頭/前髪", 52),
    "hairFringeR": ("前髪3L", "頭/前髪", 53),
    "hairFringeC": ("前髪1", "頭/前髪", 54),
    "hairAhoge": ("アホ毛", "結び髪", 55),
    "glasses": ("眼鏡", "頭/ピン留め", 70),
}
MOUTH = {"mouthClosed": "closed", "mouthOpen": "a", "mouthSmall": "small",
         "mouthSmile": "smile", "mouthWink": "smirk", "mouthFrown": "frown", "mouthRound": "round"}
ROBOT_POSES = {
    "robotSmile": "笑顔",
    "robotSurprise": "驚き",
    "robotWorried": "困り顔",
    "robotWink": "ウインク",
}
HAIR_TIPS = {"hairL": [425,579], "hairR": [891,580],
             "hairFringeL": [538,557], "hairFringeR": [791,553],
             "hairFringeC": [609,459], "hairAhoge": [556,142]}
EYE = {"eyeWhite": ("白目", 31), "iris": ("瞳ベース", 32),
       "upperLash": ("アイライン線", 35), "lowerLash": ("下まつげ", 33),
       "closed": ("閉じ目", 36), "crease": ("目キー_corner", 34),
       "smileClosed": ("目キー_smileClosed", 36),
       "smileNarrow": ("目キー_smileNarrow", 36), "brow": ("眉毛", 60)}


def mapping(row):
    role = row["id"]
    if role in ROBOT_POSES:
        return "相棒の" + ROBOT_POSES[role], "上半身/肩の相棒", 4
    if role in HEAD:
        return HEAD[role]
    if role in MOUTH:
        return "口キー_" + MOUTH[role], "頭/顔/口", 30
    for prefix, (name, order) in EYE.items():
        if role in (prefix + "L", prefix + "R"):
            side = "R" if role.endswith("L") else "L"
            return name + side, ("頭/顔/眉毛" if prefix == "brow" else "頭/顔/瞳" + side), order
    raise ValueError(f"Unrecognized part {role!r}")


def sample(values, position):
    position = max(0, min(len(values) - 1, position))
    i = math.floor(position)
    j = min(i + 1, len(values) - 1)
    return values[i] + (values[j] - values[i]) * (position - i)


def column_edges(layer, textures, level=95):
    mask = textures[layer["src"]].point(lambda a: 255 if a >= level else 0)
    # Curves are sampled at one pixel in model space, as in partsgen/build2.py.
    mask = mask.resize((layer["w"], layer["h"]), Image.Resampling.NEAREST)
    x0, _, x1, _ = mask.getbbox()
    top, bottom = [], []
    for x in range(x0, x1):
        bounds = mask.crop((x, 0, x + 1, mask.height)).getbbox()
        if bounds:
            top.append(layer["y"] + bounds[1])
            bottom.append(layer["y"] + bounds[3])
        else:
            top.append(top[-1] if top else layer["y"])
            bottom.append(bottom[-1] if bottom else layer["y"] + 1)
    return {"xa": layer["x"] + x0, "xb": layer["x"] + x1 - 1, "U": top, "L": bottom}


def make_face(layer, textures):
    mask = textures[layer["src"]].point(lambda a: 255 if a >= 127 else 0)
    mask = mask.resize((layer["w"], layer["h"]), Image.Resampling.NEAREST)
    _, y0, _, y1 = mask.getbbox()
    widths = []
    for y in range(y0, y1):
        x0, _, x1, _ = mask.crop((0, y, mask.width, y + 1)).getbbox()
        widths.append((x1 - x0) / 2)
    return {"y0": layer["y"] + y0, "R": widths, "cx": 1500}


def midpoint(layer):
    return [layer["x"] + layer["w"] / 2, layer["y"] + layer["h"] / 2]


def apply_lashes(parts, layers, curves, eye_keys, scale):
    # Keep the original white and iris guides. The open and closed art has
    # 24 pixels of padding at the outer corner and 12 above the lid.
    for side, image_side in (("L", "R"), ("R", "L")):
        for key, stem in (("open", "upperLash"), ("closed", "closed"),
                          ("smileClosed", "smileClosed")):
            filename = stem + image_side + ".png"
            source = HERE / "lashes" / filename
            shutil.copyfile(source, parts / filename)
            with Image.open(source) as image:
                alpha = image.getchannel("A")
            matches = [layer for layer in layers if layer["src"] == filename]
            for layer in matches:
                if key != "smileClosed":
                    if image_side == "L":
                        layer["x"] -= round(24 * scale)
                    layer["y"] -= round(12 * scale)
                    layer["w"] += round(24 * scale)
                    layer["h"] += round(20 * scale)
            layer = matches[0]
            lid = eye_keys[side][key]
            start = curves["eye" + side]["xa"] - layer["x"]
            for i, old_top in enumerate(lid["T"]):
                x = math.floor((start + i) / scale)
                if not 0 <= x < alpha.width:
                    continue
                ys = [y for y in range(alpha.height) if alpha.getpixel((x, y)) >= 110]
                if not ys:
                    continue
                top = layer["y"] + round(scale * ys[0])
                if key == "open":
                    lid["T"][i] = min(old_top, top)
                else:
                    lid["T"][i] = top
                    lid["B"][i] = lid["L"][i] = layer["y"] + round(scale * (ys[-1] + 1))


    # The tips extend past the opaque pixels. Preserve the fitted inner
    # corner guides there, including the one-pixel offset of upperLashR.
    eye_keys["L"]["open"]["T"][6:8] = [749, 749]
    for side, start in (("L", 0), ("R", 182)):
        closed = eye_keys[side]["closed"]
        closed["T"][start:start + 2] = [785, 785]
        for edge in ("B", "L"):
            closed[edge][start:start + 2] = [787, 787]


def build(folder):
    for script, *args in [
        ("head/build.py",),
        ("features/build.py", HERE / "reference.png"),
        ("stackchan/build.py",),
        ("stackchan_mount.py",),
    ]:
        subprocess.run([sys.executable, "-I", HERE / script, *args], cwd=folder, check=True)
    (folder / "parts/stackchan.png").unlink()
    settings = json.loads((HERE / "char.json").read_text("utf8"))
    del settings["model_builder"]
    scale = settings["fit"]["s"]
    dx, dy = settings["fit"]["ox"], settings["fit"]["oy"]
    parts = folder / "parts"
    layout = []
    for group in ["head", "features", "stackchan"]:
        data = json.loads((folder / (group + "-layout.json")).read_text(encoding="utf-8-sig"))
        layout.extend(data if isinstance(data, list) else data["layers"])
    layers, textures = [], {}
    clumps = {}
    for row in sorted(layout, key=lambda row: mapping(row)[2]):
        name, path, _ = mapping(row)
        filename = row["file"]
        with Image.open(parts / filename) as im:
            if im.size != (row["w"], row["h"]):
                raise ValueError(f"Crop size mismatch: {filename} {im.size}")
            textures[filename] = im.convert("RGBA").getchannel("A")
        layer = dict(id=len(layers), name=name, path=path, src=filename,
                     x=round(scale * row["x"] + dx), y=round(scale * row["y"] + dy),
                     w=round(scale * row["w"]), h=round(scale * row["h"]),
                     opacity=1.0, blend="normal", clip=False, hidden=False)
        layers.append(layer)
        if row["id"] in ROBOT_POSES:
            layer.update(expressionKey=name, hidden=True)
        if row["id"] in HAIR_TIPS:
            def canonical(point):
                return [round(dx + scale * point[0]), round(dy + scale * point[1])]
            role = row["id"]
            group = "side" if role in ("hairL", "hairR") else "bangs"
            clumps[name] = {"g": group, "root": canonical(row["pivot"]),
                            "tip": canonical(HAIR_TIPS[role])}
    names = {layer["name"]: layer for layer in layers}
    curves = {"face": make_face(names["輪郭ベース"], textures)}
    guides = json.loads((folder / "features-guides.json").read_text(encoding="utf8"))
    eye_keys = {}
    for side in ("R", "L"):
        eye = column_edges(names["白目" + side], textures)
        upper = column_edges(names["アイライン線" + side], textures)
        guide = guides["eye" + side]
        eye["iris"] = [dx + scale * guide["iris"][0], dy + scale * guide["iris"][1]]
        eye["lash"] = {"xa": upper["xa"], "xb": upper["xb"], "Y": upper["L"]}
        curves["eye" + side] = eye
        closed = column_edges(names["閉じ目" + side], textures)
        xs = range(eye["xa"], eye["xb"] + 1)
        top = [min(y - 1, sample(upper["U"], x - upper["xa"])) for x, y in zip(xs, eye["U"])]
        closed_top = [sample(closed["U"], x - closed["xa"]) for x in xs]
        closed_bottom = [sample(closed["L"], x - closed["xa"]) for x in xs]
        eye_keys[side] = {
            "open": {"T": top, "B": eye["U"], "L": eye["L"], "closed": False},
            "closed": {"T": closed_top, "B": closed_bottom, "L": closed_bottom, "closed": True},
        }
        for key in ["smileClosed", "smileNarrow"]:
            lash = column_edges(names["目キー_" + key + side], textures)
            t = [sample(lash["U"], x - lash["xa"]) for x in xs]
            b = [sample(lash["L"], x - lash["xa"]) for x in xs]
            # Raised cheeks lift the lower lid during the open half of a wink.
            low = b if key == "smileClosed" else [
                v + 0.64 * (lo - hi) for v, lo, hi in zip(b, eye["L"], eye["U"])]
            eye_keys[side][key] = {"T": t, "B": b, "L": low, "closed": key == "smileClosed"}
        # Keshin2D paints the wide key with the registered open lash texture.
        wide = dict(names["アイライン線" + side], id=len(layers), name="目キー_wide" + side)
        layers.append(wide)
        expansion = [(low-high)*0.15 for high,low in zip(eye["U"],eye["L"])]
        eye_keys[side]["wide"] = {
            "T": [v - dy for v,dy in zip(top,expansion)],
            "B": [v - dy for v,dy in zip(eye["U"],expansion)],
            "L": [v + dy*0.45 for v,dy in zip(eye["L"],expansion)], "closed": False}
        names["アイライン線" + side]["name"] = "目キー_open" + side
        names["閉じ目" + side]["name"] = "目キー_closed" + side
        brow = names.get("眉毛" + side)
        curves["brow" + side] = midpoint(brow) if brow else [eye["iris"][0], eye["iris"][1] - 160]
    lip_x, lip_y = dx + scale * 659, dy + scale * 600
    vowels = {"i": ("small", 1.35, 0.82), "u": ("round", 0.64, 0.50),
              "e": ("smile", 0.90, 0.88), "o": ("round", 1.0, 1.0)}
    for vowel, (base, width, height) in vowels.items():
        texture = names["口キー_" + base]
        layer = dict(texture, id=len(layers), name="口キー_" + vowel,
                     x=round(lip_x + (texture["x"] - lip_x) * width),
                     y=round(lip_y + (texture["y"] - lip_y) * height),
                     w=round(texture["w"] * width), h=round(texture["h"] * height))
        layers.append(layer)
        names[layer["name"]] = layer
    mouth_keys = {}
    for key in [*MOUTH.values(), *vowels]:
        layer = names["口キー_" + key]
        profile = column_edges(layer, textures, level=65)
        if key == "closed":
            curves["mouth"] = {"xa": profile["xa"], "xb": profile["xb"],
                               "Y": [(u + l) / 2 for u, l in zip(profile["U"], profile["L"])]}
        count = 33
        reduce_curve = lambda values: [round(sample(values, i * (len(values)-1) / (count-1)), 2) for i in range(count)]
        mouth_keys[key] = {"xa": profile["xa"], "xb": profile["xb"],
                           "U": reduce_curve(profile["U"]), "Lo": reduce_curve(profile["L"]), "open": key not in {"closed", "frown", "smirk"}}
    # Upstream initializes the legacy mouth mesh even when the key mouth is enabled.
    empty_name = "mouth-empty.png"
    Image.new("RGBA", (2, 2)).save(parts / empty_name)
    for name in ["口内", "舌", "リップ", "下唇線"]:
        alias = dict(names["口キー_closed"], id=len(layers), name=name, hidden=True)
        if name != "下唇線":
            alias.update(src=empty_name, w=2, h=2)
        layers.append(alias)
    apply_lashes(parts, layers, curves, eye_keys, scale)
    model = {**settings, "hairClumps": clumps, "keyMouth": {**settings["keyMouth"], "keys": mouth_keys},
             "keyEye": eye_keys, "curves": curves, "layers": layers}
    (folder / "model.json").write_text(json.dumps(model, ensure_ascii=False,
                                      separators=(",", ":")), encoding="utf8")
    return model


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
