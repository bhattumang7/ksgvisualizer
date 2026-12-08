// Remembers where the visitor was in the catalogue, per tab, so "All roses" can put them back there.
// Filters, sort, view and page all live in the query string; scroll position is saved alongside.

const SEARCH = "catalogue-search";
const SCROLL = "catalogue-scroll";
const RESTORE = "catalogue-restore";

// Storage can be unavailable (privacy modes); the links then just go to the unfiltered catalogue.
function write(key: string, value: string) {
  try {
    sessionStorage.setItem(key, value);
  } catch {}
}

function read(key: string): string | null {
  try {
    return sessionStorage.getItem(key);
  } catch {
    return null;
  }
}

export const saveSearch = (search: string) => write(SEARCH, search);
export const savedSearch = () => read(SEARCH) ?? "";
export const saveScroll = () => write(SCROLL, String(window.scrollY));
export const requestRestore = () => write(RESTORE, "1");

/** The scroll position to return to, once, if the visitor came back through "All roses". */
export function takeRestore(): number | null {
  if (read(RESTORE) === null) return null;
  const y = Number(read(SCROLL) ?? 0);
  try {
    sessionStorage.removeItem(RESTORE);
  } catch {}
  return y;
}
