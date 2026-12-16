'use client';

import { useEffect, useState } from 'react';
import { GoogleAnalytics } from '@next/third-parties/google';

const GA_ID = 'G-JNTECK00HN';
const ALLOWED_HOSTS = new Set(['aakritiatelier.in', 'www.aakritiatelier.in']);

export function AnalyticsGate() {
  const [enabled, setEnabled] = useState(false);

  useEffect(() => {
    const host = window.location.hostname.toLowerCase();
    if (host === 'localhost' || host === '127.0.0.1') return;
    if (!ALLOWED_HOSTS.has(host)) return;
    // avoid duplicate GA init in client navigations
    const w = window as any;
    if (w.__aa_ga_loaded) return;
    w.__aa_ga_loaded = true;
    setEnabled(true);
  }, []);

  if (!enabled) return null;
  return <GoogleAnalytics gaId={GA_ID} />;
}
