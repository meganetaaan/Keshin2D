"""Package Keshin2D's WebGL viewer for file:// with local model textures."""
import argparse
import base64
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError(f"Expected one occurrence of {before!r} in upstream viewer")
    return source.replace(before, after)


def classic_module(source):
    names = re.findall(r"^export (?:async )?(?:function|const) (\w+)", source, re.M)
    return "(() => {\n" + re.sub("^export ", "", source, flags=re.M) + "\nreturn {" + ", ".join(names) + "};\n})()"


def make_engine(upstream):
    source = (upstream / "js/avatar.js").read_text(encoding="utf8")
    replacements = {
        "import.meta.url": "location.href",
        "const q = new URLSearchParams(location.search);": """const q = new URLSearchParams('mode=manual&model=kasane&eyeR=1&bg=transparent&ui=0');
let wind = 0;
let hairGain = 1;""",
        "const model = await (await fetch(MODEL_DIR + '/model.json')).json();": "const model = window.KASANE_MODEL;",
        "im.src = MODEL_DIR + '/parts/' + L.src;": "im.src = window.KASANE_TEXTURES[L.src];",
        "const LS = await import('./lipsync.js?v=' + JS_V);": "const LS = " + classic_module((upstream / "js/lipsync.js").read_text(encoding="utf8")) + ";",
        "(await import('./keyshape.js?v=' + JS_V)).setupKeyShapes": "(" + classic_module((upstream / "js/keyshape.js").read_text(encoding="utf8")) + ").setupKeyShapes",
        "fetch('models/index.json')": "Promise.resolve({ok: false})",
        "const fixedView = q.has('cx') || q.has('cy') || q.has('zoom');": "const fixedView = true;",
        "cur.mouthOpen > 0.01 && !Object.keys(em).some((n) => n !== 'closed' && km.K[n] && km.K[n].open)": "cur.mouthOpen > 0.01",
        "const rest = -roll * g.grav - flow": "const rest = wind * (g === SWAY.ahoge ? -0.040 : 0.026) - roll * g.grav - flow",
        "let a = HAIR_BEND * (phi *": "let a = hairGain * HAIR_BEND * (phi *",
        "const phiE = (s.phi - s.w * lagL) * ampL;": "const phiE = (s.phi - s.w * lagL) * ampL * hairGain;",
        "sx = x + amp * len * (phiE * 0.7 * Math.pow(t, 1.6) + phi2E * 0.5 * t * t * t);": "sx = x + amp * len * (phiE * 0.7 * Math.pow(t, 1.6) + hairGain * phi2E * 0.5 * t * t * t);",
        "if (s) out[1] += amp * len * s.by": "if (s) out[1] += hairGain * amp * len * s.by",
        "window.__ready = true;": (ROOT / "production/build_bridge.js").read_text(encoding="utf8"),
    }
    for before, after in replacements.items():
        if before == "import.meta.url":
            source = source.replace(before, after)
        else:
            source = replace_once(source, before, after)
    return "(async () => {\n" + source + """\n})().catch(error => {
  console.error(error);
  parent.postMessage({type:'kasane:error', message: String(error)}, '*');
});\n"""


def build(upstream, delivery):
    runtime = delivery / "runtime"
    runtime.mkdir(parents=True, exist_ok=True)
    (runtime / "engine.js").write_text(make_engine(upstream), encoding="utf8")
    shutil.copyfile(upstream / "LICENSE", runtime / "Keshin2D-LICENSE.txt")
    html = (upstream / "index.html").read_text(encoding="utf8")
    html = replace_once(html, "<script type=\"module\">import('./js/avatar.js?v=' + Date.now());</script>",
                        '<script src="model-data.js"></script>\n<script src="engine.js"></script>')
    html = html.replace("</head>", "<style>:root {color-scheme:light} #ui,#showui {display:none!important} html,body{background:transparent!important}</style></head>")
    (runtime / "viewer.html").write_text(html, encoding="utf8")
    folder = delivery / "models/kasane"
    model = json.loads((folder / "model.json").read_text(encoding="utf8"))
    names = sorted({layer["src"] for layer in model["layers"]})
    textures = {name: "data:image/png;base64," + base64.b64encode((folder / "parts" / name).read_bytes()).decode("ascii") for name in names}
    (runtime / "model-data.js").write_text(
        "window.KASANE_MODEL=" + json.dumps(model, ensure_ascii=False, separators=(",", ":")) +
        ";\nwindow.KASANE_TEXTURES=" + json.dumps(textures, separators=(",", ":")) + ";\n", encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--upstream", type=Path, default=ROOT / "production/upstream",
                        help="rotejin/Keshin2D revision 028bd9a61c1f65f2b73f2a41460ba01eb9221dee")
    parser.add_argument("--delivery", type=Path, default=ROOT)
    args = parser.parse_args()
    build(args.upstream, args.delivery)
