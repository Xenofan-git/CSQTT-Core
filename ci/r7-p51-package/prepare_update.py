#!/usr/bin/env python3
"""Offline update preparation. Never installs, starts services or changes routing."""
import argparse, hashlib, json, os, re, shutil, stat, tempfile, zipfile
from pathlib import Path, PurePosixPath

BASE_DIGEST="33e3c018e5b14184b6ed93e411c9d00d2a3f3788a3a621419c8da9e679e94ea7"
ZIP_DIGEST="0bd074f655649244d533968f400a626db817a324efae31ba49e86a9ddfde87fe"
BASE_INSTALLER="9a4f671a4447a44b8ec6571b72de10e58ebc81725c749c6224472f2cd1157cfd"
OLD_SHA="3a2ae15f44733cfc3e150a024ddd1a547f4c26128cd1f833f85828fe4e9c87cb"
CTRL="bin/csqtt-core-go-supervisor-arm64"
INST="install-csqtt-core.sh"
OLD_PIN='  "controller|'+CTRL+'|14221474|'+OLD_SHA+'|$BIN/csqtt-core-headless"'
RUN="49746160533"
COMMIT="5b1ba2676828573d148c868f9e8a0b31ddffc043"
ARTIFACT="16973738880"
def require(ok,msg):
    if not ok: raise ValueError(msg)
def sha(path):
    with open(path,"rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def valid_rel(s):
    p=PurePosixPath(s)
    require(bool(re.fullmatch(r"[A-Za-z0-9._/-]+",s)) and not p.is_absolute()
            and all(x not in ("",".","..") for x in s.split("/"))
            and str(p)==s and s!="SHA256SUMS", "unsafe path: "+s)
    return s
def regular(root,rel):
    p=root
    for part in valid_rel(rel).split("/"):
        p=p/part
        require(not p.is_symlink(),"symlink: "+rel)
    require(p.is_file() and stat.S_ISREG(p.stat().st_mode),"not regular: "+rel)
    return p
def manifest(root,expected):
    require(root.is_dir() and not root.is_symlink(),"unsafe bundle directory")
    f=root/"SHA256SUMS"
    require(f.is_file() and not f.is_symlink(),"missing manifest")
    require(re.fullmatch(r"[0-9a-f]{64}",expected) and sha(f)==expected,"manifest digest mismatch")
    entries={}
    for line in f.read_text(encoding="utf-8").splitlines():
        m=re.fullmatch(r"([0-9a-f]{64}) [ *](.+)",line)
        require(m is not None,"invalid manifest line")
        rel=m[2]
        if rel.startswith("./"): rel=rel[2:]
        valid_rel(rel)
        require(rel not in entries,"duplicate path: "+rel)
        require(sha(regular(root,rel))==m[1],"file digest mismatch: "+rel)
        entries[rel]=m[1]
    require(entries,"empty manifest")
    return entries
def write_manifest(root):
    paths=sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file() and p!=root/"SHA256SUMS")
    (root/"SHA256SUMS").write_text("".join(f"{sha(regular(root,p))}  {p}\n" for p in paths),encoding="utf-8")
    return sha(root/"SHA256SUMS")
def output_dir(path):
    path=Path(path).absolute()
    require(not path.exists() and not path.is_symlink(),"output already exists")
    require(path.parent.is_dir(),"output parent missing")
    return path
def derived_installer(base,binary):
    require(sha(base)==BASE_INSTALLER,"unexpected P4 installer")
    text=base.read_text(encoding="utf-8")
    lines=text.splitlines(keepends=True)
    require(sum(line.rstrip("\n")==OLD_PIN for line in lines)==1,"old pin missing/ambiguous")
    require(lines[1].rstrip("\n").endswith("  R7-P4"),"old header mismatch")
    h=sha(binary);size=binary.stat().st_size
    require(h!=OLD_SHA and 1000000<size<100000000,"unexpected controller")
    new_pin=f'  "controller|{CTRL}|{size}|{h}|$BIN/csqtt-core-headless"'
    lines[1]=lines[1].replace("  R7-P4\n","  R7-P5.1\n")
    return "".join(line.replace(OLD_PIN,new_pin) if line.rstrip("\n")==OLD_PIN else line for line in lines)
def unique_member(z,basename):
    names=[n for n in z.namelist() if PurePosixPath(n).name==basename and not n.endswith("/")]
    require(len(names)==1,"missing/duplicate artifact member "+basename)
    name=names[0]; p=PurePosixPath(name)
    require(not p.is_absolute() and ".." not in p.parts,"unsafe zip path")
    info=z.getinfo(name)
    require(not stat.S_ISLNK(info.external_attr>>16),"symlink in artifact")
    require(info.file_size<100000000,"oversized member")
    return name
def prepare(archive,base,out):
    require(sha(archive)==ZIP_DIGEST,"CI artifact ZIP digest mismatch")
    out=output_dir(out)
    with tempfile.TemporaryDirectory(prefix=".p51-delta-",dir=out.parent) as tmp:
        dst=Path(tmp)/"candidate";dst.mkdir(mode=0o700)
        binary=dst/CTRL;binary.parent.mkdir()
        with zipfile.ZipFile(archive) as z:
            name=unique_member(z,"csqtt-core-headless-linux-arm64")
            mname=unique_member(z,"SHA256SUMS")
            require(z.getinfo(mname).file_size<4096,"unexpected artifact manifest")
            match=re.fullmatch(rb"([0-9a-f]{64})  csqtt-core-headless-linux-arm64\n?",z.read(mname))
            require(match is not None,"unexpected artifact manifest format")
            with z.open(name) as a,binary.open("xb") as b: shutil.copyfileobj(a,b)
            require(sha(binary)==match[1].decode(),"CI binary digest mismatch")
        with binary.open("rb") as f: header=f.read(64)
        require(header[:6]==b"\x7fELF\x02\x01" and int.from_bytes(header[18:20],"little")==183,"not an ARM64 ELF")
        binary.chmod(0o755)
        (dst/INST).write_text(derived_installer(base,binary),encoding="utf-8")
        (dst/INST).chmod(0o755)
        shutil.copyfile(Path(__file__),dst/"prepare_update.py")
        meta={"stage":"CI-tested update inputs; full bundle and KVM not yet accepted","run":RUN,"commit":COMMIT,
              "artifact":ARTIFACT,"artifact_zip_sha256":ZIP_DIGEST,"controller_sha256":sha(binary),
              "controller_size":binary.stat().st_size,"p4_bundle_manifest_sha256":BASE_DIGEST,
              "p4_installer_sha256":BASE_INSTALLER,"installer_sha256":sha(dst/INST)}
        (dst/"PROVENANCE-R7-P51.json").write_text(json.dumps(meta,indent=2)+"\n")
        (dst/"README-R7-P51-RU.md").write_text(
            "# R7-P5.1: комплект обновления\n\n"
            "Это проверенные входные файлы для сборки полного комплекта, не готовый установщик.\n"
            "Сначала независимо сверить SHA256SUMS с digest из CI, затем выполнить:\n\n"
            "python3 prepare_update.py assemble /path/to/accepted-p4-bundle . /path/to/new-p51-bundle --delta-digest DIGEST\n\n"
            "Сборка не меняет службы и системные файлы. После сборки сверить новый SHA256SUMS, "
            "запустить install-csqtt-core.sh --verify-bundle-only --bundle-sha256 NEW_DIGEST. "
            "Полная приёмка установки/обновления/отката и браузера в изолированной ARM64 VM обязательна до production.\n"
            "Архив WebKit и sing-box при необходимости передаются отдельно, с прежними закреплёнными хэшами. "
            "Реальные VK-токены и звонки не проверены.\n",encoding="utf-8")
        digest=write_manifest(dst)
        manifest(dst,digest)
        dst.rename(out)
    print(json.dumps(meta,indent=2))
    print("DELTA_MANIFEST_SHA256="+digest)
    return digest
def assemble(base,delta,out,delta_digest,base_digest=BASE_DIGEST):
    b=manifest(base,base_digest);d=manifest(delta,delta_digest)
    require(CTRL in b and INST in b and "webkit-lifecycle.py" in b,"incomplete P4 base")
    require(CTRL in d and INST in d and "PROVENANCE-R7-P51.json" in d,"incomplete delta")
    require(b[CTRL]==OLD_SHA and b[INST]==BASE_INSTALLER,"wrong P4 components")
    binary=regular(delta,CTRL)
    require(regular(delta,INST).read_text(encoding="utf-8")==derived_installer(regular(base,INST),binary),"derived installer differs")
    meta=json.loads(regular(delta,"PROVENANCE-R7-P51.json").read_text())
    require(meta["commit"]==COMMIT and meta["run"]==RUN and meta["artifact"]==ARTIFACT
            and meta["controller_sha256"]==d[CTRL] and meta["controller_size"]==binary.stat().st_size
            and meta["installer_sha256"]==d[INST] and meta["artifact_zip_sha256"]==ZIP_DIGEST
            and meta["p4_bundle_manifest_sha256"]==BASE_DIGEST,"delta provenance mismatch")
    out=output_dir(out)
    require(not out.resolve().is_relative_to(base.resolve()) and not out.resolve().is_relative_to(delta.resolve()),"output nested inside input")
    with tempfile.TemporaryDirectory(prefix=".p51-bundle-",dir=out.parent) as tmp:
        dst=Path(tmp)/"bundle";dst.mkdir(mode=0o700)
        for rel in sorted(b):
            if rel in (INST,CTRL,"components.txt"):continue
            f=regular(base,rel);p=dst/rel;p.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(f,p);p.chmod(f.stat().st_mode & 0o777)
        for rel in (INST,CTRL,"README-R7-P51-RU.md","PROVENANCE-R7-P51.json"):
            f=regular(delta,rel);p=dst/rel;p.parent.mkdir(parents=True,exist_ok=True)
            require(rel in (INST,CTRL) or not p.exists(),"unexpected base metadata collision")
            shutil.copyfile(f,p);p.chmod(0o755 if rel in (INST,CTRL) else 0o644)
        # Parse only RELEASE, never the unrelated MANAGED target array.
        source=(dst/INST).read_text().splitlines()
        require(source.count("readonly RELEASE=(")==1,"missing/ambiguous RELEASE block")
        start=source.index("readonly RELEASE=(")+1
        end=source.index(")",start)
        lines=[l.strip().strip('"') for l in source[start:end]]
        names=[]
        for line in lines:
            fields=line.split("|")
            require(len(fields)==5 and fields[2].isdigit() and re.fullmatch(r"[0-9a-f]{64}",fields[3]),"invalid component pin")
            names.append(fields[0])
        require(names==["controller","client","server-amd64","server-arm64","server-armv7"],"unexpected component pins")
        (dst/"components.txt").write_text("# Informational; installer pins are authoritative.\n"+"\n".join(lines)+"\n")
        digest=write_manifest(dst)
        result=manifest(dst,digest)
        for rel,h in b.items():
            if rel not in (INST,CTRL,"components.txt"):require(result.get(rel)==h,"base file altered: "+rel)
        dst.rename(out)
    print("BUNDLE_MANIFEST_SHA256="+digest)
    return digest
def main():
    p=argparse.ArgumentParser(description=__doc__);sp=p.add_subparsers(dest="mode",required=True)
    a=sp.add_parser("prepare");a.add_argument("archive",type=Path);a.add_argument("base_installer",type=Path);a.add_argument("out",type=Path)
    a=sp.add_parser("assemble");a.add_argument("base",type=Path);a.add_argument("delta",type=Path);a.add_argument("out",type=Path);a.add_argument("--delta-digest",required=True)
    a=sp.add_parser("verify");a.add_argument("path",type=Path);a.add_argument("digest")
    args=p.parse_args()
    if args.mode=="prepare":prepare(args.archive,args.base_installer,args.out)
    elif args.mode=="assemble":assemble(args.base,args.delta,args.out,args.delta_digest)
    else:print("verified files:",len(manifest(args.path,args.digest)))
if __name__=="__main__":main()
