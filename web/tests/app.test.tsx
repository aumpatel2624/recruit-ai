import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { App } from "../src/App";
import { clearJsonCache } from "../src/data/fetchJson";
import { fetchBuilt } from "./support/builtData";

beforeEach(() => {
  clearJsonCache();
  window.localStorage.clear();
  vi.stubGlobal("fetch", vi.fn(fetchBuilt));
  window.scrollTo = () => {};
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function open(hash: string) {
  window.location.hash = hash;
  return render(<App />);
}

const heading = (name: string | RegExp) => screen.findByRole("heading", { level: 1, name });

describe("every screen renders from the built data", () => {
  it.each([
    ["#/inbox", "Job order inbox"],
    ["#/parser/QUE-6279", "Parser: DevOps Engineer"],
    ["#/run/COR-6885", "Agent run: Veeva Vault Developer"],
    ["#/run/BRI-7594/claude", "Agent run: Snowflake Consultant"],
    ["#/shortlist/BRI-7594", "Shortlist: Snowflake Consultant"],
    ["#/ingestion", "Ingestion"],
    ["#/ingestion/CAND-0150", "Resume CAND-0150"],
    ["#/evaluation", "Evaluation"],
    ["#/about", "About recruit-ai"],
    ["#/nowhere", "Page not found"],
  ])("%s", async (hash, title) => {
    open(hash);
    expect(await heading(title)).toBeTruthy();
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("follows a change of address", async () => {
    open("#/inbox");
    await heading("Job order inbox");
    await act(async () => {
      window.location.hash = "#/about";
      window.dispatchEvent(new HashChangeEvent("hashchange"));
    });
    expect(await heading("About recruit-ai")).toBeTruthy();
  });

  it("keeps an accept in the browser and says so", async () => {
    open("#/shortlist/BRI-7594");
    await heading("Shortlist: Snowflake Consultant");
    expect(screen.getByText(/kept only in this browser/)).toBeTruthy();
    fireEvent.click(screen.getAllByRole("button", { name: /Accept/ })[0]);
    expect(await screen.findByText(/1 accepted, 0 rejected/)).toBeTruthy();
    expect(window.localStorage.getItem("recruit-ai:decisions")).toContain("accept");
  });
});
