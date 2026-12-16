import json, hashlib, os

# update canonical manifest flags for the 3 alias corrected items
canon_path='phase2-watermark-samples/image-manifest.canonical.json'
c=json.load(open(canon_path,'r',encoding='utf-8'))
changed=[]
targets={
 'public/images/gallery/metal header.jpg',
 'public/images/gallery/homeimg.jpeg',
 'public/images/gallery/metal-header.jpeg',
}
for it in c.get('items',[]):
    if it.get('original_path') in targets and not it.get('watermarked'):
        it['watermarked']=True
        changed.append(it['original_path'])
    # logo sha recovery
    if it.get('original_path')=='public/images/logo.png':
        backup=r'..\AAKRITI-ORIGINALS-BACKUP-2026-12-15\migrated-protected-originals\images\logo.png'
        h=hashlib.sha256(open(backup,'rb').read()).hexdigest()
        # compare with generation-input evidence
        gi=json.load(open('phase2-watermark-samples/phase3-generation-input.json','r',encoding='utf-8'))
        gi_match=[x for x in gi['items'] if x['path']=='public/images/logo.png'][0]
        print('logo backup sha=',h)
        print('logo generation-input sha=',gi_match['sha256'])
        print('match=',h==gi_match['sha256'])
        if h==gi_match['sha256']:
            it['sha256']=h
            it['source_sha256']=h
            changed.append('logo_sha256_set')
        else:
            print('MISMATCH - not setting')
open(canon_path,'w',encoding='utf-8').write(json.dumps(c,ensure_ascii=False,separators=(',',':')))
print('changed', changed)
