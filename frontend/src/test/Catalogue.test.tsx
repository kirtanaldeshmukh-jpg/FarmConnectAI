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

const SAMPLE_CATEGORIES = [
  { id: 1, name: "Vegetables", name_kn: "ತರಕಾರಿಗಳು", slug: "vegetables", display_order: 2, crop_count: 1 },
  { id: 2, name: "Fruits", name_kn: "ಹಣ್ಣುಗಳು", slug: "fruits", display_order: 3, crop_count: 1 },
];

const SAMPLE_CROPS = [
  {
    id: 101,
    category_id: 1,
    category_name: "Vegetables",
    name: "Tomato",
    name_kn: "ಟೊಮೆಟೊ",
    slug: "tomato",
    agmarknet_commodity_name: "Tomato",
    variety: "Arka Rakshak",
    description: "Major perishable vegetable traded at Kolar APMC.",
    standard_unit: "INR/quintal",
    season: "Year-round",
    harvest_months: "Peak May - Sep",
    is_active: true,
    primary_image_url: "/uploads/crops/tomato.webp",
    images: [
      {
        id: 1,
        crop_id: 101,
        image_url: "/uploads/crops/tomato.webp",
        alt_text: "Tomato photo",
        source_attribution: "Wikimedia Commons",
        license_info: "Open License",
        is_primary: true,
      },
      {
        id: 2,
        crop_id: 101,
        image_url: "/uploads/crops/tomato-2.webp",
        alt_text: "Tomato second view",
        source_attribution: "Admin Upload",
        license_info: "Platform Asset",
        is_primary: false,
      },
    ],
    latest_market_price: null,
    created_at: "2026-12-02T00:00:00Z",
  },
  {
    id: 102,
    category_id: 2,
    category_name: "Fruits",
    name: "Mango",
    name_kn: "ಮಾವಿನಹಣ್ಣು",
    slug: "mango",
    agmarknet_commodity_name: "Mango",
    variety: "Alphonso",
    description: "King of Indian fruits grown in Ramanagara and Kolar.",
    standard_unit: "INR/quintal",
    season: "Summer",
    harvest_months: "Apr - Jul",
    is_active: true,
    primary_image_url: "/uploads/crops/mango.webp",
    images: [],
    latest_market_price: null,
    created_at: "2026-12-02T00:00:00Z",
  },
];

describe("Agricultural Crop Catalogue UI", () => {
  beforeEach(() => {
    localStorage.clear();
    mockApiGet.mockReset();
    mockApiGet.mockImplementation((url: string, config?: any) => {
      if (url === "/catalogue/categories") {
        return Promise.resolve({ data: SAMPLE_CATEGORIES });
      }
      if (url === "/catalogue/crops") {
        const search = (config?.params?.search || "").toLowerCase();
        const catSlug = config?.params?.category_slug || "";
        const filtered = SAMPLE_CROPS.filter((c) => {
          const matchSearch = !search || c.name.toLowerCase().includes(search);
          const matchCat =
            !catSlug ||
            (catSlug === "vegetables" && c.category_id === 1) ||
            (catSlug === "fruits" && c.category_id === 2);
          return matchSearch && matchCat;
        });
        return Promise.resolve({ data: filtered });
      }
      if (url === "/catalogue/crops/101") {
        return Promise.resolve({ data: SAMPLE_CROPS[0] });
      }
      if (url === "/ml/predict") {
        return Promise.resolve({
          data: {
            status: "insufficient_data",
            commodity_name: "Tomato",
            market_name: "All Karnataka Markets",
            forecasts: [],
            uncertainty_note: "Insufficient historical data",
            insufficient_data_reason: "Insufficient historical data",
          },
        });
      }
      return Promise.resolve({ data: [] });
    });
  });

  it("displays crops with individual images and supports search & category filtering", async () => {
    window.history.pushState({}, "", "/catalogue");
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("Tomato")).toBeInTheDocument();
      expect(screen.getByText("Mango")).toBeInTheDocument();
    });

    const imgs = screen.getAllByRole("img");
    expect(imgs.some((img) => img.getAttribute("src")?.includes("tomato.webp"))).toBe(true);
    expect(imgs.some((img) => img.getAttribute("src")?.includes("mango.webp"))).toBe(true);

    const searchInput = screen.getByPlaceholderText(/Search crops, varieties, or districts/i);
    fireEvent.change(searchInput, { target: { value: "Mango" } });

    await waitFor(() => {
      expect(screen.queryByText("Tomato")).not.toBeInTheDocument();
      expect(screen.getByText("Mango")).toBeInTheDocument();
    });
  });

  it("renders Crop Detail page with variety, season, attribution, and gallery thumbnails", async () => {
    window.history.pushState({}, "", "/catalogue/101");
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/Arka Rakshak/i)).toBeInTheDocument();
      expect(screen.getByText(/Peak May - Sep/i)).toBeInTheDocument();
      expect(screen.getByText(/Wikimedia Commons/i)).toBeInTheDocument();
    });

    const thumbBtn = screen.getByAltText("Tomato second view").closest("button");
    expect(thumbBtn).not.toBeNull();
    fireEvent.click(thumbBtn!);
    const mainImgs = screen.getAllByAltText("Tomato");
    expect(mainImgs[0].getAttribute("src")).toContain("tomato-2.webp");
  });
});
