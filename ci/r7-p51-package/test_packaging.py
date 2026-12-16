#!/usr/bin/env python3
import importlib.util, pathlib, shutil, sys, tempfile
spec=importlib.util.spec_from_file_location("p",pathlib.Path(__file__).with_name("prepare_update.py"))
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
d=pathlib.Path(sys.argv[1]).absolute()
def refused(f):
    try:f()
    except (ValueError,FileNotFoundError):return
    raise AssertionError("invalid input accepted")
assert len(p.manifest(d,p.sha(d/"SHA256SUMS")))==5
with tempfile.TemporaryDirectory() as t:
    a=pathlib.Path(t)/"copy";shutil.copytree(d,a)
    expected=p.sha(a/"SHA256SUMS")
    (a/"README-R7-P51-RU.md").write_text("tampered")
    refused(lambda:p.manifest(a,expected))
    shutil.copyfile(d/"README-R7-P51-RU.md",a/"README-R7-P51-RU.md")
    assert p.manifest(a,expected)
    f=a/"SHA256SUMS";f.write_text(f.read_text()+f.read_text().splitlines()[0]+"\n")
    refused(lambda:p.manifest(a,p.sha(f)))
    shutil.copyfile(d/"SHA256SUMS",f)
    x=a/"README-R7-P51-RU.md";x.unlink();x.symlink_to(d/x.name)
    refused(lambda:p.manifest(a,expected))
    x.unlink();shutil.copyfile(d/x.name,x)
    f.write_text(f.read_text()+"0"*64+"  ../outside\n")
    refused(lambda:p.manifest(a,p.sha(f)))
    refused(lambda:p.assemble(a,d,pathlib.Path(t)/"out",p.sha(d/"SHA256SUMS")))
    assert not (pathlib.Path(t)/"out").exists()
print("PACKAGING_NEGATIVE_TESTS_PASS: tamper, duplicate, symlink, traversal, untrusted baseline")
