import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { AuthProvider } from "../context/AuthContext";
import { LanguageProvider } from "../context/LanguageContext";
import { WarehousesPage } from "../pages/WarehousesPage";

const mockApiGet = vi.fn();
const mockApiPost = vi.fn();

vi.mock("react-leaflet", () => ({
  MapContainer: ({ children }: any) => <div data-testid="warehouse-map">{children}</div>,
  TileLayer: () => null,
  CircleMarker: ({ children }: any) => <div>{children}</div>,
  Popup: ({ children }: any) => <div>{children}</div>,
}));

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

const SAMPLE_WAREHOUSES = [
  {
    id: 1,
    name: "Central Warehouse, Gulbarga-I (Nehru Gunj)",
    operator_name: "Central Warehousing Corporation (CWC)",
    ownership_type: "government",
    storage_type: "cwc",
    address: "Nehru Gunj, Kalaburagi",
    district: "Kalaburagi",
    taluk: "Kalaburagi",
    state: "Karnataka",
    latitude: 17.34927,
    longitude: 76.84192,
    contact_phone: "9663818348",
    contact_email: null,
    capacity_mt: null,
    supported_commodities: "Pulses, Grains, Oilseeds",
    operating_hours: "Mon-Sat 10:00 AM - 5:00 PM",
    wdra_reg_no: "1001783",
    source_of_information: "CWC Karnataka Directory",
    last_verification_date: "2026-03-01",
    public_booking_confirmed: false,
    verification_status: "verified",
    is_active: true,
    distance_km: 2.3,
    created_at: "2026-03-01T10:00:00Z",
  },
  {
    id: 2,
    name: "KSWC Nalwar / Chittapur",
    operator_name: "KSWC",
    ownership_type: "government",
    storage_type: "kswc",
    address: "Chittapur Taluk, Kalaburagi District",
    district: "Kalaburagi",
    taluk: "Chittapur",
    state: "Karnataka",
    latitude: 17.10058,
    longitude: 77.04759,
    contact_phone: null,
    contact_email: null,
    capacity_mt: 6500,
    supported_commodities: "Toor Dal, Soybean, Grains",
    operating_hours: null,
    wdra_reg_no: null,
    source_of_information: "KSWC Annual Report",
    last_verification_date: "2026-03-01",
    public_booking_confirmed: false,
    verification_status: "verified",
    is_active: true,
    distance_km: 34.1,
    created_at: "2026-03-01T10:00:00Z",
  },
];

describe("Nearby Godowns & Agricultural Storage Page", () => {
  beforeEach(() => {
    localStorage.clear();
    mockApiGet.mockReset();
    mockApiPost.mockReset();
  });

  it("renders Kalaburagi CWC/KSWC godowns honestly including Verification pending and allows farmer enquiry submission", async () => {
    localStorage.setItem("ks_access_token", "fake-token");

    mockApiGet.mockImplementation((url: string) => {
      if (url === "/auth/me") {
        return Promise.resolve({
          data: { id: 9, role: "farmer", full_name: "Kalaburagi Farmer", email: "f@k.in" },
        });
      }
      if (url === "/warehouses/") {
        return Promise.resolve({ data: SAMPLE_WAREHOUSES });
      }
      if (url === "/warehouses/enquiries") {
        return Promise.resolve({ data: [] });
      }
      return Promise.resolve({ data: [] });
    });

    mockApiPost.mockResolvedValueOnce({
      data: {
        id: 55,
        warehouse_id: 2,
        warehouse_name: "KSWC Nalwar / Chittapur",
        requester_id: 9,
        requester_name: "Kalaburagi Farmer",
        commodity_name: "Toor Dal",
        quantity_mt: 8,
        expected_storage_days: 45,
        preferred_start_date: "2026-12-20",
        purpose: "booking_request",
        message: "Need storage space",
        status: "pending_operator_confirmation",
        operator_notes: null,
        created_at: "2026-12-03T10:00:00Z",
      },
    });

    render(
      <LanguageProvider>
        <AuthProvider>
          <MemoryRouter initialEntries={["/warehouses"]}>
            <Routes>
              <Route path="/warehouses" element={<WarehousesPage />} />
            </Routes>
          </MemoryRouter>
        </AuthProvider>
      </LanguageProvider>
    );

    const gulbargaMatches = await screen.findAllByText(/Central Warehouse, Gulbarga-I/i);
    expect(gulbargaMatches.length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText(/KSWC Nalwar \/ Chittapur/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText(/Not published in directory/i)).toBeInTheDocument();
    expect(screen.getAllByText(/6,500 MT/i).length).toBeGreaterThanOrEqual(1);

    const enquiryBtns = screen.getAllByRole("button", { name: /Storage Enquiry/i });
    fireEvent.click(enquiryBtns[1]);

    const msgArea = await screen.findByPlaceholderText(/Specify bag count/i);
    fireEvent.change(msgArea, { target: { value: "Need dry storage for 8 MT Toor Dal." } });
    fireEvent.click(screen.getByRole("button", { name: /Submit Request/i }));

    await waitFor(() => {
      expect(mockApiPost).toHaveBeenCalledWith(
        "/warehouses/2/enquiries",
        expect.objectContaining({ purpose: "enquiry", message: "Need dry storage for 8 MT Toor Dal." })
      );
    });
  });
});
