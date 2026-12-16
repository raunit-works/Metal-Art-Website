import { getOptimizedImage, getVariantUrl } from './loader';

export function resolveImageSrc(originalUrl: string, prefer: 'thumb'|'fullscreen'|'original' = 'thumb'): string {
  const entry = getOptimizedImage(originalUrl);
  if (!entry) return originalUrl;
  if (prefer === 'fullscreen') return entry.fullscreen ? getVariantUrl(entry.fullscreen) : (entry.thumb ? getVariantUrl(entry.thumb) : originalUrl);
  if (prefer === 'thumb') return entry.thumb ? getVariantUrl(entry.thumb) : (entry.fullscreen ? getVariantUrl(entry.fullscreen) : originalUrl);
  return originalUrl;
}

export function resolveImageSrcSet(originalUrl: string): string | undefined {
  const entry = getOptimizedImage(originalUrl);
  if (!entry?.variants?.length) return undefined;
  return entry.variants.map(v => `${getVariantUrl(v)} ${v.width}w`).join(', ');
}

export function resolveImageDimensions(originalUrl: string): {width:number;height:number}|undefined {
  const entry = getOptimizedImage(originalUrl);
  if (!entry) return undefined;
  return { width: entry.original_width, height: entry.original_height };
}
