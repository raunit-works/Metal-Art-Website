import os
# 8 steel projects
projects_dir = 'out/images-optimized/steel/projects'
if os.path.isdir(projects_dir):
    names = sorted([n for n in os.listdir(projects_dir)])
    print('steel project dirs in out:', len(names))
    for n in names: print(' -', n)
# Bangalore T2
t2 = 'out/images-optimized/steel/projects/bangalore-t2-airport'
if os.path.isdir(t2):
    imgs=[f for f in os.listdir(t2) if f.lower().endswith('.webp')]
    # count base images (unique by name without __w)
    base=set()
    for f in imgs:
        base.add(f.split('__w')[0])
    print('Bangalore T2 base images:', len(base))
    for b in sorted(base): print(' -', b)
# private artifacts in out
bad=[]
for root,dirs,files in os.walk('out'):
    for fn in files:
        rel=os.path.join(root,fn).lower()
        if any(x in rel for x in ['originals','backup','phase3','metadata','sidecar','.json']) and 'image-manifest' not in rel:
            bad.append(os.path.join(root,fn))
        if fn.endswith('.json') and 'image-manifest' not in fn:
            bad.append(os.path.join(root,fn))
# check image-manifest.json presence
print('image-manifest.json in out:', os.path.exists('out/image-manifest.json'))
# also check no .json except maybe none
jsons=[]
for root,dirs,files in os.walk('out'):
    for fn in files:
        if fn.lower().endswith('.json'):
            jsons.append(os.path.join(root,fn))
print('json files in out:', jsons)
# size/count
total=0; count=0
for root,dirs,files in os.walk('out'):
    for fn in files:
        count+=1; total+=os.path.getsize(os.path.join(root,fn))
print('out file count:', count)
print('out size MB:', round(total/1024/1024,2))
# no backup dirs
for name in ['originals','backup']:
    hits=[]
    for root,dirs,files in os.walk('out'):
        for d in dirs:
            if name in d.lower(): hits.append(os.path.join(root,d))
    print('dirs containing',name,':', hits)
