#!/usr/bin/env python3
"""Build a verified, non-installing VK profile update from the accepted P5.1 bundle."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import stat
import tempfile

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("verified", ROOT/"ci/r7-p51-package/prepare_update.py")
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)
BASE = "bbee05f3af24dda1f4329364fb49958b8ce60318e15c19f5f86b9f3e61e269c7"
HELPER = "webkit-lifecycle.py"

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("base",type=Path)
    p.add_argument("binary",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--binary-sha256",required=True)
    p.add_argument("--commit",required=True)
    args = p.parse_args()
    base = v.manifest(args.base, BASE)
    actual = v.sha(args.binary)
    v.require(actual == args.binary_sha256 and re.fullmatch(r"[a-f0-9]{40}",args.commit),"wrong controller provenance")
    v.require(not args.binary.is_symlink() and args.binary.is_file() and 1_000_000 < args.binary.stat().st_size < 80_000_000,
              "invalid candidate controller")
    with args.binary.open("rb") as f: elf=f.read(64)
    v.require(elf[:6] == b"\x7fELF\x02\x01" and int.from_bytes(elf[18:20],"little")==183,"not an ARM64 ELF")
    out = v.output_dir(args.output)
    v.require(not out.resolve().is_relative_to(args.base.resolve()),"cannot place output in base")
    changed = {v.INST,v.CTRL,HELPER,"components.txt"}
    src=ROOT/"ci/r7-p4/packaging"
    with tempfile.TemporaryDirectory(prefix=".vk-accounts-",dir=out.parent) as tmp:
        path=Path(tmp)/"bundle"; path.mkdir(mode=0o700)
        for rel in sorted(base.keys()-changed):
            f=v.regular(args.base,rel); dst=path/rel;dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(f,dst);dst.chmod(stat.S_IMODE(f.stat().st_mode))
        (path/"bin").mkdir(exist_ok=True)
        shutil.copyfile(args.binary,path/v.CTRL);(path/v.CTRL).chmod(0o755)
        shutil.copyfile(src/HELPER,path/HELPER);(path/HELPER).chmod(0o755)
        text=(src/v.INST).read_text()
        v.require(text.count(v.OLD_PIN)==1 and "  R7-P4\n" in text,"unexpected installer template")
        pin=f'  "controller|{v.CTRL}|{args.binary.stat().st_size}|{actual}|$BIN/csqtt-core-headless"'
        text=text.replace(v.OLD_PIN,pin).replace("  R7-P4\n","  R7-P5.1 VK accounts\n",1)
        (path/v.INST).write_text(text);(path/v.INST).chmod(0o755)
        block=text.split("readonly RELEASE=(\n",1)[1].split("\n)",1)[0].splitlines()
        components=[line.strip().strip('"') for line in block]
        for line in components:
            _,rel,size,h,_=line.split("|")
            f=v.regular(path,rel)
            v.require(f.stat().st_size==int(size) and v.sha(f)==h,"component pin mismatch: "+rel)
        (path/"components.txt").write_text("# Informational; installer pins are authoritative.\n"+"\n".join(components)+"\n")
        meta={"commit":args.commit,"controller_sha256":actual,"base_manifest_sha256":BASE,
              "installer_sha256":v.sha(path/v.INST),"webkit_lifecycle_sha256":v.sha(path/HELPER)}
        (path/"PROVENANCE-VK-ACCOUNTS.json").write_text(json.dumps(meta,indent=2)+"\n")
        digest=v.write_manifest(path)
        got=v.manifest(path,digest)
        v.require(all(got.get(k)==h for k,h in base.items() if k not in changed),"base payload changed")
        path.rename(out)
    print("BUNDLE_MANIFEST_SHA256="+digest)

if __name__=="__main__":
    main()
