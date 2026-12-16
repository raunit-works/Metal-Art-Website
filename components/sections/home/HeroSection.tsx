'use client';

import Link from 'next/link';
import { ArrowDown, ChevronRight } from 'lucide-react';

export function HeroSection() {
  return (
    <section className="relative h-screen w-full overflow-hidden bg-brand-primary">
      <div className="absolute inset-0">
        <img
          src="/images-optimized/gallery/homeimg__w1600.webp"
          srcSet="/images-optimized/gallery/homeimg__w640.webp 640w, /images-optimized/gallery/homeimg__w960.webp 960w, /images-optimized/gallery/homeimg__w1280.webp 1280w, /images-optimized/gallery/homeimg__w1600.webp 1600w"
          sizes="100vw"
          alt="Luxury Metal Works and Fine Art Studio"
          className="absolute inset-0 w-full h-full object-cover object-center"
          fetchPriority="high"
          decoding="async"
          loading="eager"
        />
        <div className="absolute inset-0 bg-gradient-to-b from-brand-primary/70 via-brand-primary/50 to-brand-primary/90" />
        <div className="absolute inset-0 bg-gradient-to-r from-brand-primary/60 to-transparent" />
      </div>

      <div className="relative z-10 flex h-full items-center justify-center px-4 sm:px-6 lg:px-8">
        <div className="max-w-5xl mx-auto text-center">
          <p className="mb-6 text-sm md:text-base uppercase tracking-[0.4em] text-brand-secondary">
            Precision in Metal. Creativity in Art
          </p>

          <h1 className="text-white leading-[1.25]">
            <span className="block font-playfair text-5xl sm:text-6xl md:text-7xl lg:text-8xl font-semibold">
              Aakriti Atelier
            </span>
            <span className="block font-greatvibes text-gradient text-4xl sm:text-5xl md:text-6xl lg:text-7xl font-normal tracking-wide leading-[1.8] pt-4 pb-4 overflow-visible">
              Shaping Ideas Into Reality
            </span>
          </h1>

          <p className="mx-auto mt-4 mb-12 max-w-2xl text-lg md:text-xl leading-relaxed text-white/75">
            We craft architectural metal masterpieces and timeless artistic
            creations that transform spaces into extraordinary experiences.
          </p>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-4 sm:gap-6">
            <Link
              href="/steel-works"
              className="group px-8 py-4 bg-brand-secondary text-white rounded-sm font-medium hover:bg-brand-accent transition-colors duration-300 flex items-center gap-2"
            >
              Explore Metal Works
              <ChevronRight size={18} className="transition-transform group-hover:translate-x-1" />
            </Link>
            <Link
              href="/art-gallery"
              className="group px-8 py-4 border border-white/30 text-white rounded-sm font-medium hover:bg-white/10 transition-colors duration-300 flex items-center gap-2"
            >
              Explore Art Gallery
              <ChevronRight size={18} className="transition-transform group-hover:translate-x-1" />
            </Link>
          </div>
        </div>
      </div>

      <div className="absolute bottom-8 left-1/2 -translate-x-1/2 z-10" aria-hidden="true">
        <div className="animate-bounce flex flex-col items-center gap-2">
          <span className="text-xs uppercase tracking-[0.3em] text-white/50">Scroll</span>
          <ArrowDown size={20} className="text-brand-secondary" />
        </div>
      </div>

      <div className="absolute top-1/4 right-8 hidden h-32 w-px bg-gradient-to-b from-transparent via-brand-secondary/50 to-transparent lg:block" />
      <div className="absolute bottom-1/4 left-8 hidden h-32 w-px bg-gradient-to-b from-transparent via-brand-secondary/50 to-transparent lg:block" />
    </section>
  );
}
