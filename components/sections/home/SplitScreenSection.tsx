'use client';

import { useState } from 'react';
import Link from 'next/link';
import { ArrowRight, Wrench, Palette } from 'lucide-react';

export function SplitScreenSection() {
  const [activeSide, setActiveSide] = useState<'left' | 'right' | null>(null);

  return (
    <section className="h-screen min-h-[600px] relative overflow-hidden">
      <div className="flex h-full">
        <div
          className="relative cursor-pointer overflow-hidden transition-[flex] duration-500 ease-out"
          style={{ flex: activeSide === 'right' ? 1 : activeSide === 'left' ? 2 : 1 }}
          onMouseEnter={() => setActiveSide('left')}
          onMouseLeave={() => setActiveSide(null)}
        >
          <div
            className="absolute inset-0 bg-cover bg-center transition-transform duration-700"
            style={{
              backgroundImage: 'url(/images-optimized/gallery/metal-header__w960.webp)',
              transform: activeSide === 'left' ? 'scale(1.05)' : 'scale(1)',
            }}
          />
          <div className="absolute inset-0 bg-brand-primary/70" />
          <div className="relative z-10 h-full flex flex-col items-center justify-center p-8 text-center">
            <div>
              <Wrench size={48} className="text-brand-secondary mx-auto mb-6" />
              <h2 className="font-playfair text-4xl md:text-5xl lg:text-6xl text-white mb-4">Metal Fabrications</h2>
              <p className="text-white/70 text-lg max-w-md mx-auto mb-8">
                Precision-engineered architectural metalwork that defines spaces
                and stands the test of time.
              </p>
              <Link href="/steel-works" className="inline-flex items-center gap-2 text-brand-secondary hover:text-brand-accent transition-colors group">
                <span className="text-sm tracking-wider uppercase">Explore Metal Works</span>
                <ArrowRight size={18} className="group-hover:translate-x-2 transition-transform" />
              </Link>
            </div>
          </div>
        </div>

        <div className="w-px bg-white/20 relative z-20" />

        <div
          className="relative cursor-pointer overflow-hidden transition-[flex] duration-500 ease-out"
          style={{ flex: activeSide === 'left' ? 1 : activeSide === 'right' ? 2 : 1 }}
          onMouseEnter={() => setActiveSide('right')}
          onMouseLeave={() => setActiveSide(null)}
        >
          <div
            className="absolute inset-0 bg-cover bg-center transition-transform duration-700"
            style={{
              backgroundImage: 'url(/images-optimized/gallery/fineart-header__w1280.webp)',
              transform: activeSide === 'right' ? 'scale(1.05)' : 'scale(1)',
            }}
          />
          <div className="absolute inset-0 bg-brand-primary/60" />
          <div className="relative z-10 h-full flex flex-col items-center justify-center p-8 text-center">
            <div>
              <Palette size={48} className="text-brand-accent mx-auto mb-6" />
              <h2 className="font-playfair text-4xl md:text-5xl lg:text-6xl text-white mb-4">Fine Arts</h2>
              <p className="text-white/70 text-lg max-w-md mx-auto mb-8">
                Timeless artistic creations that capture emotion, beauty, and the
                essence of human expression.
              </p>
              <Link href="/art-gallery" className="inline-flex items-center gap-2 text-brand-accent hover:text-brand-secondary transition-colors group">
                <span className="text-sm tracking-wider uppercase">Explore Art Gallery</span>
                <ArrowRight size={18} className="group-hover:translate-x-2 transition-transform" />
              </Link>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
