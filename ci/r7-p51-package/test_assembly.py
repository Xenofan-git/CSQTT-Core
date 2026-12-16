#!/usr/bin/env python3
"""Exercise assembly on real verified controllers, with explicitly fake unavailable payloads.
This is a test of the packaging algorithm, NOT an installable bundle or KVM result.
"""
import importlib.util, json, os, pathlib, shutil, subprocess, sys, tempfile, zipfile
P=pathlib.Path
spec=importlib.util.spec_from_file_location("p",P(__file__).with_name("prepare_update.py"))
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
p4zip=P(sys.argv[1]).absolute(); delta=P(sys.argv[2]).absolute(); checkout=P(sys.argv[3]).absolute()
assert p.sha(p4zip)=="1db87854b6ebe7157bb0c6f924ad545e94edede0d833b7efc9fdf82b908e4511"
delta_hash="214d578c10deea4d4664ed060d609f9bf1a8ef7d036aed48020a41e04659ae75"
p.manifest(delta,delta_hash)
def refused(f):
    try:f()
    except (ValueError,FileNotFoundError):return
    raise AssertionError("invalid input accepted")
with tempfile.TemporaryDirectory(prefix="p51-assembly-fixture-") as work:
    work=P(work)
    base=work/"SYNTHETIC-P4-BASE";base.mkdir()
    ctl=base/p.CTRL;ctl.parent.mkdir()
    with zipfile.ZipFile(p4zip) as z:
        matches=[n for n in z.namelist() if not n.endswith("/") and pathlib.PurePosixPath(n).name in ("csqtt-core-headless-linux-arm64","csqtt-core-go-supervisor-arm64","csqtt-core-headless")]
        assert len(matches)==1, "unexpected P4 controller artifact layout: "+str(z.namelist())
        with z.open(matches[0]) as src,ctl.open("xb") as dst:shutil.copyfileobj(src,dst)
    assert p.sha(ctl)==p.OLD_SHA and ctl.stat().st_size==14221474, (p.sha(ctl),ctl.stat().st_size)
    ctl.chmod(0o755)
    for name in (p.INST,"webkit-lifecycle.py","README-R7-P4-RU.md"):
        shutil.copyfile(checkout/"ci/r7-p4/packaging"/name,base/name)
    (base/p.INST).chmod(0o755)
    assert p.sha(base/p.INST)==p.BASE_INSTALLER
    # The protected full P4 bundle is not available in CI. The stand-ins
    # below are unmistakable text markers, never executables or release data.
    for rel in ("bin/csqtt-core-original-client-250-arm64",
                "server-packages/csqtt-core8-linux-amd64",
                "server-packages/csqtt-core8-linux-arm64",
                "server-packages/csqtt-core8-linux-armv7"):
        f=base/rel;f.parent.mkdir(exist_ok=True,parents=True)
        f.write_text("SYNTHETIC TEST ONLY -- not real payload: "+rel+"\n")
    (base/"components.txt").write_text("SYNTHETIC FIXTURE\n")
    b_digest=p.write_manifest(base)
    before=p.manifest(base,b_digest)
    a=work/"SYNTHETIC-ASSEMBLED-A";b=work/"SYNTHETIC-ASSEMBLED-B"
    refused(lambda:p.assemble(base,delta,work/"invalid-default",delta_hash))
    assert not (work/"invalid-default").exists()
    da=p.assemble(base,delta,a,delta_hash,base_digest=b_digest)
    db=p.assemble(base,delta,b,delta_hash,base_digest=b_digest)
    assert da==db, "not reproducible"
    am=p.manifest(a,da);bm=p.manifest(b,db);assert am==bm
    assert p.manifest(base,b_digest)==before
    assert p.sha(a/p.CTRL)==p.sha(delta/p.CTRL) and p.sha(a/p.INST)==p.sha(delta/p.INST)
    for rel,h in before.items():
        if rel not in (p.CTRL,p.INST,"components.txt"):assert am[rel]==h,rel
    assert (a/p.INST).stat().st_mode&0o111 and (a/p.CTRL).stat().st_mode&0o111
    subprocess.run(["bash","-n",str(a/p.INST)],check=True)
    # Use only the read-only verification path of the real installer.
    # It MUST reject the synthetic client/server payload despite a correct
    # outer manifest and authentic new controller/installer.
    result=subprocess.run(["bash",str(a/p.INST),"--verify-bundle-only","--bundle-sha256",da],
                          capture_output=True,text=True,timeout=10)
    assert result.returncode!=0, "synthetic payload was accepted by real installer"
    assert "component client differs from the release pin" in result.stderr, result.stderr
    f=base/"server-packages/csqtt-core8-linux-arm64";f.write_text("changed fixture\n")
    refused(lambda:p.assemble(base,delta,work/"tampered",delta_hash,base_digest=b_digest))
    assert not (work/"tampered").exists()
    print("ASSEMBLY_REPRODUCIBILITY_PASS actual old/new controllers and installer, synthetic non-controller payload")
    print("BASE_UNCHANGED_PASS; UNSUPPORTED_PAYLOAD_REFUSED; TAMPER_ATOMIC_REFUSAL_PASS")
    print("SYNTHETIC_ONLY: full protected P4 bundle and actual install/rollback are NOT tested.")
