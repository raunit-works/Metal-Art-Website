'use client';

import React, { useCallback, useEffect, useRef, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { ChevronLeft, ChevronRight, X } from 'lucide-react';
import { Project, ProjectImage } from '@/types';
import { ReliableImage } from '@/components/shared/ReliableImage';

interface SteelProjectGalleryProps {
  project: Project;
  onClose: () => void;
}

const GALLERY_TIMEOUT_MS = 15000;
const LIGHTBOX_TIMEOUT_MS = 15000;

export function SteelProjectGallery({ project, onClose }: SteelProjectGalleryProps) {
  const images = (project.images || []) as ProjectImage[];
  const [activeImageIndex, setActiveImageIndex] = useState(0);
  const [isLightboxOpen, setIsLightboxOpen] = useState(false);

  const lightboxRef = useRef<HTMLDivElement>(null);
  const swipeStartRef = useRef<number | null>(null);

  // Clamp index if project/images change.
  useEffect(() => {
    if (images.length === 0) {
      setActiveImageIndex(0);
      setIsLightboxOpen(false);
      return;
    }
    setActiveImageIndex((prev) => Math.min(prev, images.length - 1));
  }, [images.length]);

  const handleNext = useCallback(() => {
    if (images.length === 0) return;
    setActiveImageIndex((prev) => (prev + 1) % images.length);
  }, [images.length]);

  const handlePrev = useCallback(() => {
    if (images.length === 0) return;
    setActiveImageIndex((prev) => (prev - 1 + images.length) % images.length);
  }, [images.length]);

  const openLightbox = (index: number) => {
    if (index < 0 || index >= images.length) return;
    setActiveImageIndex(index);
    setIsLightboxOpen(true);
  };

  const closeLightbox = useCallback(() => {
    setIsLightboxOpen(false);
  }, []);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (!isLightboxOpen) {
        if (e.key === 'Escape') {
          onClose();
        }
        return;
      }

      if (e.key === 'ArrowLeft') {
        handlePrev();
      } else if (e.key === 'ArrowRight') {
        handleNext();
      } else if (e.key === 'Escape') {
        closeLightbox();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isLightboxOpen, images.length, onClose, handleNext, handlePrev, closeLightbox]);

  useEffect(() => {
    if (!isLightboxOpen) return;

    const handleFocusTrap = (e: KeyboardEvent) => {
      if (e.key === 'Tab' && lightboxRef.current) {
        const focusableElements = lightboxRef.current.querySelectorAll(
          'button, [tabindex="0"]'
        );
        if (focusableElements.length === 0) return;

        const firstElement = focusableElements[0] as HTMLElement;
        const lastElement = focusableElements[focusableElements.length - 1] as HTMLElement;

        if (e.shiftKey) {
          if (document.activeElement === firstElement) {
            lastElement.focus();
            e.preventDefault();
          }
        } else {
          if (document.activeElement === lastElement) {
            firstElement.focus();
            e.preventDefault();
          }
        }
      }
    };

    window.addEventListener('keydown', handleFocusTrap);

    const closeBtn = lightboxRef.current?.querySelector(
      '[aria-label="Close Lightbox"]'
    ) as HTMLElement;
    closeBtn?.focus();

    return () => window.removeEventListener('keydown', handleFocusTrap);
  }, [isLightboxOpen]);

  const handleTouchStart = (e: React.TouchEvent) => {
    swipeStartRef.current = e.touches[0].clientX;
  };

  const handleTouchEnd = (e: React.TouchEvent) => {
    if (swipeStartRef.current === null) return;
    const swipeEnd = e.changedTouches[0].clientX;
    const diff = swipeStartRef.current - swipeEnd;
    const minSwipe = 50;

    if (diff > minSwipe) {
      handleNext();
    } else if (diff < -minSwipe) {
      handlePrev();
    }
    swipeStartRef.current = null;
  };

  if (images.length === 0) return null;

  const activeImage = images[Math.min(activeImageIndex, images.length - 1)];

  return (
    <div className="w-full max-h-[90vh] md:max-h-[85vh] overflow-y-auto bg-brand-primary text-white p-6 md:p-10 scrollbar-thin scrollbar-thumb-white/10">
      <div className="flex items-center justify-between mb-8 pb-4 border-b border-white/10">
        <h2 className="font-playfair text-3xl md:text-4xl text-white font-medium leading-tight">
          {project.title}
        </h2>
        <button
          onClick={onClose}
          className="text-white/60 hover:text-white transition-colors p-2.5 bg-white/5 hover:bg-white/10 rounded-full"
          aria-label="Close Gallery"
        >
          <X size={24} />
        </button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-6">
        {images.map((img, idx) => (
          <div
            key={`${img.src}-${idx}`}
            role="button"
            tabIndex={0}
            className="group relative aspect-square rounded-xl overflow-hidden shadow-md cursor-pointer bg-black/20 border border-white/5 text-left"
            onClick={() => openLightbox(idx)}
            onKeyDown={(e) => {
              if (e.key !== 'Enter' && e.key !== ' ') return;
              // Ignore key events originating from nested interactive controls (e.g. Retry button).
              const target = e.target as HTMLElement | null;
              if (target && target !== e.currentTarget) {
                const interactive = target.closest('button, a, input, select, textarea, [role="button"]');
                if (interactive && interactive !== e.currentTarget) return;
              }
              e.preventDefault();
              openLightbox(idx);
            }}
            aria-label={`Open image ${idx + 1} for ${project.title}`}
          >
            <ReliableImage
              src={img.src}
              alt={img.alt || `${project.title} Image ${idx + 1}`}
              fill
              sizes="(max-width: 640px) 100vw, (max-width: 768px) 50vw, (max-width: 1024px) 33vw, 25vw"
              className="object-cover transition-all duration-500 ease-out group-hover:scale-[1.03]"
              priority={idx === 0}
              loading={idx === 0 ? 'eager' : 'lazy'}
              timeoutMs={GALLERY_TIMEOUT_MS}
            />
          </div>
        ))}
      </div>

      <AnimatePresence>
        {isLightboxOpen && activeImage && (
          <motion.div
            ref={lightboxRef}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-[200] bg-black/95 backdrop-blur-md flex items-center justify-center select-none"
            onClick={closeLightbox}
            onTouchStart={handleTouchStart}
            onTouchEnd={handleTouchEnd}
          >
            <button
              aria-label="Close Lightbox"
              onClick={(e) => {
                e.stopPropagation();
                closeLightbox();
              }}
              className="absolute top-6 right-6 text-white/60 hover:text-white p-3 bg-white/10 hover:bg-white/20 rounded-full transition-colors z-[210]"
            >
              <X size={24} />
            </button>

            <button
              aria-label="Previous Image"
              onClick={(e) => {
                e.stopPropagation();
                handlePrev();
              }}
              className="absolute left-6 top-1/2 -translate-y-1/2 bg-black/60 border border-white/10 hover:border-brand-secondary p-3 rounded-full text-white hover:bg-black/90 transition-all z-[210]"
            >
              <ChevronLeft size={24} />
            </button>

            <button
              aria-label="Next Image"
              onClick={(e) => {
                e.stopPropagation();
                handleNext();
              }}
              className="absolute right-6 top-1/2 -translate-y-1/2 bg-black/60 border border-white/10 hover:border-brand-secondary p-3 rounded-full text-white hover:bg-black/90 transition-all z-[210]"
            >
              <ChevronRight size={24} />
            </button>

            <div
              className="relative w-full h-[80vh] max-w-5xl px-4"
              onClick={(e) => e.stopPropagation()}
            >
              <ReliableImage
                key={activeImage.src}
                src={activeImage.src}
                alt={activeImage.alt || `${project.title} Full Image`}
                fill
                priority
                sizes="100vw"
                className="object-contain"
                loading="eager"
                timeoutMs={LIGHTBOX_TIMEOUT_MS}
                prefer="fullscreen"
              />
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
