'use client';

import Link from 'next/link';
import { ArrowDown, ChevronRight } from 'lucide-react';

export function ArtHero() {
  return (
    <section className="relative min-h-screen bg-[#F8F6F3] flex items-center justify-center overflow-hidden">
      <div className="absolute inset-0 bg-[#F8F6F3]">
        <img
          src="/images-optimized/arts/old-master-copy/landscapes_by_mnorma_d3gpwbi__w960.webp"
          srcSet="/images-optimized/arts/old-master-copy/landscapes_by_mnorma_d3gpwbi__w640.webp 640w, /images-optimized/arts/old-master-copy/landscapes_by_mnorma_d3gpwbi__w960.webp 960w, /images-optimized/arts/old-master-copy/landscapes_by_mnorma_d3gpwbi__w1280.webp 1280w, /images-optimized/arts/old-master-copy/landscapes_by_mnorma_d3gpwbi__w1600.webp 1600w"
          sizes="100vw"
          alt="Fine art gallery showcase background"
          className="absolute inset-0 w-full h-full object-cover object-center opacity-[0.30]"
          fetchPriority="high"
          decoding="async"
          loading="eager"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-[#F8F6F3] via-transparent to-[#F8F6F3]/50" />
      </div>

      <div className="relative z-10 text-center px-4 max-w-5xl mx-auto">
        <p className="text-[#B08D57] text-sm tracking-[0.4em] uppercase mb-6">
          Fine Arts &amp; Creative Works
        </p>

        <h1 className="font-playfair text-5xl md:text-7xl lg:text-8xl text-[#111111] mb-6">
          Art Gallery
        </h1>

        <p className="text-[#555555] text-lg md:text-xl max-w-2xl mx-auto mb-12 leading-relaxed">
          Timeless artistic creations that capture emotion, beauty, and the
          essence of human expression through various mediums.
        </p>

        <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
          <Link
            href="#gallery"
            className="px-8 py-4 bg-[#B08D57] text-[#FCFBF8] font-semibold rounded-md hover:bg-[#D4AF37] transition-colors duration-300 flex items-center gap-2 shadow-lg shadow-[#B08D57]/10"
          >
            View Gallery
            <ChevronRight size={18} />
          </Link>
          <Link
            href="#courses"
            className="px-8 py-4 bg-transparent border border-[#E8E4DD] text-[#555555] font-medium rounded-md hover:bg-[#F3EEE5] hover:text-[#111111] transition-colors duration-300 text-center"
          >
            Courses &amp; Certification
          </Link>
          <Link
            href="#commission"
            className="px-8 py-4 bg-transparent border border-[#E8E4DD] text-[#555555] font-medium rounded-md hover:bg-[#F3EEE5] hover:text-[#111111] transition-colors duration-300 text-center"
          >
            Commission Artwork
          </Link>
        </div>
      </div>

      <div className="absolute bottom-8 left-1/2 -translate-x-1/2" aria-hidden="true">
        <div className="animate-bounce">
          <ArrowDown size={20} className="text-[#B08D57]" />
        </div>
      </div>
    </section>
  );
}
