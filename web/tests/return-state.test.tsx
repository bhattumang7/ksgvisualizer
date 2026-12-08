// @vitest-environment jsdom
import { render, screen } from "@testing-library/react";
import { NuqsTestingAdapter } from "nuqs/adapters/testing";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AllRosesLink } from "@/components/AllRosesLink";
import { Catalogue } from "@/components/Catalogue";
import { requestRestore, saveScroll, saveSearch, savedSearch, takeRestore } from "@/lib/return-state";
import { breeders, roses } from "./helpers";

beforeEach(() => {
  sessionStorage.clear();
  vi.restoreAllMocks();
  window.scrollTo = vi.fn();
});

const catalogue = (search: string) =>
  render(
    <NuqsTestingAdapter searchParams={search} hasMemory>
      <Catalogue roses={roses} breeders={breeders} pageSize={6} />
    </NuqsTestingAdapter>,
  );
const href = () => screen.getByRole("link", { name: /All roses/ }).getAttribute("href");

describe("returning to the catalogue", () => {
  it("links to the plain catalogue when nothing was visited", () => {
    render(<AllRosesLink />);
    expect(href()).toBe("/");
  });

  it("links back with the filters, sort, view and page last shown", () => {
    catalogue("?class=Floribunda&sort=price-desc&view=list&page=2").unmount();
    render(<AllRosesLink />);
    for (const part of ["class=Floribunda", "sort=price-desc", "view=list"]) expect(href()).toContain(part);
    expect(href()).toBe(`/${savedSearch()}`);
  });

  it("restores the scroll position once, only when asked to", () => {
    vi.spyOn(window, "scrollY", "get").mockReturnValue(420);
    saveScroll();
    expect(takeRestore()).toBeNull();
    requestRestore();
    catalogue("");
    expect(window.scrollTo).toHaveBeenCalledWith({ top: 420, behavior: "instant" });
    expect(takeRestore()).toBeNull();
  });

  it("survives unavailable storage", () => {
    for (const method of ["getItem", "setItem", "removeItem"] as const) {
      vi.spyOn(Storage.prototype, method).mockImplementation(() => {
        throw new Error("blocked");
      });
    }
    saveSearch("?page=2");
    expect(savedSearch()).toBe("");
    expect(takeRestore()).toBeNull();
  });
});
