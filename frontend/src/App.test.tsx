import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function response(data: unknown, status = 200): Response {
  return new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json" } });
}

function renderApp() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={queryClient}><MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}><App /></MemoryRouter></QueryClientProvider>);
}

describe("OpsBridge frontend", () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it("authenticates, loads the overview and navigates to the exceptions inbox", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith("/login")) return response({ access_token: "test-token", user: { actor_id: "operator", role: "operator" } });
      if (url.endsWith("/overview")) return response({ open_exceptions: 1 });
      if (url.includes("/exceptions") && url.includes("limit=100")) return response({
        items: [
          { exception_id: "EXC-INVOICE-INV-882", type: "INVOICE_MISMATCH", severity: "medium", status: "open", summary: "INV-882 unit price mismatch", entity_refs: ["INV-882", "PO-1042"], calculation: {} },
          { exception_id: "EXC-STOCK-DOCK-204", type: "STOCK_SHORTAGE", severity: "high", status: "open", summary: "Open demand exceeds stock", entity_refs: ["DOCK-204", "SO-5001"], calculation: {} },
        ],
        total: 2,
      });
      if (url.includes("/exceptions")) return response({ items: [], total: 0 });
      return response({ items: [], total: 0 });
    });
    vi.stubGlobal("fetch", fetchMock);
    renderApp();

    fireEvent.click(screen.getByRole("button", { name: /sign in/i }));
    expect(await screen.findByRole("heading", { name: "Operations overview" })).toBeInTheDocument();
    expect(screen.getByText("1", { selector: ".metric-value" })).toBeInTheDocument();

    fireEvent.click(within(screen.getByRole("navigation", { name: "Main navigation" })).getByRole("link", { name: /exceptions/i }));
    expect(await screen.findByRole("heading", { name: "Exceptions inbox" })).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining("/exceptions?limit=100"),
      expect.objectContaining({ headers: expect.any(Headers) }),
    );
    expect(await screen.findByText("INV-882 unit price mismatch")).toBeInTheDocument();
    fireEvent.change(screen.getByRole("textbox", { name: "Search exceptions" }), { target: { value: "SO-5001" } });
    expect(screen.getByText("Open demand exceeds stock")).toBeInTheDocument();
    expect(screen.queryByText("INV-882 unit price mismatch")).not.toBeInTheDocument();
  });

  it("submits a rejection decision through the backend action endpoint", async () => {
    const pendingAction = {
      action_id: "ACT-1",
      action_type: "DRAFT_SUPPLIER_EMAIL",
      status: "pending",
      target_ref: "PO-1042",
      payload: { subject: "Follow-up for PO-1042", body: "Please confirm the revised arrival." },
      created_by: "operator",
      created_at: "2026-11-25T10:00:00Z",
    };
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.endsWith("/login")) return response({ access_token: "test-token", user: { actor_id: "operator", role: "operator" } });
      if (url.endsWith("/overview")) return response({});
      if (url.endsWith("/actions")) {
        return response({ items: [pendingAction], total: 1 });
      }
      if (url.endsWith("/actions/ACT-1/decision")) {
        expect(JSON.parse(String(init?.body))).toMatchObject({ decision: "reject" });
        return response({ ...pendingAction, status: "rejected" });
      }
      return response({ items: [], total: 0 });
    });
    vi.stubGlobal("fetch", fetchMock);
    renderApp();

    fireEvent.click(screen.getByRole("button", { name: /sign in/i }));
    await screen.findByRole("heading", { name: "Operations overview" });
    fireEvent.click(within(screen.getByRole("navigation", { name: "Main navigation" })).getByRole("link", { name: /action center/i }));
    expect(await screen.findByText("Follow-up for PO-1042")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /reject/i }));
    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        expect.stringContaining("/actions/ACT-1/decision"),
        expect.objectContaining({ method: "POST" }),
      );
    });
  });

  it("imports the synthetic dataset through the backend", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.endsWith("/login")) return response({ access_token: "test-token", user: { actor_id: "operator", role: "operator" } });
      if (url.endsWith("/overview")) return response({ open_exceptions: 0, last_refresh: null });
      if (url.includes("/exceptions")) return response({ items: [], total: 0 });
      if (url.endsWith("/ingestion/import")) {
        expect(init?.method).toBe("POST");
        return response({ status: "imported", exceptions_created: 3 });
      }
      return response({ items: [], total: 0 });
    });
    vi.stubGlobal("fetch", fetchMock);
    renderApp();

    fireEvent.click(screen.getByRole("button", { name: /sign in/i }));
    await screen.findByRole("heading", { name: "Operations overview" });
    fireEvent.click(screen.getByRole("button", { name: /import sample data/i }));

    expect(await screen.findByText(/sample dataset imported · 3 exceptions detected/i)).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining("/ingestion/import"),
      expect.objectContaining({ method: "POST" }),
    );
  });
});
