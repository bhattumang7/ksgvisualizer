import "server-only";
import fs from "node:fs";
import path from "node:path";
import { hmfKey, isValidHmfId } from "./hmf";
import { isHmfVerified, type CatalogueRose } from "./catalogue";
import { withBasePath } from "./base-path";

export interface StoredPhoto {
  /** Public URL of the snapshot image. */
  src: string;
  width: number;
  height: number;
  pageUrl: string;
  credit: string | null;
  creditUrl: string | null;
}

/** Photos saved by scripts/fetch-photos.ts, or null when this rose hasn't been snapshotted yet. */
export function loadStoredPhotos(hmfId: string): StoredPhoto[] | null {
  if (!isValidHmfId(hmfId)) return null;
  const dir = path.join(/* turbopackIgnore: true */ process.cwd(), "public", "photos", hmfId);
  try {
    const m = JSON.parse(fs.readFileSync(path.join(dir, "index.json"), "utf8"));
    return m.photos.map((p: Omit<StoredPhoto, "src"> & { file: string }) => ({
      src: withBasePath(`/photos/${hmfId}/${p.file}`),
      width: p.width,
      height: p.height,
      pageUrl: p.pageUrl,
      credit: p.credit,
      creditUrl: p.creditUrl,
    }));
  } catch {
    return null;
  }
}

export interface SourcedPhotos {
  source: string;
  sourceUrl: string;
  photos: StoredPhoto[];
}

/** Hand-added photos from somewhere other than HelpMeFind, in public/photos/own/<roseId>/, or null. */
export function loadSourcedPhotos(roseId: string): SourcedPhotos | null {
  if (!/^[a-z0-9-]+$/.test(roseId)) return null;
  const dir = path.join(/* turbopackIgnore: true */ process.cwd(), "public", "photos", "own", roseId);
  try {
    const m = JSON.parse(fs.readFileSync(path.join(dir, "index.json"), "utf8"));
    return {
      source: m.source,
      sourceUrl: m.sourceUrl,
      photos: m.photos.map(({ file, ...p }: Omit<StoredPhoto, "src"> & { file: string }) => ({ ...p, src: withBasePath(`/photos/own/${roseId}/${file}`) })),
    };
  } catch {
    return null;
  }
}

/** Attaches the stored photos (without credit-page URLs we don't need) to each rose for listing cards. */
export function withCardPhotos(roses: CatalogueRose[]): CatalogueRose[] {
  return roses.map((r) => {
    // Same rule as the rose page: an unconfirmed (fuzzy) match could be a different rose, so no photos.
    const key = isHmfVerified(r.hmf) ? hmfKey(r.hmf) : null;
    const hmf = key ? loadStoredPhotos(key) : null;
    const own = hmf?.length ? null : loadSourcedPhotos(r.id);
    const stored = hmf?.length ? hmf : own?.photos;
    if (!stored?.length) return r;
    return { ...r, photos: stored.map(({ src, width, height, pageUrl, credit }) => ({ src, width, height, pageUrl, credit, ...(own && { source: own.source }) })) };
  });
}
