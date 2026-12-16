"""
Phase 3.1 production image pipeline (deterministic, safe).
- Canonical watermark spec imported from scripts/watermark_config.py
- Resolves sources from public/ or verified private backup/migrated archive (never restores protected originals to public/)
- Recalculates actual source SHA256 hashes from the source file used
- Atomic manifest/report writes; never replaces production manifest on incomplete/errored runs
- Supports isolated output/manifest for tests
"""
from __future__ import annotations
import argparse, hashlib, json, os, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageChops

# import canonical config
SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))
from watermark_config import TEXT, OPACITY, CSS_ANGLE, PILLOW_ANGLE, SCALE, COLOR, FONT_CANDIDATES, selected_font_path, font_sha256  # type: ignore
import PIL

WIDTHS_DEFAULT = [480, 640, 960, 1280, 1600, 1920]

def quality_for(width:int)->int:
    if width <= 640: return 78
    if width <= 960: return 80
    if width <= 1280: return 82
    return 85

DEFAULT_OUT_ROOT = ROOT / 'public' / 'images-optimized'
DEFAULT_MANIFEST_OUT = ROOT / 'lib' / 'image-manifest' / 'image-manifest.json'
DEFAULT_CANONICAL_MANIFEST_OUT = ROOT / 'phase2-watermark-samples' / 'image-manifest.canonical.json'
DEFAULT_REPORT_OUT = ROOT / 'phase2-watermark-samples' / 'phase3-generation-report.json'
DEFAULT_INPUT = ROOT / 'phase2-watermark-samples' / 'phase3-backup-manifest.json'
DEFAULT_BACKUP_ROOT = Path(r'D:\Client Project\AAKRITI ATELIER\AAKRITI-ORIGINALS-BACKUP-2026-12-15')

FONT_PATH = selected_font_path()
FONT_HASH = font_sha256()
PILLOW_VERSION = getattr(PIL, '__version__', 'unknown')
CONFIG_HASH = hashlib.sha256(json.dumps({
    'text':TEXT,'opacity':OPACITY,'css':CSS_ANGLE,'pillow':PILLOW_ANGLE,'scale':SCALE,'color':COLOR,'widths':WIDTHS_DEFAULT,'q':'78-85','font':FONT_PATH,'font_sha256':FONT_HASH,'pillow':PILLOW_VERSION
}, sort_keys=True).encode()).hexdigest()
# Legacy hash for sidecar migration (pre-font-hash/pillow metadata). Accept only when sidecar metadata binds source+config.
LEGACY_CONFIG_HASH = hashlib.sha256(json.dumps({
    'text':TEXT,'opacity':OPACITY,'css':CSS_ANGLE,'pillow':PILLOW_ANGLE,'scale':SCALE,'color':COLOR,'widths':WIDTHS_DEFAULT,'q':'78-85','font':FONT_PATH
}, sort_keys=True).encode()).hexdigest()


def load_font(size:int):
    p = selected_font_path()
    if not p:
        raise RuntimeError(f'Approved font not found: {FONT_CANDIDATES[0]}. Refusing silent substitution.')
    return ImageFont.truetype(p, size=size)


def sha256_file(p:Path)->str:
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


def make_watermark(width:int,height:int):
    target_w = width * SCALE
    font_size = max(18, int(target_w / 8.5))
    font = load_font(font_size)
    dummy = Image.new('RGBA',(10,10),(0,0,0,0))
    draw = ImageDraw.Draw(dummy)
    bbox = draw.textbbox((0,0), TEXT, font=font)
    tw=bbox[2]-bbox[0]; th=bbox[3]-bbox[1]
    if tw>0:
        font_size=max(14,int(font_size*(target_w/tw)))
        font=load_font(font_size)
        bbox=draw.textbbox((0,0),TEXT,font=font)
        tw=bbox[2]-bbox[0]; th=bbox[3]-bbox[1]
    pad=max(2,int(font_size*0.35))
    # draw on tight layer then place onto full-size transparent canvas so we never paint over transparent source pixels outside text
    layer=Image.new('RGBA',(tw+pad*2, th+pad*2),(0,0,0,0))
    d=ImageDraw.Draw(layer)
    d.text((pad-bbox[0], pad-bbox[1]), TEXT, font=font, fill=COLOR)
    rotated = layer.rotate(PILLOW_ANGLE, expand=True, resample=Image.Resampling.BICUBIC)
    max_w,max_h = width*0.92, height*0.92
    rw,rh = rotated.size
    contain=min(1.0, max_w/rw, max_h/rh)
    if contain < 1.0:
        rotated = rotated.resize((max(1,int(rw*contain)), max(1,int(rh*contain))), Image.Resampling.LANCZOS)
    return rotated


def slugify_rel(rel:str)->str:
    rel = rel.replace('\\','/')
    prefix = 'public/images/'
    if not rel.startswith(prefix):
        raise ValueError(f'Unexpected path: {rel}')
    return rel[len(prefix):]


def out_path_for(out_root:Path, rest:str, width:int)->Path:
    p=Path(rest)
    return out_root / p.parent / f"{p.stem}__w{width}.webp"

def sidecar_path_for(cache_root:Path, rest:str, width:int)->Path:
    p=Path(rest)
    return cache_root / p.parent / f"{p.stem}__w{width}.json" 


def should_include(rec:dict)->bool:
    cls=rec.get('classification')
    kind=rec.get('kind')
    if cls in ('certificate-or-excluded',): return False
    if kind == 'branding-optimize': return True
    if cls in ('branding-asset',): return False
    return cls in ('protected-artwork','protected-metal-project-photograph','unprotected-decorative-asset')


def watermark_for(rec:dict)->bool:
    if rec.get('kind') == 'branding-optimize': return False
    return rec.get('classification') in ('protected-artwork','protected-metal-project-photograph')


def choose_widths(orig_w:int)->list[int]:
    widths=[w for w in WIDTHS_DEFAULT if w <= orig_w]
    cap=min(orig_w, 1920)
    if cap not in widths:
        widths.append(cap)
    if not widths:
        widths=[orig_w]
    return sorted(set(widths))


def resolve_source(rec:dict, backup_root:Path)->Path|None:
    # 1) explicit source_path (tests/overrides)
    sp = rec.get('source_path')
    if sp:
        p=Path(sp)
        if p.exists(): return p
    # 2) local public path (if still present)
    rel = rec.get('path') or rec.get('original_path')
    if rel:
        p = ROOT / rel
        if p.exists(): return p
    # 3) backup_path from manifest
    bp = rec.get('backup_path')
    if bp:
        p=Path(bp)
        if p.exists(): return p
    # 4) migrated-protected-originals layout
    if rel:
        p = backup_root / 'migrated-protected-originals' / Path(rel).relative_to('public')
        if p.exists(): return p
    # 5) public-images-originals layout
    if rel and str(rel).startswith('public/images/'):
        p = backup_root / 'public-images-originals' / Path(rel).relative_to('public/images')
        if p.exists(): return p
    return None


def load_items(input_path:Path, backup_root:Path)->list[dict]:
    data=json.loads(input_path.read_text(encoding='utf-8'))
    items=data.get('items') or data.get('records') or []
    # normalize
    out=[]
    for it in items:
        rec=dict(it)
        rec['path']=rec.get('path') or rec.get('original_path')
        if not rec.get('url') and rec.get('path','').startswith('public/'):
            rec['url'] = '/' + rec['path'][len('public/'):]
        out.append(rec)
    # ensure logo/fineart-header present as branding-optimize/decorative as needed
    have=set(r['path'] for r in out)
    # hash map from loaded records
    hash_by_path={r['path']: (r.get('sha256') or r.get('source_sha256_before') or r.get('source_sha256_after')) for r in out if r.get('path')}
    extras=[
        {'path':'public/images/logo.png','classification':'branding-asset','kind':'branding-optimize','url':'/images/logo.png','sha256':'f00d1d114035e100598c90204cbeef51d84773b01a15e83b3379a05d69fe37f2'},
        {'path':'public/images/gallery/fineart-header.png','classification':'unprotected-decorative-asset','kind':'decorative','url':'/images/gallery/fineart-header.png','sha256':'07292ad427552a693d635b83902e80030b14a28216f1b058ba153daa6103a1bb'},
    ]
    for ex in extras:
        if ex['path'] in have:
            for r in out:
                if r['path']==ex['path']:
                    r.setdefault('kind', ex['kind'])
                    if not r.get('sha256') and ex.get('sha256'):
                        r['sha256']=ex['sha256']
            continue
        src=resolve_source(ex, backup_root)
        if src:
            if not ex.get('sha256'):
                ex['sha256']=hash_by_path.get(ex['path'])
            out.append(ex)
    return out


def atomic_write_json(path:Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name, suffix='.tmp', dir=str(path.parent))
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:
            json.dump(obj,f,indent=2,ensure_ascii=False)
            f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
    except Exception:
        try: os.remove(tmp)
        except Exception: pass
        raise


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--input', default=str(DEFAULT_INPUT))
    ap.add_argument('--out-root', default=str(DEFAULT_OUT_ROOT))
    ap.add_argument('--manifest-out', default=str(DEFAULT_MANIFEST_OUT))
    ap.add_argument('--canonical-manifest-out', default=str(DEFAULT_CANONICAL_MANIFEST_OUT))
    ap.add_argument('--report-out', default=str(DEFAULT_REPORT_OUT))
    ap.add_argument('--backup-root', default=str(DEFAULT_BACKUP_ROOT))
    ap.add_argument('--only', action='append', default=[], help='substring filter for original path')
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--build-canonical', action='store_true', help='Build canonical full manifest from input inventory + existing runtime manifest/sidecars/files. No image generation.')
    ap.add_argument('--emit-compact-from-canonical', action='store_true', help='Write compact runtime manifest deterministically from canonical manifest. No image generation.')
    args=ap.parse_args()

    input_path=Path(args.input)
    out_root=Path(args.out_root)
    manifest_out=Path(args.manifest_out)
    report_out=Path(args.report_out)
    backup_root=Path(args.backup_root)

    canonical_manifest_out = Path(args.canonical_manifest_out)
    items=load_items(input_path, backup_root)
    out_root.mkdir(parents=True, exist_ok=True)
    manifest_out.parent.mkdir(parents=True, exist_ok=True)
    canonical_manifest_out.parent.mkdir(parents=True, exist_ok=True)

    def _compact_item_from_full(it):
        def _cv(v):
            if not v: return None
            return {'u': v.get('url'), 'w': v.get('width', v.get('w')), 'h': v.get('height', v.get('h'))}
        out = {
            'p': it.get('original_path') or it.get('p'),
            'u': it.get('url') or it.get('u'),
            'w': it.get('watermarked', it.get('w')),
            'ow': it.get('original_width', it.get('ow')),
            'oh': it.get('original_height', it.get('oh')),
            'v': [_cv(v) for v in (it.get('variants') or it.get('v') or []) if v and (v.get('url') or v.get('u'))],
        }
        t = it.get('thumb') or it.get('t'); f = it.get('fullscreen') or it.get('f')
        if t and (t.get('url') or t.get('u')): out['t'] = _cv(t)
        if f and (f.get('url') or f.get('u')): out['f'] = _cv(f)
        return out


    # isolated test mode: never allow writing production manifest/report destinations
    if os.environ.get('AAKRITI_MANIFEST_TEST_MODE') == '1':
        prod = {DEFAULT_MANIFEST_OUT.resolve(), DEFAULT_CANONICAL_MANIFEST_OUT.resolve(), DEFAULT_REPORT_OUT.resolve()}
        for p in [manifest_out.resolve(), canonical_manifest_out.resolve(), report_out.resolve()]:
            if p in prod:
                print(f'ERROR test-mode refused to write production artifact: {p}'); return 2
    # Deterministic compact manifest emission from canonical full manifest (no generation).
    if args.emit_compact_from_canonical:
        if not canonical_manifest_out.exists():
            print('ERROR canonical manifest missing:', canonical_manifest_out); return 1
        canonical = json.loads(canonical_manifest_out.read_text(encoding='utf-8'))
        citems = canonical.get('items', [])
        if not isinstance(citems, list) or len(citems) == 0:
            print('ERROR canonical manifest has no items - manifest NOT written'); return 1
        compact_manifest = {
            'config': {'watermarked': True, 'format': 'webp'},
            'items': [_compact_item_from_full(it) for it in citems],
            'stats': {'items': len(citems), 'variants': sum(len(i.get('variants') or i.get('v') or []) for i in citems)}
        }
        # safety: do not overwrite an existing runtime manifest with a smaller/different identity+mapping set
        if manifest_out.exists():
            before = manifest_out.read_bytes()
            try:
                existing_rt = json.loads(before.decode('utf-8'))
                existing_items = existing_rt.get('items',[]) if isinstance(existing_rt, dict) else []
            except Exception:
                existing_items = []
            existing_n = len(existing_items)
            if existing_n and len(citems) < existing_n:
                print(f'ERROR compact emit would shrink runtime manifest ({existing_n}->{len(citems)}) - manifest NOT written'); return 1
            if existing_n:
                # compare against the COMPACT form we are about to write (same schema as runtime)
                new_items = compact_manifest.get('items',[])
                new_by = {it.get('p'): it for it in new_items if isinstance(it,dict)}
                old_by = {it.get('p'): it for it in existing_items if isinstance(it,dict)}
                missing = set(old_by) - set(new_by)
                if missing:
                    print(f'ERROR compact emit would drop {len(missing)} existing identities - manifest NOT written'); return 1
                changed = []
                for p, old_it in old_by.items():
                    ni = new_by.get(p)
                    if ni is None: continue
                    def sig(it):
                        vs=[(v.get('w'),v.get('h'),v.get('u')) for v in (it.get('v') or []) if isinstance(v,dict)]
                        t=it.get('t') or {}; f=it.get('f') or {}
                        return (it.get('u'), it.get('ow'), it.get('oh'), tuple(vs), (t.get('w'),t.get('h'),t.get('u')), (f.get('w'),f.get('h'),f.get('u')))
                    if sig(old_it) != sig(ni): changed.append(p)
                if changed:
                    print(f'ERROR compact emit would change {len(changed)} existing identity/mapping entries - manifest NOT written'); return 1
        atomic_write_json(manifest_out, compact_manifest)
        print('DONE compact-from-canonical items=', len(compact_manifest['items']), 'variants=', compact_manifest['stats']['variants'])
        return 0

    # Build canonical full manifest from input inventory + existing runtime/canonical records + on-disk/sidecar metadata.
    # Never invents source hashes/processing records; preserves verified existing metadata where available.
    if args.build_canonical:
        existing_runtime={'items':[]}
        if manifest_out.exists():
            try: existing_runtime=json.loads(manifest_out.read_text(encoding='utf-8'))
            except Exception: existing_runtime={'items':[]}
        existing_canonical={'items':[]}
        if canonical_manifest_out.exists():
            try: existing_canonical=json.loads(canonical_manifest_out.read_text(encoding='utf-8'))
            except Exception: existing_canonical={'items':[]}
        def _norm_any(it):
            # reuse normalizer by calling inner logic via minimal copy
            if not isinstance(it, dict): return None
            pth = it.get('original_path') or it.get('p')
            if not pth: return None
            url = it.get('url') or it.get('u') or ('/' + pth[len('public/'):] if str(pth).startswith('public/') else '/' + str(pth))
            vars_in = it.get('variants') or it.get('v') or []
            vars_out=[]
            for v in vars_in:
                if not isinstance(v, dict): continue
                vars_out.append({'width': v.get('width', v.get('w')), 'height': v.get('height', v.get('h')), 'url': v.get('url', v.get('u')), 'bytes': v.get('bytes', v.get('b', 0)), 'quality': v.get('quality', v.get('q'))})
            vars_out=[v for v in vars_out if v.get('url') and v.get('width')]
            thumb = it.get('thumb') or it.get('t') or {}
            full = it.get('fullscreen') or it.get('f') or {}
            return {
                'original_path': pth,'url': url,'classification': it.get('classification'),'kind': it.get('kind'),
                'watermarked': (it.get('watermarked') if 'watermarked' in it else (it.get('wm') if 'wm' in it else (it.get('w') if isinstance(it.get('w'), bool) else None))),'original_width': it.get('original_width', it.get('ow')),
                'original_height': it.get('original_height', it.get('oh')),'original_bytes': it.get('original_bytes'),
                'sha256': it.get('sha256'),'variants': vars_out,
                'thumb': {'width': thumb.get('width', thumb.get('w')), 'height': thumb.get('height', thumb.get('h')), 'url': thumb.get('url', thumb.get('u')), 'bytes': thumb.get('bytes', thumb.get('b', 0)), 'quality': thumb.get('quality', thumb.get('q'))} if (thumb.get('url') or thumb.get('u')) else (vars_out[0] if vars_out else None),
                'fullscreen': {'width': full.get('width', full.get('w')), 'height': full.get('height', full.get('h')), 'url': full.get('url', full.get('u')), 'bytes': full.get('bytes', full.get('b', 0)), 'quality': full.get('quality', full.get('q'))} if (full.get('url') or full.get('u')) else (vars_out[-1] if vars_out else None),
            }
        by_path={}
        for srcm in [existing_runtime, existing_canonical]:
            for it in srcm.get('items',[]):
                n=_norm_any(it)
                if n and n.get('original_path'):
                    by_path.setdefault(n['original_path'], {}).update({k:v for k,v in n.items() if v not in (None, [], {})})
        # enrich from input inventory (classification/sha256/bytes) when missing; never invent
        inv_by_path = {}
        for rec in items:
            pth = rec.get('path') or rec.get('original_path')
            if pth: inv_by_path[pth] = rec
        for pth, rec in inv_by_path.items():
            if pth in by_path:
                n = by_path[pth]
            else:
                # only include inventory-only records when valid generated derivatives exist on disk
                try:
                    rest = slugify_rel(pth)
                    existing_vars=[]
                    for w in WIDTHS_DEFAULT + [1156,1536,900]:
                        op = out_path_for(out_root, rest, w)
                        if op.exists():
                            try:
                                from PIL import Image as _I
                                with _I.open(op) as imv: vw,vh=imv.size
                                existing_vars.append({'width':vw,'height':vh,'url':'/' + op.relative_to(out_root.parent).as_posix().replace('public/',''),'bytes':op.stat().st_size,'quality':None})
                            except Exception:
                                pass
                    # also detect non-standard widths by glob
                    pdir = (out_root / Path(rest).parent)
                    stem = Path(rest).stem
                    if pdir.exists():
                        for fp in pdir.glob(stem+'__w*.webp'):
                            try:
                                vw=int(fp.stem.rsplit('__w',1)[1])
                            except Exception:
                                continue
                            url='/' + fp.relative_to(out_root.parent).as_posix().replace('public/','')
                            if any(v['url']==url for v in existing_vars): continue
                            try:
                                with Image.open(fp) as imv: vw2,vh=imv.size
                                existing_vars.append({'width':vw2,'height':vh,'url':url,'bytes':fp.stat().st_size,'quality':None})
                            except Exception:
                                pass
                    existing_vars=sorted(existing_vars, key=lambda x:x['width'])
                except Exception:
                    existing_vars=[]
                if not existing_vars:
                    continue
                n={'original_path':pth, 'url': rec.get('url') or ('/' + pth[len('public/'):] if pth.startswith('public/') else '/' + pth), 'variants':existing_vars, 'thumb': next((v for v in existing_vars if v['width']>=640), existing_vars[0]), 'fullscreen': existing_vars[-1], 'watermarked': watermark_for(rec), 'original_width': rec.get('width'), 'original_height': rec.get('height'), 'original_bytes': rec.get('bytes')}
                by_path[pth]=n
            for k in ['classification','kind']:
                if not n.get(k) and rec.get(k): n[k]=rec.get(k)
            if not n.get('sha256') and (rec.get('sha256') or rec.get('source_sha256_before') or rec.get('source_sha256_after')):
                n['sha256']=rec.get('sha256') or rec.get('source_sha256_before') or rec.get('source_sha256_after')
            if not n.get('original_bytes') and rec.get('bytes'): n['original_bytes']=rec.get('bytes')
            if not n.get('original_width') and rec.get('width'): n['original_width']=rec.get('width')
            if not n.get('original_height') and rec.get('height'): n['original_height']=rec.get('height')
        # as a final fallback, read sidecar metadata for bytes/quality/width/height if missing
        cache_root = report_out.parent / 'image-cache'
        for pth, n in by_path.items():
            try:
                rest = slugify_rel(pth)
            except Exception:
                continue
            for v in n.get('variants',[]) or []:
                if v.get('bytes') and v.get('quality') and v.get('height'): continue
                try:
                    meta_path = sidecar_path_for(cache_root, rest, int(v['width']))
                    if meta_path.exists():
                        oldm=json.loads(meta_path.read_text(encoding='utf-8'))
                        v.setdefault('bytes', None); v.setdefault('quality', None); v.setdefault('height', None)
                        if not v.get('bytes'):
                            outp = ROOT / ('public' + v['url']) if str(v.get('url','')).startswith('/images-optimized/') else None
                            if outp and outp.exists(): v['bytes']=outp.stat().st_size
                        if not v.get('quality') and oldm.get('quality'): v['quality']=oldm.get('quality')
                        if not v.get('height') and oldm.get('height'): v['height']=oldm.get('height')
                except Exception:
                    pass
        # preserve only entries with valid variants
        by_path = {p:n for p,n in by_path.items() if n.get('variants')}
        canonical_manifest={'config':{'text':TEXT,'opacity':OPACITY,'css_angle_deg':CSS_ANGLE,'pillow_angle_deg':PILLOW_ANGLE,'scale':SCALE,'color':'#FFFFFF','alpha':COLOR[3],'font_sha256':FONT_HASH,'pillow_version':PILLOW_VERSION,'config_hash':CONFIG_HASH,'widths':WIDTHS_DEFAULT},'items':list(by_path.values()),'stats':{'items':len(by_path),'variants':sum(len(i.get('variants',[])) for i in by_path.values())}}
        atomic_write_json(canonical_manifest_out, canonical_manifest)
        print('DONE build-canonical items=', len(by_path), 'variants=', canonical_manifest['stats']['variants'])
        return 0

    existing_manifest={'items':[]}
    # prefer canonical full manifest when present; fall back to runtime manifest
    for cand in [canonical_manifest_out, manifest_out]:
        if cand.exists():
            try:
                existing_manifest=json.loads(cand.read_text(encoding='utf-8'))
                break
            except Exception:
                existing_manifest={'items':[]}
    def _norm_existing(it):
        # accept compact (p/u/w/ow/oh/v/t/f) or full schema
        if not isinstance(it, dict): return None
        pth = it.get('original_path') or it.get('p')
        if not pth: return None
        url = it.get('url') or it.get('u') or ('/' + pth[len('public/'):] if str(pth).startswith('public/') else '/' + str(pth))
        vars_in = it.get('variants') or it.get('v') or []
        vars_out=[]
        for v in vars_in:
            if not isinstance(v, dict): continue
            vars_out.append({'width': v.get('width', v.get('w')), 'height': v.get('height', v.get('h')), 'url': v.get('url', v.get('u')), 'bytes': v.get('bytes', v.get('b', 0)), 'quality': v.get('quality', v.get('q'))})
        vars_out=[v for v in vars_out if v.get('url') and v.get('width')]
        thumb = it.get('thumb') or it.get('t') or {}
        full = it.get('fullscreen') or it.get('f') or {}
        return {
            'original_path': pth,
            'url': url,
            'classification': it.get('classification'),
            'kind': it.get('kind'),
            'watermarked': (it.get('watermarked') if 'watermarked' in it else (it.get('wm') if 'wm' in it else (it.get('w') if isinstance(it.get('w'), bool) else None))),
            'original_width': it.get('original_width', it.get('ow')),
            'original_height': it.get('original_height', it.get('oh')),
            'original_bytes': it.get('original_bytes'),
            'sha256': it.get('sha256'),
            'variants': vars_out,
            'thumb': {'width': thumb.get('width', thumb.get('w')), 'height': thumb.get('height', thumb.get('h')), 'url': thumb.get('url', thumb.get('u')), 'bytes': thumb.get('bytes', thumb.get('b', 0)), 'quality': thumb.get('quality', thumb.get('q'))} if (thumb.get('url') or thumb.get('u')) else (vars_out[0] if vars_out else None),
            'fullscreen': {'width': full.get('width', full.get('w')), 'height': full.get('height', full.get('h')), 'url': full.get('url', full.get('u')), 'bytes': full.get('bytes', full.get('b', 0)), 'quality': full.get('quality', full.get('q'))} if (full.get('url') or full.get('u')) else (vars_out[-1] if vars_out else None),
        }
    existing_by_path={}
    for it in existing_manifest.get('items',[]):
        n=_norm_existing(it)
        if n and n.get('original_path'):
            existing_by_path[n['original_path']] = n

    manifest={'config':{
        'text':TEXT,'opacity':OPACITY,'css_angle_deg':CSS_ANGLE,'pillow_angle_deg':PILLOW_ANGLE,
        'scale':SCALE,'color':'#FFFFFF','alpha':COLOR[3],'font_sha256':FONT_HASH,
        'pillow_version':PILLOW_VERSION,'config_hash':CONFIG_HASH,'widths':WIDTHS_DEFAULT
    }, 'items':[],'stats':{}}

    total_variants=0; total_bytes=0; errors=[]; skipped=0; generated=0; processed=0

    for rec in items:
        if not should_include(rec):
            continue
        rel=rec.get('path') or rec.get('original_path')
        if not rel: continue
        if args.only and not any(s.lower() in rel.lower() for s in args.only):
            # keep existing manifest entry if present
            if rel in existing_by_path:
                manifest['items'].append(existing_by_path[rel])
            continue
        src=resolve_source(rec, backup_root)
        if not src or not src.exists():
            errors.append({'path':rel,'error':'missing source (public and backup)'})
            continue
        rest = slugify_rel(rel)
        wm = watermark_for(rec)
        try:
            actual_hash = sha256_file(src)
        except Exception as e:
            errors.append({'path':rel,'error':f'hash:{e}'})
            continue
        expected_hash = rec.get('sha256') or rec.get('source_sha256_before') or rec.get('source_sha256_after')
        if not expected_hash:
            errors.append({'path':rel,'error':'missing expected source hash in inventory/manifest'})
            continue
        if actual_hash != expected_hash:
            errors.append({'path':rel,'error':f'source hash mismatch expected={expected_hash} actual={actual_hash}'})
            continue
        rec_hash = actual_hash  # verified source hash
        try:
            with Image.open(src) as im0:
                im = ImageOps.exif_transpose(im0)
                im.load()
                orig_w, orig_h = im.size
                has_alpha = im.mode in ('RGBA','LA') or (im.mode=='P' and 'transparency' in im.info)
                base = im.convert('RGBA') if has_alpha else im.convert('RGB')
        except Exception as e:
            errors.append({'path':rel,'error':f'open:{e}'})
            continue

        widths = choose_widths(orig_w)
        variants=[]
        for w in widths:
            if w > orig_w: continue
            out_path = out_path_for(out_root, rest, w)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            key = {'src':rec_hash,'w':w,'wm':wm,'cfg':CONFIG_HASH}
            key_hash = hashlib.sha256(json.dumps(key,sort_keys=True).encode()).hexdigest()
            legacy_key_hash = hashlib.sha256(json.dumps({'src':rec_hash,'w':w,'wm':wm,'cfg':LEGACY_CONFIG_HASH}, sort_keys=True).encode()).hexdigest()
            cache_root = report_out.parent / 'image-cache'
            meta_path = sidecar_path_for(cache_root, rest, w)
            meta_path.parent.mkdir(parents=True, exist_ok=True)
            if (not args.force) and out_path.exists() and meta_path.exists():
                try:
                    oldm=json.loads(meta_path.read_text(encoding='utf-8'))
                    sidecar_ok = False
                    # Current-format sidecar: full binding
                    if oldm.get('key_hash')==key_hash and oldm.get('config_hash')==CONFIG_HASH and oldm.get('source_sha256')==rec_hash and int(oldm.get('width',-1))==w:
                        sidecar_ok = True
                    # Legacy sidecar migration: key_hash binds verified source hash + legacy config + width + watermark flag.
                    elif oldm.get('key_hash')==legacy_key_hash and int(oldm.get('width',-1))==w and bool(oldm.get('watermarked'))==bool(wm):
                        # only accept if source hash is verified (already checked above) and output decodes to expected width
                        sidecar_ok = True
                        meta_upgrade = dict(oldm)
                        meta_upgrade.update({'key_hash':key_hash,'config_hash':CONFIG_HASH,'source_sha256':rec_hash,'font_sha256':FONT_HASH,'pillow_version':PILLOW_VERSION})
                        atomic_write_json(meta_path, meta_upgrade)
                    if sidecar_ok:
                        with Image.open(out_path) as tv: tv.verify()
                        with Image.open(out_path) as tv2: vw,vh = tv2.size
                        if vw != w:
                            sidecar_ok = False
                        else:
                            variants.append({'width':vw,'height':vh,'url':'/' + out_path.relative_to(out_root.parent).as_posix().replace('public/',''),'bytes':out_path.stat().st_size,'quality':oldm.get('quality', quality_for(vw))})
                            skipped+=1
                            continue
                except Exception:
                    pass

            # No sidecar-less reuse: existing webp without verified cache metadata must be regenerated.

            if args.dry_run:
                errors.append({'path':rel,'error':'dry-run would generate'})
                continue
            if w == orig_w:
                work = base.copy(); out_w,out_h = orig_w, orig_h
            else:
                out_h = max(1, int(round(orig_h * (w / orig_w))))
                work = base.resize((w,out_h), Image.Resampling.LANCZOS); out_w,out_h = w,out_h
            if wm:
                wm_layer = make_watermark(out_w,out_h)
                if work.mode != 'RGBA': work = work.convert('RGBA')
                comp = Image.new('RGBA',(out_w,out_h),(0,0,0,0))
                comp.paste(work,(0,0))
                wm_canvas = Image.new('RGBA',(out_w,out_h),(0,0,0,0))
                wm_canvas.alpha_composite(wm_layer, ((out_w-wm_layer.size[0])//2, (out_h-wm_layer.size[1])//2))
                if has_alpha:
                    # prevent watermark pixels over fully transparent regions
                    r,g,b,a = wm_canvas.split()
                    a = ImageChops.multiply(a, comp.split()[-1])
                    wm_canvas = Image.merge('RGBA',(r,g,b,a))
                comp = Image.alpha_composite(comp, wm_canvas)
                save_img = comp if has_alpha else comp.convert('RGB')
            else:
                save_img = work if (has_alpha or work.mode!='RGBA') else work.convert('RGB')
                if not has_alpha and save_img.mode=='RGBA': save_img = save_img.convert('RGB')
            q = quality_for(out_w)
            save_img.save(out_path, 'WEBP', quality=q, method=6)
            with Image.open(out_path) as t: t.verify()
            meta={'key_hash':key_hash,'width':out_w,'height':out_h,'quality':q,'watermarked':wm,'source':rel,'source_sha256':rec_hash,'config_hash':CONFIG_HASH,'font_sha256':FONT_HASH,'pillow_version':PILLOW_VERSION}
            atomic_write_json(meta_path, meta)
            variants.append({'width':out_w,'height':out_h,'url':'/' + out_path.relative_to(out_root.parent).as_posix().replace('public/',''),'bytes':out_path.stat().st_size,'quality':q})
            generated+=1

        variants=sorted(variants, key=lambda x:x['width'])
        if not variants:
            errors.append({'path':rel,'error':'no variants generated'})
            continue
        thumb = next((v for v in variants if v['width']>=640), variants[0])
        fullscreen = variants[-1]
        total_variants += len(variants)
        total_bytes += sum(v['bytes'] for v in variants)
        url = rec.get('url') or ('/' + rel[len('public/'):] if rel.startswith('public/') else '/' + rel)
        manifest['items'].append({
            'original_path': rel,'url': url,'classification': rec.get('classification'),'kind': rec.get('kind'),
            'watermarked': wm,'original_width': orig_w,'original_height': orig_h,'original_bytes': src.stat().st_size,
            'sha256': rec_hash,'variants': variants,'thumb': thumb,'fullscreen': fullscreen,
        })
        processed+=1
        print(f"OK {rel} -> {len(variants)} variants")

    report_stats={'items':len(manifest['items']),'variants':total_variants,'variant_bytes':total_bytes,'generated':generated,'skipped':skipped,'errors':errors,'font_sha256':FONT_HASH,'pillow_version':PILLOW_VERSION,'config_hash':CONFIG_HASH,'source_input':str(input_path)}
    manifest['stats']=dict(report_stats)

    # safety: never overwrite manifests with incomplete results
    is_prod_manifest = manifest_out.resolve() == DEFAULT_MANIFEST_OUT.resolve()
    if errors:
        report_out.parent.mkdir(parents=True, exist_ok=True)

        atomic_write_json(report_out, report_stats)
        print(f'ERRORS={len(errors)} - manifest NOT written')
        for e in errors[:20]: print(' -',e)
        return 1
    existing_paths=set(existing_by_path.keys())
    new_paths=set(it['original_path'] for it in manifest['items'])
    # filtered runs: merge unselected existing items (normalized full schema)
    if args.only:
        for pth in existing_paths - new_paths:
            manifest['items'].append(existing_by_path[pth])
        manifest['stats']['items']=len(manifest['items'])
        manifest['stats']['variants']=sum(len(i.get('variants',[])) for i in manifest['items'])
        manifest['stats']['variant_bytes']=sum(sum(v.get('bytes',0) for v in i.get('variants',[])) for i in manifest['items'])
    missing = existing_paths - set(it['original_path'] for it in manifest['items'])
    if is_prod_manifest and missing:
        atomic_write_json(report_out, report_stats | {'missing_paths':sorted(missing)})
        print(f'ERROR missing {len(missing)} existing manifest items - manifest NOT written')
        return 1
    if is_prod_manifest and existing_by_path:
        def fsig(it):
            vs=[(v.get('width'),v.get('height'),v.get('url')) for v in (it.get('variants') or []) if isinstance(v,dict)]
            t=it.get('thumb') or {}; f=it.get('fullscreen') or {}
            return (it.get('url'), it.get('original_width'), it.get('original_height'), tuple(vs), (t.get('width'),t.get('height'),t.get('url')), (f.get('width'),f.get('height'),f.get('url')))
        changed=[]
        new_by={it.get('original_path'):it for it in manifest.get('items',[]) if isinstance(it,dict)}
        for p, old_it in existing_by_path.items():
            ni=new_by.get(p)
            if ni and fsig(old_it)!=fsig(ni): changed.append(p)
        if changed:
            atomic_write_json(report_out, report_stats | {'changed_identity_mappings':sorted(changed)[:50], 'changed_count':len(changed)})
            print(f'ERROR would change {len(changed)} existing identity/mapping entries - manifest NOT written')
            return 1
    # write canonical full manifest (private processing metadata) for deterministic rebuilds
    canonical_manifest = dict(manifest)
    canonical_manifest['stats'] = dict(report_stats)
    atomic_write_json(canonical_manifest_out, canonical_manifest)

    # compact runtime manifest: no local filesystem paths/private processing metadata
    def _compact_variant(v):
        if not v: return None
        return {'u': v.get('url'), 'w': v.get('width'), 'h': v.get('height')}
    def _compact_item(it):
        out = {
            'p': it.get('original_path'),
            'u': it.get('url'),
            'w': it.get('watermarked'),
            'ow': it.get('original_width'),
            'oh': it.get('original_height'),
            'v': [_compact_variant(v) for v in (it.get('variants') or []) if v and v.get('url')],
        }
        t = it.get('thumb'); f = it.get('fullscreen')
        if t and t.get('url'): out['t'] = _compact_variant(t)
        if f and f.get('url'): out['f'] = _compact_variant(f)
        return out
    compact_manifest = {
        'config': {'watermarked': True, 'format': 'webp'},
        'items': [_compact_item(it) for it in manifest.get('items',[])],
        'stats': {'items': len(manifest.get('items',[])), 'variants': sum(len(i.get('variants',[])) for i in manifest.get('items',[]))}
    }
    atomic_write_json(manifest_out, compact_manifest)
    atomic_write_json(report_out, report_stats)
    print('DONE items=',len(manifest['items']),'variants=',total_variants,'generated=',generated,'skipped=',skipped,'errors=',len(errors), 'canonical=', str(canonical_manifest_out))
    return 0

if __name__=='__main__':
    raise SystemExit(main())
