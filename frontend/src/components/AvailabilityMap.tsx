import { Circle, CircleMarker, MapContainer, Popup, TileLayer } from "react-leaflet";
import { AvailabilityListing } from "../api/client";

interface AvailabilityMapProps {
  listings: AvailabilityListing[];
  customerLat?: number;
  customerLng?: number;
  radiusKm?: number;
}

function markerColor(item: AvailabilityListing): string {
  if (item.quantity <= 0) return "#5C0F0B";
  if (item.verification_status === "verified") return "#2E7D4F";
  return "#E6B06C";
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
    <div className="h-80 w-full overflow-hidden rounded-3xl border border-surface-muted bg-surface-alt shadow-warm">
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
              pathOptions={{ color: "#8E120E", fillColor: "#B01913", fillOpacity: 0.9 }}
            >
              <Popup>Your selected location</Popup>
            </CircleMarker>
            {radiusKm !== undefined && (
              <Circle
                center={[customerLat, customerLng]}
                radius={radiusKm * 1000}
                pathOptions={{ color: "#B01913", weight: 1.5, fillOpacity: 0.06 }}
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
              pathOptions={{ color, fillColor: color, fillOpacity: 0.85 }}
            >
              <Popup>
                <div className="text-xs text-espresso">
                  <div className="font-semibold">{item.pharmacy_name}</div>
                  <div>{item.locality}</div>
                  <div className="tabular-nums">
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
