import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import App from "../App";

const mockApiGet = vi.fn();
const mockApiPost = vi.fn();

vi.mock("../services/api", async () => {
  const actual = await vi.importActual<any>("../services/api");
  return {
    ...actual,
    api: {
      get: (...args: any[]) => mockApiGet(...args),
      post: (...args: any[]) => mockApiPost(...args),
      put: vi.fn().mockResolvedValue({ data: {} }),
      delete: vi.fn().mockResolvedValue({ data: {} }),
      interceptors: {
        request: { use: vi.fn() },
        response: { use: vi.fn() },
      },
    },
  };
});

const SAMPLE_LISTINGS = [
  {
    id: 201,
    farmer_id: 10,
    farmer_name: "Ramesh Gowda",
    farmer_district: "Kolar",
    farmer_verified: true,
    crop_id: 9,
    crop_name: "Tomato",
    category_name: "Vegetables",
    variety: "Arka Rakshak",
    quantity_quintals: 30,
    available_quantity_quintals: 25,
    expected_price_per_quintal: 2250,
    quality_grade: "Grade A",
    harvest_date: "2026-12-01",
    state: "Karnataka",
    district: "Kolar",
    location_text: "Vemagal Farm Gate",
    status: "active",
    primary_image_url: "/uploads/crops/tomato.webp",
    images: [{ id: 1, image_url: "/uploads/crops/tomato.webp", is_primary: true }],
    traceability: {
      trace_code: "KS-TRACE-201-ABCD1234",
      qr_image_url: "/uploads/qr/trace_201.png",
      farmer_name: "Ramesh Gowda",
      crop_name: "Tomato",
      variety: "Arka Rakshak",
      harvest_date: "2026-12-01",
      quantity_quintals: 30,
      quality_grade: "Grade A",
      origin_location: "Vemagal Farm Gate, Kolar, Karnataka",
    },
    latest_mandi_modal_price: 2150,
    created_at: "2026-12-01T10:00:00Z",
  },
];

describe("Farmer-Buyer Marketplace UI", () => {
  beforeEach(() => {
    localStorage.clear();
    mockApiGet.mockReset();
    mockApiPost.mockReset();
    mockApiPost.mockResolvedValue({ data: { id: 501 } });
  });

  it("renders MarketplacePage with farmer listings and offer comparison tray", async () => {
    mockApiGet.mockImplementation((url: string) => {
      if (url === "/marketplace/listings") return Promise.resolve({ data: SAMPLE_LISTINGS });
      if (url === "/catalogue/categories") return Promise.resolve({ data: [] });
      return Promise.resolve({ data: [] });
    });

    window.history.pushState({}, "", "/marketplace");
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/Tomato \(Arka Rakshak\)/i)).toBeInTheDocument();
      expect(screen.getByText(/Farmer: Ramesh Gowda/i)).toBeInTheDocument();
    });

    const compareCheckbox = screen.getByLabelText(/Compare/i);
    fireEvent.click(compareCheckbox);
    expect(screen.getByText(/Compare Farmer Offers \(1\/3 selected\)/i)).toBeInTheDocument();
  });

  it("renders ListingDetailPage with QR traceability and allows Buyer to send enquiry", async () => {
    localStorage.setItem("ks_access_token", "fake-buyer-jwt");
    mockApiGet.mockImplementation((url: string) => {
      if (url === "/auth/me") {
        return Promise.resolve({
          data: {
            id: 20,
            email: "buyer@test.in",
            mobile_number: "9880011223",
            full_name: "Ananya Buyer",
            role: "buyer",
            is_active: true,
            is_verified: true,
            preferred_language: "en",
            created_at: "2026-12-01T00:00:00Z",
          },
        });
      }
      if (url === "/marketplace/listings/201") return Promise.resolve({ data: SAMPLE_LISTINGS[0] });
      return Promise.resolve({ data: [] });
    });

    window.history.pushState({}, "", "/marketplace/201");
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/KS-TRACE-201-ABCD1234/i)).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /Send Purchase Offer/i })).toBeInTheDocument();
    });

    fireEvent.change(screen.getByPlaceholderText(/Interested in purchasing/i), {
      target: { value: "Offer for 10 quintals" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Send Purchase Offer/i }));

    await waitFor(() => {
      expect(mockApiPost).toHaveBeenCalledWith(
        "/marketplace/enquiries",
        expect.objectContaining({ listing_id: 201, message: "Offer for 10 quintals" })
      );
    });
  });

  it("submits search, district, min_price, and max_price query parameters when clicking Filter", async () => {
    mockApiGet.mockImplementation((url: string) => {
      if (url === "/marketplace/listings") return Promise.resolve({ data: SAMPLE_LISTINGS });
      if (url === "/catalogue/categories") return Promise.resolve({ data: [] });
      return Promise.resolve({ data: [] });
    });

    window.history.pushState({}, "", "/marketplace");
    render(<App />);

    await waitFor(() => {
      expect(screen.getByPlaceholderText(/Search crop/i)).toBeInTheDocument();
    });

    fireEvent.change(screen.getByPlaceholderText(/Search crop/i), { target: { value: "Toordal" } });
    fireEvent.change(screen.getByLabelText(/Minimum price per quintal/i), { target: { value: "6000" } });
    fireEvent.change(screen.getByLabelText(/Maximum price per quintal/i), { target: { value: "7500" } });
    fireEvent.click(screen.getByRole("button", { name: /^Filter$/i }));

    await waitFor(() => {
      expect(mockApiGet).toHaveBeenLastCalledWith(
        "/marketplace/listings",
        expect.objectContaining({
          params: expect.objectContaining({
            search: "Toordal",
            min_price: "6000",
            max_price: "7500",
            sort_by: "newest",
          }),
        })
      );
    });
  });
});
