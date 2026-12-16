'use client';

interface CopyrightWatermarkProps {
  className?: string;
}

/**
 * Deterministic copyright watermark (Phase 3 owner-approved spec).
 * - Text: ? Aakriti Atelier
 * - Opacity: 27% (0.27)
 * - Rotation: -31 degrees (CSS visual convention; rises bottom-left to top-right)
 * - Scale: 55% of displayed image width (unrotated design width)
 * - Color: #FFFFFF
 * - Position: centered
 * - Background: transparent
 */
export function CopyrightWatermark({ className = '' }: CopyrightWatermarkProps) {
  return (
    <div
      className={`absolute inset-0 z-10 flex items-center justify-center pointer-events-none select-none ${className}`}
      aria-hidden="true"
    >
      <div
        className="flex items-center justify-center"
        style={{
          width: '55%',
          maxWidth: '92%',
          maxHeight: '92%',
          transform: 'rotate(-31deg)',
          opacity: 0.27,
        }}
      >
        <svg
          viewBox="0 0 1000 140"
          width="100%"
          xmlns="http://www.w3.org/2000/svg"
          role="presentation"
          focusable="false"
          style={{ display: 'block', overflow: 'visible' }}
        >
          <text
            x="50%"
            y="50%"
            dominantBaseline="middle"
            textAnchor="middle"
            fill="#FFFFFF"
            fontFamily="'Segoe UI', Arial, Helvetica, sans-serif"
            fontSize="112"
            fontWeight="400"
            letterSpacing="2"
          >
            ? Aakriti Atelier
          </text>
        </svg>
      </div>
    </div>
  );
}

CopyrightWatermark.displayName = 'CopyrightWatermark';
