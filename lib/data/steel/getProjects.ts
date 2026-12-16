import fs from 'fs';
import path from 'path';
import { SteelProject, ProjectStatus } from './steel.types';
import { ProjectImage } from '@/types';

const TITLE_MAPPING: Record<string, string> = {
  'Card-lounge-080 t2 bangalore airport': 'Card Lounge T2 Bangalore Airport',
  'Cooper chimney , Navi Mumbai': 'Cooper Chimney, Navi Mumbai',
  'Metal-Decorative-Partition': 'Metal Decorative Partition',
  'bangalore-t1-airport': 'Bangalore T1 Airport',
  'bangalore-t2-airport': 'Bangalore T2 Airport',
  'card-lounge-international-airport': 'Card Lounge International Airport',
  'kempegowda-airport': 'Kempegowda Airport',
  'prestige-Experience-center': 'Prestige Experience Center',
};

const SUBCATEGORY_MAPPING: Record<string, string> = {
  'bangalore-t1-airport': 'Architectural Metal',
  'bangalore-t2-airport': 'Architectural Metal',
  'Card-lounge-080 t2 bangalore airport': 'Architectural Metal',
  'card-lounge-international-airport': 'Decorative Panels',
  'Cooper chimney , Navi Mumbai': 'Architectural Metal',
  'kempegowda-airport': 'Decorative Panels',
  'Metal-Decorative-Partition': 'Decorative Panels',
  'prestige-Experience-center': 'Lift Cladding',
};

const FEATURED_MAPPING: Record<string, boolean> = {
  'bangalore-t2-airport': true,
  'Card-lounge-080 t2 bangalore airport': true,
  'card-lounge-international-airport': false,
  'prestige-Experience-center': false,
  'kempegowda-airport': false,
  'Metal-Decorative-Partition': true,
};

const SUPPORTED_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.webp', '.avif'];
const COVER_PRIORITIES = ['01_cover', 'cover', 'thumbnail', 'hero'];

function isSupportedImage(file: string): boolean {
  const ext = path.extname(file).toLowerCase();
  const name = path.basename(file);
  if (
    name.startsWith('.') ||
    name.toLowerCase() === 'thumbs.db' ||
    name.toLowerCase() === 'desktop.ini' ||
    name.toLowerCase() === 'ds_store'
  ) {
    return false;
  }
  return SUPPORTED_EXTENSIONS.includes(ext);
}

function findCoverImage(files: string[]): string | undefined {
  const sortedFiles = [...files].sort((a, b) =>
    a.localeCompare(b, undefined, { numeric: true, sensitivity: 'base' })
  );
  for (const priority of COVER_PRIORITIES) {
    const matched = sortedFiles.find((file) => {
      const nameWithoutExt = path.parse(file).name.toLowerCase();
      return nameWithoutExt === priority;
    });
    if (matched) return matched;
  }
  return sortedFiles[0];
}

export function formatProjectTitle(folderName: string): string {
  if (TITLE_MAPPING[folderName]) {
    return TITLE_MAPPING[folderName];
  }
  return folderName
    .replace(/[-_]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    .split(' ')
    .map((word) => {
      const upperWords = ['t1','t2','t3','vip','hvac','ss','cnc','mdf','acp','pvd','304','316'];
      if (upperWords.includes(word.toLowerCase())) return word.toUpperCase();
      return word.charAt(0).toUpperCase() + word.slice(1);
    })
    .join(' ');
}

type SlimVariant = { u?: string; url?: string; w?: number; width?: number };
type ManifestItem = { original_path?: string; p?: string; url?: string; u?: string; thumb?: SlimVariant; t?: SlimVariant; fullscreen?: SlimVariant; f?: SlimVariant; variants?: SlimVariant[]; v?: SlimVariant[] };

type NormalizedManifestItem = { original_path:string; url:string; thumb?:{url:string}; fullscreen?:{url:string} };

function loadManifestItems(): NormalizedManifestItem[] {
  try {
    const manifestPath = path.join(process.cwd(), 'lib', 'image-manifest', 'image-manifest.json');
    if (!fs.existsSync(manifestPath)) return [];
    const raw = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
    const items = Array.isArray(raw.items) ? raw.items : [];
    return items.map((i: any): NormalizedManifestItem => ({
      original_path: String(i.original_path || i.p || ''),
      url: String(i.url || i.u || ''),
      thumb: (i.thumb || i.t) ? { url: String(i.thumb?.url || i.t?.u || '') } : undefined,
      fullscreen: (i.fullscreen || i.f) ? { url: String(i.fullscreen?.url || i.f?.u || '') } : undefined,
    }));
  } catch {
    return [];
  }
}

function getSteelProjectsFromManifest(): SteelProject[] {
  const items = loadManifestItems().filter((i) => i.original_path.startsWith('public/images/steel/projects/'));
  if (items.length === 0) return [];
  const byFolder = new Map<string, NormalizedManifestItem[]>();
  for (const item of items) {
    const rest = item.original_path.replace(/^public\/images\/steel\/projects\//, '');
    const folder = rest.split('/')[0];
    if (!folder) continue;
    if (!byFolder.has(folder)) byFolder.set(folder, []);
    byFolder.get(folder)!.push(item);
  }
  const projects: SteelProject[] = [];
  for (const [folder, folderItems] of Array.from(byFolder.entries())) {
    folderItems.sort((a,b)=>a.original_path.localeCompare(b.original_path, undefined, {numeric:true, sensitivity:'base'}));
    const fileNames = folderItems.map(i => path.basename(i.original_path));
    const coverFile = findCoverImage(fileNames) || fileNames[0];
    const coverItem = folderItems.find(i => path.basename(i.original_path) === coverFile) || folderItems[0];
    const title = formatProjectTitle(folder);
    const toImage = (it: NormalizedManifestItem): ProjectImage => {
      const full = it.fullscreen?.url || it.url;
      const thumb = it.thumb?.url || full;
      return {
        src: full,
        thumbnailSrc: thumb,
        alt: `${title} Gallery Image`,
        caption: '',
      } as ProjectImage;
    };
    const coverImg: ProjectImage = { src: (coverItem.fullscreen?.url || coverItem.url), thumbnailSrc: (coverItem.thumb?.url || coverItem.fullscreen?.url || coverItem.url), alt: `${title} Cover Image`, caption: '' } as ProjectImage;
    const gallery = folderItems.map((it) => toImage(it));
    const filtered = gallery.filter((img) => img.src !== coverImg.src);
    const finalImages = [coverImg, ...filtered];
    const subcategory = SUBCATEGORY_MAPPING[folder] || 'Architectural Metal';
    const featured = FEATURED_MAPPING[folder] || false;
    const slug = folder.replace(/[^a-zA-Z0-9]/g, '-').toLowerCase();
    projects.push({
      id: slug,
      title,
      category: 'steel' as const,
      subcategory,
      description: '',
      overview: '',
      challenge: '',
      solution: '',
      result: '',
      materials: '',
      scopeOfWork: [] as string[],
      servicesPerformed: [] as string[],
      finishType: '',
      sector: '',
      year: '',
      images: finalImages,
      featured,
      tags: ['steel'],
      status: ProjectStatus.COMPLETED,
    });
  }
  return projects;
}

export function getSteelProjects(): SteelProject[] {
  // Prefer manifest (works after protected originals are moved out of public/).
  const manifestProjects = getSteelProjectsFromManifest();
  if (manifestProjects.length > 0) return manifestProjects;

  const projectsDir = path.join(process.cwd(), 'public', 'images', 'steel', 'projects');
  if (!fs.existsSync(projectsDir)) {
    console.warn(`Steel projects directory not found: ${projectsDir}`);
    return [];
  }
  const folders = fs.readdirSync(projectsDir).filter((f) => {
    const fullPath = path.join(projectsDir, f);
    return fs.statSync(fullPath).isDirectory() && !f.startsWith('.');
  });
  const projects: SteelProject[] = folders
    .map((folder): SteelProject | null => {
      const folderPath = path.join(projectsDir, folder);
      const files = fs.readdirSync(folderPath).filter(isSupportedImage);
      if (files.length === 0) return null;
      const coverFile = findCoverImage(files) || files[0];
      const sortedGalleryFiles = [...files].sort((a, b) => a.localeCompare(b, undefined, { numeric: true, sensitivity: 'base' }));
      const title = formatProjectTitle(folder);
      const coverImg: ProjectImage = { src: `/images/steel/projects/${folder}/${coverFile}`, alt: `${title} Cover Image`, caption: '' };
      const galleryImages: ProjectImage[] = sortedGalleryFiles.map((file) => ({ src: `/images/steel/projects/${folder}/${file}`, alt: `${title} Gallery Image`, caption: '' }));
      const filteredGallery = galleryImages.filter((img) => !img.src.endsWith(`/${coverFile}`));
      const finalImages = [coverImg, ...filteredGallery];
      const subcategory = SUBCATEGORY_MAPPING[folder] || 'Architectural Metal';
      const featured = FEATURED_MAPPING[folder] || false;
      const slug = folder.replace(/[^a-zA-Z0-9]/g, '-').toLowerCase();
      return {
        id: slug, title, category: 'steel' as const, subcategory,
        description: '', overview: '', challenge: '', solution: '', result: '', materials: '',
        scopeOfWork: [] as string[], servicesPerformed: [] as string[], finishType: '', sector: '', year: '',
        images: finalImages, featured, tags: ['steel'], status: ProjectStatus.COMPLETED,
      };
    })
    .filter((p): p is SteelProject => p !== null);
  return projects;
}
