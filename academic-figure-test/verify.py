# Trusted host-side allowlist: check file signatures and report, never execute artifacts.
import pathlib,sys,json
out=pathlib.Path(sys.argv[1])
allowed={'verification.json'}|{f'{name}.{ext}' for name in ['volcano_null','volcano_positive','roc','multipanel'] for ext in ['pdf','png']}
assert {p.name for p in out.iterdir()} <= allowed
for p in out.iterdir():
    assert p.is_file() and not p.is_symlink() and p.stat().st_size < 20_000_000
    if p.suffix=='.pdf':
        b=p.read_bytes()
        assert b.startswith(b'%PDF-') and b'%%EOF' in b[-1024:]
        assert all(x not in b for x in [b'/JavaScript',b'/EmbeddedFile',b'/OpenAction',b'/Launch'])
    elif p.suffix=='.png':
        assert p.read_bytes()[:8]==b'\x89PNG\r\n\x1a\n'
    print('OUTPUT CHECK',p.name,p.stat().st_size)
r=json.loads((out/'verification.json').read_text())
assert r['source_commit']=='1df9940dd01ac939f072b12fe28d6353b79b90f9'
