'use client';

import { motion } from 'framer-motion';

export function AboutHero() {
  return (
    <section className="relative min-h-[70vh] bg-brand-primary flex items-center justify-center overflow-hidden">
      <div className="absolute inset-0">
        <img
          src="/images-optimized/steel/projects/Card-lounge-080 t2 bangalore airport/hotel-buffet-counter__w960.webp"
          srcSet="/images-optimized/steel/projects/Card-lounge-080 t2 bangalore airport/hotel-buffet-counter__w1280.webp 1280w, /images-optimized/steel/projects/Card-lounge-080 t2 bangalore airport/hotel-buffet-counter__w1600.webp 1600w, /images-optimized/steel/projects/Card-lounge-080 t2 bangalore airport/hotel-buffet-counter__w480.webp 480w, /images-optimized/steel/projects/Card-lounge-080 t2 bangalore airport/hotel-buffet-counter__w640.webp 640w, /images-optimized/steel/projects/Card-lounge-080 t2 bangalore airport/hotel-buffet-counter__w960.webp 960w"
          sizes="100vw"
          alt="Hero background"
          className="absolute inset-0 w-full h-full object-cover opacity-50 grayscale"
          fetchPriority="high"
          decoding="async"
        />
        <div className="absolute inset-0 bg-brand-primary/80" />
      </div>

      <div className="relative z-10 text-center px-4 max-w-4xl mx-auto">
        <motion.p
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="text-brand-secondary text-sm tracking-[0.3em] uppercase mb-6"
        >
          Our Story
        </motion.p>
        <motion.h1
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, delay: 0.2 }}
          className="font-playfair text-5xl md:text-6xl lg:text-7xl text-white mb-6"
        >
          Where Engineering
          <span className="block text-gradient">Meets Art</span>
        </motion.h1>
        <motion.p
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.4 }}
          className="text-white/70 text-lg md:text-xl max-w-2xl mx-auto leading-relaxed"
        >
          A decade of crafting extraordinary experiences through metal
          mastery and artistic vision.
        </motion.p>
      </div>
    </section>
  );
}
