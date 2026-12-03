import React from "react";
import { MapContainer, Marker, Popup, TileLayer, Polyline } from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

export interface MapMarketMarker {
  id: number;
  name: string;
  district: string;
  latitude: number;
  longitude: number;
  modalPrice?: number;
  netRevenue?: number;
  distanceKm?: number;
  isRecommended?: boolean;
}

interface KarnatakaMandiMapProps {
  markets: MapMarketMarker[];
  origin?: { latitude: number; longitude: number; label?: string } | null;
  heightClass?: string;
}

const createPinIcon = (color: string, label: string) =>
  L.divIcon({
    className: "custom-mandi-pin",
    html: `<div style="background:${color};color:#fff;width:28px;height:28px;border-radius:9999px;display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:700;border:2px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,0.35);">${label}</div>`,
    iconSize: [28, 28],
    iconAnchor: [14, 14],
  });

export const KarnatakaMandiMap: React.FC<KarnatakaMandiMapProps> = ({
  markets,
  origin,
  heightClass = "h-80",
}) => {
  const validMarkets = markets.filter(
    (m) => typeof m.latitude === "number" && typeof m.longitude === "number"
  );
  const center: [number, number] = origin
    ? [origin.latitude, origin.longitude]
    : validMarkets.length > 0
    ? [validMarkets[0].latitude, validMarkets[0].longitude]
    : [13.5, 76.5];

  const recommended = validMarkets.find((m) => m.isRecommended);

  return (
    <div className={`w-full overflow-hidden rounded-xl border border-slate-200 ${heightClass}`}>
      <MapContainer center={center} zoom={7} scrollWheelZoom={false} className="h-full w-full">
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {origin && (
          <Marker
            position={[origin.latitude, origin.longitude]}
            icon={createPinIcon("#0f172a", "F")}
          >
            <Popup>
              <div className="text-xs font-semibold">{origin.label || "Farmer Origin"}</div>
              <div className="text-[11px] text-slate-600">
                {origin.latitude.toFixed(4)}, {origin.longitude.toFixed(4)}
              </div>
            </Popup>
          </Marker>
        )}

        {origin && recommended && (
          <Polyline
            positions={[
              [origin.latitude, origin.longitude],
              [recommended.latitude, recommended.longitude],
            ]}
            pathOptions={{ color: "#1f853f", weight: 3, dashArray: "6 6" }}
          />
        )}

        {validMarkets.map((m) => (
          <Marker
            key={m.id}
            position={[m.latitude, m.longitude]}
            icon={createPinIcon(m.isRecommended ? "#1f853f" : "#2563eb", m.isRecommended ? "★" : "M")}
          >
            <Popup>
              <div className="space-y-1 text-xs">
                <div className="font-bold text-slate-900">{m.name}</div>
                <div className="text-slate-600">{m.district}, Karnataka</div>
                {m.modalPrice !== undefined && (
                  <div className="font-semibold text-agri-700">
                    Modal Price: INR {m.modalPrice.toLocaleString("en-IN")}/qtl
                  </div>
                )}
                {m.distanceKm !== undefined && (
                  <div>Distance: {m.distanceKm} km</div>
                )}
                {m.netRevenue !== undefined && (
                  <div className="font-semibold text-emerald-700">
                    Est. Net Revenue: INR {m.netRevenue.toLocaleString("en-IN")}
                  </div>
                )}
              </div>
            </Popup>
          </Marker>
        ))}
      </MapContainer>
    </div>
  );
};
