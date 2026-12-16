import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
root = Path('.').resolve()
py = sys.executable
script = root/'scripts/generate-optimized-images.py'
def run(args, env=None):
    e=os.environ.copy(); 
    if env: e.update(env)
    r=subprocess.run([py,str(script)]+args, cwd=str(root), capture_output=True, text=True, env=e)
    return r
with tempfile.TemporaryDirectory() as td:
    td=Path(td)
    canon = {"config":{},"items":[
        {"original_path":"public/images/a.jpg","url":"/images/a.jpg","watermarked":True,"original_width":100,"original_height":100,
         "variants":[{"width":100,"height":100,"url":"/images-optimized/a__w100.webp"}],
         "thumb":{"width":100,"height":100,"url":"/images-optimized/a__w100.webp"},
         "fullscreen":{"width":100,"height":100,"url":"/images-optimized/a__w100.webp"}},
        {"original_path":"public/images/b.jpg","url":"/images/b.jpg","watermarked":True,"original_width":100,"original_height":100,
         "variants":[{"width":100,"height":100,"url":"/images-optimized/b__w100.webp"}],
         "thumb":{"width":100,"height":100,"url":"/images-optimized/b__w100.webp"},
         "fullscreen":{"width":100,"height":100,"url":"/images-optimized/b__w100.webp"}}],"stats":{"items":2,"variants":2}}
    canon_path = td/'canon.json'; canon_path.write_text(json.dumps(canon), encoding='utf-8')
    runtime = {"config":{"watermarked":True,"format":"webp"},"items":[
        {"p":"public/images/a.jpg","u":"/images/a.jpg","w":True,"ow":100,"oh":100,"v":[{"w":100,"h":100,"u":"/images-optimized/a__w100.webp"}],"t":{"w":100,"h":100,"u":"/images-optimized/a__w100.webp"},"f":{"w":100,"h":100,"u":"/images-optimized/a__w100.webp"}},
        {"p":"public/images/b.jpg","u":"/images/b.jpg","w":True,"ow":100,"oh":100,"v":[{"w":100,"h":100,"u":"/images-optimized/b__w100.webp"}],"t":{"w":100,"h":100,"u":"/images-optimized/b__w100.webp"},"f":{"w":100,"h":100,"u":"/images-optimized/b__w100.webp"}}],"stats":{"items":2,"variants":2}}
    runtime_path = td/'runtime.json'; runtime_path.write_text(json.dumps(runtime), encoding='utf-8')
    report_path = td/'report.json'
    r = run(['--canonical-manifest-out',str(canon_path),'--manifest-out',str(runtime_path),'--report-out',str(report_path),'--emit-compact-from-canonical'])
    print('T1 exit', r.returncode)
    canon2 = json.loads(canon_path.read_text()); canon2['items']=canon2['items'][:1]; (td/'canon2.json').write_text(json.dumps(canon2))
    before=runtime_path.read_bytes(); r=run(['--canonical-manifest-out',str(td/'canon2.json'),'--manifest-out',str(runtime_path),'--report-out',str(report_path),'--emit-compact-from-canonical']); after=runtime_path.read_bytes()
    print('T2 exit', r.returncode, 'byte_identical', before==after)
    canon3=json.loads(canon_path.read_text()); canon3['items'][0]['variants'][0]['url']='/images-optimized/a__w999.webp'; canon3['items'][0]['thumb']['url']='/images-optimized/a__w999.webp'; canon3['items'][0]['fullscreen']['url']='/images-optimized/a__w999.webp'; (td/'canon3.json').write_text(json.dumps(canon3))
    before=runtime_path.read_bytes(); r=run(['--canonical-manifest-out',str(td/'canon3.json'),'--manifest-out',str(runtime_path),'--report-out',str(report_path),'--emit-compact-from-canonical']); after=runtime_path.read_bytes()
    print('T3 exit', r.returncode, 'byte_identical', before==after)
    r = run(['--canonical-manifest-out',str(canon_path),'--emit-compact-from-canonical'], env={'AAKRITI_MANIFEST_TEST_MODE':'1'})
    print('T4 exit', r.returncode, 'msg', (r.stdout+r.stderr).strip()[-120:])
