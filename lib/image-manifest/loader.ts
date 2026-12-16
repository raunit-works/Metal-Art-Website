import manifest from './image-manifest.json';

export type OptimizedVariant = { width:number; height:number; url:string };
export type OptimizedImageEntry = {
  original_path: string;
  url: string;
  watermarked: boolean;
  original_width: number;
  original_height: number;
  variants: OptimizedVariant[];
  thumb: OptimizedVariant;
  fullscreen: OptimizedVariant;
};

type SlimVariant = { w:number; h:number; u:string };
type SlimEntry = { p:string; u:string; w:boolean; ow:number; oh:number; v:SlimVariant[]; t:SlimVariant; f:SlimVariant };
type FullVariant = { width:number;height:number;url:string };
type FullEntry = { original_path:string;url:string;watermarked?:boolean;original_width:number;original_height:number;variants:FullVariant[];thumb:FullVariant;fullscreen:FullVariant };
type Manifest = { items: Array<SlimEntry | FullEntry> };
const m = manifest as unknown as Manifest;

function safeDecode(s: string): string { try { return decodeURIComponent(s); } catch { return s; } }
function encodePath(url: string): string {
  return url.split('/').map((seg, i) => (i === 0 && seg === '' ? seg : encodeURIComponent(safeDecode(seg)))).join('/');
}
function toVariant(v: SlimVariant): OptimizedVariant { return { width: v.w, height: v.h, url: v.u }; }
function toEntry(e: SlimEntry): OptimizedImageEntry {
  return {
    original_path: e.p,
    url: e.u,
    watermarked: !!e.w,
    original_width: e.ow,
    original_height: e.oh,
    variants: (e.v || []).map(toVariant),
    thumb: toVariant(e.t),
    fullscreen: toVariant(e.f),
  };
}

const byUrl = new Map<string, OptimizedImageEntry>();
function addKey(key: string | undefined, item: OptimizedImageEntry) {
  if (!key) return;
  const clean = key.split('?')[0].split('#')[0];
  byUrl.set(clean, item);
  byUrl.set(safeDecode(clean), item);
  byUrl.set(encodePath(clean), item);
}

function isSlim(e:any): e is SlimEntry { return e && typeof e.p === 'string' && Array.isArray(e.v); }
function normalize(raw:any): OptimizedImageEntry {
  if (isSlim(raw)) return toEntry(raw);
  const e = raw as FullEntry;
  return {
    original_path: e.original_path, url: e.url, watermarked: !!e.watermarked,
    original_width: e.original_width, original_height: e.original_height,
    variants: (e.variants||[]).map(v=>({width:v.width,height:v.height,url:v.url})),
    thumb: {width:e.thumb.width,height:e.thumb.height,url:e.thumb.url},
    fullscreen: {width:e.fullscreen.width,height:e.fullscreen.height,url:e.fullscreen.url},
  };
}
for (const raw of m.items || []) {
  const item = normalize(raw as any);
  addKey(item.url, item);
  addKey(item.original_path?.startsWith('public/') ? '/' + item.original_path.slice('public/'.length) : item.original_path, item);
  for (const v of item.variants || []) addKey(v.url, item);
}

export function normalizeImageUrl(url?: string): string | undefined {
  if (!url) return undefined;
  return url.split('?')[0].split('#')[0];
}
export function getOptimizedImage(url?: string): OptimizedImageEntry | undefined {
  const clean = normalizeImageUrl(url);
  if (!clean) return undefined;
  return byUrl.get(clean) || byUrl.get(safeDecode(clean)) || byUrl.get(encodePath(clean));
}
export function encodeImageUrl(url: string): string { return encodePath(url); }
export function getVariantUrl(v: OptimizedVariant): string { return encodePath(v.url); }
export function getResponsiveProps(url?: string) {
  const entry = getOptimizedImage(url);
  if (!entry || !entry.variants?.length) return null;
  const src = getVariantUrl(entry.thumb || entry.variants[0]);
  const srcSet = entry.variants.map(v => `${getVariantUrl(v)} ${v.width}w`).join(', ');
  return { src, srcSet, width: entry.original_width, height: entry.original_height };
}
export function getBestVariant(url?: string, preferredWidth=1280): OptimizedVariant | undefined {
  const entry = getOptimizedImage(url);
  if (!entry) return undefined;
  const sorted = [...entry.variants].sort((a,b)=>a.width-b.width);
  return sorted.find(v => v.width >= preferredWidth) || sorted[sorted.length-1];
}
export function getThumb(url?: string){ const e=getOptimizedImage(url); return e?.thumb ? { ...e.thumb, url: getVariantUrl(e.thumb) } : undefined; }
export function getFullscreen(url?: string){ const e=getOptimizedImage(url); return e?.fullscreen ? { ...e.fullscreen, url: getVariantUrl(e.fullscreen) } : undefined; }
export function getAllManifestItems(){ return (m.items || []).map((x:any)=>normalize(x)); }
