"use client";

import Link from "next/link";
import { useSyncExternalStore } from "react";
import { requestRestore, savedSearch } from "@/lib/return-state";

const subscribe = () => () => {};

/** Back to the catalogue as the visitor left it: same filters, sort, view, page and scroll position. */
export function AllRosesLink() {
  const search = useSyncExternalStore(subscribe, savedSearch, () => "");
  return (
    <Link
      href={`/${search}`}
      scroll={false}
      onNavigate={requestRestore}
      className="text-sm text-muted hover:text-accent"
    >
      &larr; All roses
    </Link>
  );
}
