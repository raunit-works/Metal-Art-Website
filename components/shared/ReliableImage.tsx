'use client';

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { getOptimizedImage, getVariantUrl } from '@/lib/image-manifest/loader';

const DEFAULT_TIMEOUT_MS = 15000;
const MAX_MANUAL_RETRIES = 3;

type ImageStatus = 'idle' | 'loading' | 'loaded' | 'error' | 'timeout';

interface ReliableImageProps {
  src: string;
  alt: string;
  width?: number;
  height?: number;
  fill?: boolean;
  sizes?: string;
  className?: string;
  priority?: boolean;
  loading?: 'eager' | 'lazy';
  timeoutMs?: number;
  maxRetries?: number;
  quality?: number;
  onLoad?: () => void;
  onError?: () => void;
  fallback?: React.ReactNode;
  prefer?: 'thumb' | 'fullscreen';
}

export function ReliableImage({
  src,
  alt,
  width,
  height,
  fill = false,
  sizes,
  className = '',
  priority = false,
  loading,
  timeoutMs = DEFAULT_TIMEOUT_MS,
  maxRetries = MAX_MANUAL_RETRIES,
  quality,
  onLoad,
  onError,
  fallback,
  prefer = 'thumb',
}: ReliableImageProps) {
  const [status, setStatus] = useState<ImageStatus>('idle');
  const [attempt, setAttempt] = useState(0);
  const [isActive, setIsActive] = useState(priority || loading === 'eager');

  const wrapperRef = useRef<HTMLDivElement | null>(null);
  const imgRef = useRef<HTMLImageElement | null>(null);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const requestIdRef = useRef(0);
  const loadedKeyRef = useRef<string | null>(null);

  const optimized = useMemo(() => getOptimizedImage(src), [src]);
  const resolvedSrc = useMemo(() => {
    if (!optimized) return src;
    const pick = prefer === 'fullscreen' ? optimized.fullscreen : optimized.thumb;
    return pick ? getVariantUrl(pick) : src;
  }, [optimized, src, prefer]);
  const srcSet = useMemo(() => optimized?.variants?.length ? optimized.variants.map(v => `${getVariantUrl(v)} ${v.width}w`).join(', ') : undefined, [optimized]);
  const resolvedWidth = width ?? optimized?.original_width;
  const resolvedHeight = height ?? optimized?.original_height;

  const requestKey = useMemo(() => `${resolvedSrc}::${attempt}`, [resolvedSrc, attempt]);

  const clearTimer = useCallback(() => {
    if (timerRef.current) {
      clearTimeout(timerRef.current);
      timerRef.current = null;
    }
  }, []);

  useEffect(() => {
    if (priority || loading === 'eager') {
      setIsActive(true);
      return;
    }
    const node = wrapperRef.current;
    if (!node) { setIsActive(true); return; }
    if (typeof IntersectionObserver === 'undefined') { setIsActive(true); return; }
    const observer = new IntersectionObserver((entries) => {
      if (entries.some((e) => e.isIntersecting)) { setIsActive(true); observer.disconnect(); }
    }, { rootMargin: '200px 0px' });
    observer.observe(node);
    return () => observer.disconnect();
  }, [priority, loading, requestKey]);

  useEffect(() => {
    clearTimer();
    requestIdRef.current += 1;
    const requestId = requestIdRef.current;
    loadedKeyRef.current = null;
    setStatus(isActive ? 'loading' : 'idle');
    if (!isActive) return;
    timerRef.current = setTimeout(() => {
      if (requestIdRef.current !== requestId) return;
      const img = imgRef.current;
      if (img && img.complete && img.naturalWidth > 0) { loadedKeyRef.current = requestKey; setStatus('loaded'); return; }
      setStatus((prev) => (prev === 'loaded' ? prev : 'timeout'));
    }, timeoutMs);
    return clearTimer;
  }, [requestKey, isActive, timeoutMs, clearTimer]);

  useEffect(() => {
    if (!isActive) return;
    const img = imgRef.current;
    if (!img) return;
    if (img.complete && img.naturalWidth > 0) {
      if (loadedKeyRef.current === requestKey) return;
      loadedKeyRef.current = requestKey;
      clearTimer();
      setStatus('loaded');
      onLoad?.();
    }
  }, [requestKey, isActive, clearTimer, onLoad]);

  useEffect(() => () => clearTimer(), [clearTimer]);

  const handleLoad = useCallback(() => {
    if (loadedKeyRef.current === requestKey) return;
    loadedKeyRef.current = requestKey;
    clearTimer();
    setStatus('loaded');
    onLoad?.();
  }, [clearTimer, onLoad, requestKey]);

  const handleError = useCallback(() => {
    const img = imgRef.current;
    if (img && img.complete && img.naturalWidth > 0) { handleLoad(); return; }
    clearTimer();
    setStatus('error');
    onError?.();
  }, [clearTimer, handleLoad, onError]);

  const handleRetry = useCallback((e?: React.MouseEvent<HTMLButtonElement>) => {
    e?.preventDefault();
    e?.stopPropagation();
    if (attempt >= maxRetries) return;
    clearTimer();
    loadedKeyRef.current = null;
    setAttempt((a) => a + 1);
    setStatus('loading');
    setIsActive(true);
  }, [attempt, clearTimer, maxRetries]);

  const showSpinner = isActive && (status === 'idle' || status === 'loading');
  const showError = status === 'error' || status === 'timeout';
  const isLoaded = status === 'loaded';
  const canRetry = attempt < maxRetries;
  const imgLoading = priority ? 'eager' : (loading || 'lazy');
  const wrapperClassName = fill ? 'absolute inset-0' : 'relative';

  return (
    <div ref={wrapperRef} className={wrapperClassName} aria-busy={showSpinner} data-image-status={status}>
      {isActive && (
        <img
          ref={imgRef}
          key={requestKey}
          src={resolvedSrc}
          srcSet={srcSet}
          alt={alt}
          width={fill ? undefined : resolvedWidth}
          height={fill ? undefined : resolvedHeight}
          sizes={sizes}
          loading={imgLoading}
          decoding="async"
          fetchPriority={priority ? 'high' : 'auto'}
          className={className}
          onLoad={handleLoad}
          onError={handleError}
          draggable={false}
          style={fill ? { position: 'absolute', inset: 0, width: '100%', height: '100%' } : undefined}
        />
      )}

      {showSpinner && (
        <div className="absolute inset-0 flex items-center justify-center bg-black/10 pointer-events-none">
          <div className="w-8 h-8 rounded-full border-2 border-white/20 border-t-brand-secondary animate-spin" />
        </div>
      )}

      {showError && (
        <div className="absolute inset-0 flex items-center justify-center bg-[#0D1321]/70 border border-dashed border-white/10">
          {fallback ?? (
            <div className="flex flex-col items-center gap-3 px-4 text-center">
              <span className="text-xs font-mono uppercase tracking-wider text-white/70">Unable to load image</span>
              {canRetry ? (
                <button type="button" onClick={handleRetry} className="px-3 py-1.5 text-xs uppercase tracking-wider rounded border border-white/20 text-white/80 hover:text-white hover:border-brand-secondary transition-colors" aria-label={`Retry loading ${alt}`}>
                  Retry
                </button>
              ) : (
                <span className="text-[10px] uppercase tracking-wider text-white/40">Retry unavailable</span>
              )}
            </div>
          )}
        </div>
      )}

      {isLoaded ? <span className="sr-only">Image loaded</span> : null}
    </div>
  );
}

ReliableImage.displayName = 'ReliableImage';
