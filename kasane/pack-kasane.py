from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
a=Path("delivery")
archive=Path("Kasane-Keshin2D.updated.zip")
with ZipFile(archive,"w",ZIP_DEFLATED,compresslevel=6) as z:
    for p in sorted(a.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and p.suffix!=".pyc":
            z.write(p,p.relative_to(a).as_posix())
with ZipFile(archive) as z:
    assert z.testzip() is None
    assert all(z.read(name)==(a/name).read_bytes() for name in z.namelist())
archive.replace("Kasane-Keshin2D.zip")
