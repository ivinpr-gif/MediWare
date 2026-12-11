import { Circle, CircleMarker, MapContainer, Popup, TileLayer } from "react-leaflet";
import { AvailabilityListing } from "../api/client";

interface AvailabilityMapProps {
  listings: AvailabilityListing[];
  customerLat?: number;
  customerLng?: number;
  radiusKm?: number;
}

function markerColor(item: AvailabilityListing): string {
  if (item.quantity <= 0) return "#dc2626";
  if (item.verification_status === "verified") return "#059669";
  return "#d97706";
}

export function AvailabilityMap({
  listings,
  customerLat,
  customerLng,
  radiusKm,
}: AvailabilityMapProps) {
  const centerLat = customerLat ?? listings[0]?.latitude ?? 12.9716;
  const centerLng = customerLng ?? listings[0]?.longitude ?? 77.5946;

  return (
    <div className="h-80 w-full overflow-hidden rounded-xl border border-slate-200 bg-slate-100">
      <MapContainer
        center={[centerLat, centerLng]}
        zoom={12}
        scrollWheelZoom={false}
        className="h-full w-full"
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {customerLat !== undefined && customerLng !== undefined && (
          <>
            <CircleMarker
              center={[customerLat, customerLng]}
              radius={8}
              pathOptions={{ color: "#1d4ed8", fillColor: "#2563eb", fillOpacity: 0.9 }}
            >
              <Popup>Your selected location</Popup>
            </CircleMarker>
            {radiusKm !== undefined && (
              <Circle
                center={[customerLat, customerLng]}
                radius={radiusKm * 1000}
                pathOptions={{ color: "#2563eb", weight: 1, fillOpacity: 0.06 }}
              />
            )}
          </>
        )}

        {listings.map((item) => {
          const color = markerColor(item);
          return (
            <CircleMarker
              key={item.inventory_item_id}
              center={[item.latitude, item.longitude]}
              radius={9}
              pathOptions={{ color, fillColor: color, fillOpacity: 0.8 }}
            >
              <Popup>
                <div className="text-xs">
                  <div className="font-semibold">{item.pharmacy_name}</div>
                  <div>{item.locality}</div>
                  <div>
                    Stock: {item.quantity} • ₹{item.selling_price_inr.toFixed(2)}
                  </div>
                  <div className="uppercase">{item.verification_status}</div>
                </div>
              </Popup>
            </CircleMarker>
          );
        })}
      </MapContainer>
    </div>
  );
}
