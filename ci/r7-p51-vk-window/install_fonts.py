#!/usr/bin/env python3
"""Verify trusted font archive and stage fonts into a private, inactive browser rootfs.
Do not invoke against a live browser. No host packages or profiles are modified.
"""
import argparse,hashlib,os,pathlib,re,shutil,subprocess,tarfile,tempfile
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
p=argparse.ArgumentParser()
p.add_argument('archive',type=pathlib.Path)
p.add_argument('trusted_sha256')
p.add_argument('--rootfs',type=pathlib.Path,help='private offline browser rootfs, omitted for verification only')
a=p.parse_args()
assert re.fullmatch('[a-f0-9]{64}',a.trusted_sha256) and sha(a.archive)==a.trusted_sha256,'archive digest mismatch'
with tempfile.TemporaryDirectory(prefix='csqtt-fonts-') as tmp:
    t=pathlib.Path(tmp)
    with tarfile.open(a.archive,'r:gz') as f:
        names=set();size=0
        for m in f.getmembers():
            name=m.name
            assert name not in names and (name in ('fonts','licenses','SHA256SUMS') or re.fullmatch(r'(fonts|licenses)/[A-Za-z0-9_.+ -]+',name)),name
            names.add(name)
            assert m.isdir() if name in ('fonts','licenses') else m.isfile(),name
            size+=m.size
            assert size<400*1024*1024
        f.extractall(t,filter='data')
    listed={}
    for line in (t/'SHA256SUMS').read_text().splitlines():
        h,name=line.split('  ',1)
        assert re.fullmatch('[a-f0-9]{64}',h) and re.fullmatch(r'(fonts|licenses)/[A-Za-z0-9_.+ -]+',name) and name not in listed
        assert sha(t/name)==h
        listed[name]=h
    assert set(listed)==names-{'fonts','licenses','SHA256SUMS'}
    assert sum(x.startswith('fonts/') for x in listed)>20
    print('FONT_ARCHIVE_PASS',len(listed))
    if a.rootfs:
        assert os.geteuid()==0
        r=a.rootfs.resolve(strict=True)
        assert str(r)!='/' and (r/'usr/bin/fc-cache').is_file()
        parent=r/'usr/local/share/fonts'
        parent.mkdir(parents=True,exist_ok=True)
        assert parent.resolve()==parent and r in parent.parents
        target=parent/'csqtt-noto'
        assert not target.exists() and not target.is_symlink(),'font target already exists; verify manually instead of replacing'
        stage=pathlib.Path(tempfile.mkdtemp(prefix='.csqtt-noto-',dir=parent))
        try:
            for name in ('fonts','licenses'): shutil.copytree(t/name,stage/name)
            shutil.copyfile(t/'SHA256SUMS',stage/'SHA256SUMS')
            for d,_,files in os.walk(stage):
                os.chmod(d,0o755)
                for file in files:os.chmod(pathlib.Path(d)/file,0o644)
            stage.rename(target)
        finally:
            if stage.exists():shutil.rmtree(stage)
        subprocess.run(['chroot',str(r),'/usr/bin/fc-cache','-f'],check=True)
        for cp in ['0416','05d0','0639','0905','0985','0b85','0e01','1780','1000','4e2d','3042','ac00','0f40']:
            out=subprocess.check_output(['chroot',str(r),'/usr/bin/fc-list',':charset='+cp,'family'])
            assert out.strip(),cp
        print('ROOTFS_FONTS_PASS')
