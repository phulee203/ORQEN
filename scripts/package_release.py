"""Build a self-contained Windows beta archive and SHA-256 manifest."""
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile
if __package__:
    from . import install
else:
    import install

def build(source, output):
    source,output=Path(source).resolve(),Path(output).resolve()
    if source==output or source in output.parents and output.name!="dist":
        raise ValueError("Use dist or an output folder outside the checkout.")
    output.mkdir(parents=True,exist_ok=True)
    version=(source/"VERSION").read_text().strip()
    if not version or any(c not in "0123456789abcdefghijklmnopqrstuvwxyz.-" for c in version):
        raise ValueError("Invalid release version.")
    with tempfile.TemporaryDirectory() as folder:
        home=Path(folder)/"home"
        codex=Path(folder)/"codex"
        install.run("install",home,codex,source,skill_only=True)
        payload=home/".agents/skills/orqen"
        manifest={str(file.relative_to(payload)).replace("\\","/"):hashlib.sha256(file.read_bytes()).hexdigest()
                  for file in payload.rglob("*") if file.is_file()}
        (payload/"manifest.json").write_text(json.dumps(manifest,sort_keys=True,indent=2))
        archive=output/("orqen-"+version+"-windows.zip")
        with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as target:
            for file in sorted(payload.rglob("*")):
                if file.is_file():
                    target.write(file,"orqen/"+file.relative_to(payload).as_posix())
    digest=hashlib.sha256(archive.read_bytes()).hexdigest()
    (output/(archive.name+".sha256")).write_text(digest+"  "+archive.name+"\n")
    return dict(archive=str(archive),sha256=digest,files=len(manifest))

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(build(Path(__file__).resolve().parent.parent,args.out),indent=2))
