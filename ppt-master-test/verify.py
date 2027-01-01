# Independent host-side allowlist and PPTX package safety check; never execute output.
import pathlib,zipfile,json,sys,io
from xml.etree import ElementTree as E
out=pathlib.Path(sys.argv[1])
allowed={'verification.json'}|{f'{name}.{ext}' for name in ['medppt_pa','medppt_guideline','medppt_omics'] for ext in ['pptx','pdf','png']}
assert {p.name for p in out.iterdir()}<=allowed
def check(z,depth=0):
    assert len(z.infolist())<2000
    assert sum(x.file_size for x in z.infolist())<100_000_000
    assert z.testzip() is None
    for n in z.namelist():
        p=pathlib.PurePosixPath(n); assert not p.is_absolute() and '..' not in p.parts
        low=n.lower(); assert not any(t in low for t in ('vbaproject','activex','oleobject','customui','externallink'))
        if low.endswith('.rels'):
            b=z.read(n); assert b'<!DOCTYPE' not in b and b'<!ENTITY' not in b
            for x in E.fromstring(b):
                assert x.get('TargetMode','').lower()!='external'
        if low.endswith('.xlsx'):
            assert depth==0
            with zipfile.ZipFile(io.BytesIO(z.read(n))) as nested: check(nested,1)
for p in out.glob('*.pptx'):
    assert p.is_file() and not p.is_symlink() and p.stat().st_size<50_000_000
    with zipfile.ZipFile(p) as z: check(z)
    print('PACKAGE CHECK PASS',p.name)
for name,magic in [(f'{base}.{ext}',magic) for base in ['medppt_pa','medppt_guideline','medppt_omics'] for ext,magic in [('pdf',b'%PDF-'),('png',b'\x89PNG\r\n\x1a\n')]]:
    q=out/name
    if q.exists():
        assert q.is_file() and not q.is_symlink() and q.stat().st_size<10_000_000
        with q.open('rb') as fh: assert fh.read(len(magic))==magic
        print('RENDER FILE CHECK PASS',name)
p=out/'verification.json'; assert p.is_file() and not p.is_symlink() and p.stat().st_size<100000
print(p.read_text())
