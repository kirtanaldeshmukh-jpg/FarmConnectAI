import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import App from "../App";

const mockApiGet = vi.fn();

vi.mock("../services/api", async () => {
  const actual = await vi.importActual<any>("../services/api");
  return {
    ...actual,
    api: {
      get: (...args: any[]) => mockApiGet(...args),
      post: vi.fn().mockResolvedValue({ data: {} }),
      put: vi.fn().mockResolvedValue({ data: {} }),
      delete: vi.fn().mockResolvedValue({ data: {} }),
      interceptors: {
        request: { use: vi.fn() },
        response: { use: vi.fn() },
      },
    },
  };
});

describe("KrishiSetu Phase 1 & Phase 2 Auth, RBAC & Dashboards", () => {
  beforeEach(() => {
    localStorage.clear();
    mockApiGet.mockReset();
    mockApiGet.mockImplementation((url: string) => {
      if (url === "/admin/stats") {
        return Promise.resolve({
          data: {
            total_farmers: 2,
            total_buyers: 1,
            active_listings: 4,
            total_order_volume_inr: 0,
            total_crops: 73,
            total_market_prices: 0,
            active_ml_models: 0,
            latest_sync_status: "never_run",
          },
        });
      }
      if (url === "/admin/reports") {
        return Promise.resolve({ data: { crops_by_category: [], orders_by_status: [] } });
      }
      return Promise.resolve({ data: [] });
    });
  });

  it("renders the landing page branding and farmer/buyer entry points", () => {
    window.history.pushState({}, "", "/");
    render(<App />);
    expect(screen.getAllByText(/KrishiSetu Karnataka/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/I am a Farmer/i)).toBeInTheDocument();
    expect(screen.getByText(/I am a Buyer/i)).toBeInTheDocument();
  });

  it("toggles language between English and Kannada", () => {
    window.history.pushState({}, "", "/");
    render(<App />);
    const langBtn = screen.getByTitle(/Switch Language/i);
    fireEvent.click(langBtn);
    expect(screen.getAllByText(/ಕೃಷಿಸೇತು ಕರ್ನಾಟಕ/i).length).toBeGreaterThan(0);
    fireEvent.click(langBtn);
    expect(screen.getAllByText(/KrishiSetu Karnataka/i).length).toBeGreaterThan(0);
  });

  it("renders login page with demo quick-fill buttons", () => {
    window.history.pushState({}, "", "/login");
    render(<App />);
    expect(screen.getByText(/Sign In to KrishiSetu/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Farmer" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Buyer" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Admin" })).toBeInTheDocument();
  });

  it("renders all required farmer registration fields", () => {
    window.history.pushState({}, "", "/register/farmer");
    render(<App />);
    expect(screen.getByText(/Farmer Registration/i)).toBeInTheDocument();
    expect(screen.getByText(/Full Name \*/i)).toBeInTheDocument();
    expect(screen.getByText(/Mobile Number \*/i)).toBeInTheDocument();
    expect(screen.getByText(/Farm Size \(Acres\) \*/i)).toBeInTheDocument();
    expect(screen.getByText(/Preferred Language \*/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Register as Farmer/i })).toBeInTheDocument();
  });

  it("renders all required buyer registration fields and buyer types", () => {
    window.history.pushState({}, "", "/register/buyer");
    render(<App />);
    expect(screen.getByText(/Buyer Registration/i)).toBeInTheDocument();
    expect(screen.getByText(/Business \/ Firm Name \*/i)).toBeInTheDocument();
    expect(screen.getByText(/Buyer Type \*/i)).toBeInTheDocument();
    expect(screen.getByRole("option", { name: "Wholesaler" })).toBeInTheDocument();
    expect(screen.getByRole("option", { name: "Food Processor" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Register as Buyer/i })).toBeInTheDocument();
  });

  it("redirects unauthenticated user from protected dashboard to login", async () => {
    window.history.pushState({}, "", "/dashboard/admin");
    render(<App />);
    await waitFor(() => {
      expect(screen.getByText(/Sign In to KrishiSetu/i)).toBeInTheDocument();
    });
  });

  it("enforces RBAC: redirects farmer away from admin dashboard to farmer dashboard", async () => {
    localStorage.setItem("ks_access_token", "fake-farmer-jwt");
    mockApiGet.mockImplementation((url: string) => {
      if (url === "/auth/me") {
        return Promise.resolve({
          data: {
            id: 10,
            email: "ramesh@farm.in",
            mobile_number: "9845011122",
            full_name: "Ramesh Gowda",
            role: "farmer",
            is_active: true,
            is_verified: true,
            preferred_language: "en",
            created_at: "2026-12-02T00:00:00Z",
            farmer_profile: {
              id: 1,
              state: "Karnataka",
              district: "Kolar",
              village: "Vemagal",
              farm_location: "Kolar Road",
              latitude: 13.18,
              longitude: 78.02,
              farm_size_acres: 4.5,
              primary_crops: "Tomato",
              verification_status: "verified",
            },
          },
        });
      }
      return Promise.resolve({ data: [] });
    });

    window.history.pushState({}, "", "/dashboard/admin");
    render(<App />);
    await waitFor(() => {
      expect(screen.getByText(/Farmer Workspace/i)).toBeInTheDocument();
      expect(screen.getByText(/Welcome, Ramesh Gowda/i)).toBeInTheDocument();
    });
  });

  it("renders Buyer Dashboard with Business Profile tab when authenticated as buyer", async () => {
    localStorage.setItem("ks_access_token", "fake-buyer-jwt");
    mockApiGet.mockImplementation((url: string) => {
      if (url === "/auth/me") {
        return Promise.resolve({
          data: {
            id: 11,
            email: "ananya@buyer.in",
            mobile_number: "9880055566",
            full_name: "Ananya Traders",
            role: "buyer",
            is_active: true,
            is_verified: true,
            preferred_language: "en",
            created_at: "2026-12-02T00:00:00Z",
            buyer_profile: {
              id: 1,
              business_name: "Ananya Agro Wholesalers",
              business_location: "Yeshwanthpur APMC",
              state: "Karnataka",
              district: "Bengaluru Urban",
              latitude: null,
              longitude: null,
              buyer_type: "wholesaler",
              gst_or_license_no: null,
              verification_status: "verified",
            },
          },
        });
      }
      return Promise.resolve({ data: [] });
    });

    window.history.pushState({}, "", "/dashboard/buyer");
    render(<App />);
    await waitFor(() => {
      expect(screen.getByText(/Buyer Workspace/i)).toBeInTheDocument();
      expect(screen.getByRole("button", { name: "Business Profile" })).toBeInTheDocument();
    });
  });

  it("renders Admin Dashboard when authenticated as admin", async () => {
    localStorage.setItem("ks_access_token", "fake-admin-jwt");
    mockApiGet.mockImplementation((url: string) => {
      if (url === "/auth/me") {
        return Promise.resolve({
          data: {
            id: 1,
            email: "admin@krishisetu.in",
            mobile_number: "9000000001",
            full_name: "Platform Admin",
            role: "admin",
            is_active: true,
            is_verified: true,
            preferred_language: "en",
            created_at: "2026-12-02T00:00:00Z",
          },
        });
      }
      if (url === "/admin/stats") {
        return Promise.resolve({
          data: {
            total_farmers: 2,
            total_buyers: 1,
            active_listings: 4,
            total_order_volume_inr: 0,
            total_crops: 73,
            total_market_prices: 0,
            active_ml_models: 0,
            latest_sync_status: "never_run",
          },
        });
      }
      if (url === "/admin/reports") {
        return Promise.resolve({ data: { crops_by_category: [], orders_by_status: [] } });
      }
      return Promise.resolve({ data: [] });
    });

    window.history.pushState({}, "", "/dashboard/admin");
    render(<App />);
    await waitFor(() => {
      expect(screen.getByText(/Admin Control Panel/i)).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /Users & Verification/i })).toBeInTheDocument();
    });
  });
});
