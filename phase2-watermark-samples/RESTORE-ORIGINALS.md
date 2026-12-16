# Phase 3 Original Image Restoration

Backup root: D:\Client Project\AAKRITI ATELIER\AAKRITI-ORIGINALS-BACKUP-2026-12-15
Backup images: D:\Client Project\AAKRITI ATELIER\AAKRITI-ORIGINALS-BACKUP-2026-12-15\public-images-originals
Created: 2026-12-15 (local)
Total files: 203
All SHA256 verified: True

## Restore
1. Copy contents of `D:\Client Project\AAKRITI ATELIER\AAKRITI-ORIGINALS-BACKUP-2026-12-15\public-images-originals` back to `<repo>/public/images/` preserving folder structure.
   PowerShell example:
   Copy-Item -Path "D:\Client Project\AAKRITI ATELIER\AAKRITI-ORIGINALS-BACKUP-2026-12-15\public-images-originals\*" -Destination "<repo>\public\images" -Recurse -Force
2. If protected originals were relocated out of public, restore them from this backup to their original `public/images/...` paths.
3. Verify by comparing SHA256 hashes against `phase2-watermark-samples/phase3-backup-manifest.json`.
4. Rebuild static export: `npx next build`.

## Notes
- This archive is outside the repository and must not be deployed.
- Originals were not deleted/overwritten by this backup step; this is a recoverable copy.
