"use client";

import { useEffect, useRef, useState } from "react";
import { Shipment, Lane, RiskEvent } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Switch } from "@/components/ui/switch";
import { Label } from "@/components/ui/label";

interface SupplyChainMapProps {
  shipments: Shipment[];
  lanes: Lane[];
  risks: RiskEvent[];
  onShipmentClick: (shipment: Shipment) => void;
}

export function SupplyChainMap({
  shipments,
  lanes,
  risks,
  onShipmentClick,
}: SupplyChainMapProps) {
  const mapRef = useRef<HTMLDivElement>(null);
  const [showWeather, setShowWeather] = useState(true);

  // Simple map visualization using canvas/SVG
  // In production, use react-leaflet with proper map tiles
  return (
    <Card className="h-full">
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <CardTitle>Network Map</CardTitle>
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2">
              <Switch
                id="weather-layer"
                checked={showWeather}
                onCheckedChange={setShowWeather}
              />
              <Label htmlFor="weather-layer" className="text-sm">
                Weather
              </Label>
            </div>
          </div>
        </div>
      </CardHeader>
      <CardContent>
        <div
          ref={mapRef}
          className="relative w-full h-[500px] bg-slate-100 dark:bg-slate-900 rounded-lg overflow-hidden"
        >
          {/* Map visualization - simplified for demo */}
          <div className="absolute inset-0 p-4">
            {/* US outline (simplified) */}
            <svg className="w-full h-full" viewBox="0 0 800 500">
              {/* Background */}
              <rect width="800" height="500" fill="#1e293b" />

              {/* Risk zones */}
              {showWeather &&
                risks
                  .filter((r) => r.is_active)
                  .map((risk) => (
                    <ellipse
                      key={risk.id}
                      cx={400 + (Math.random() - 0.5) * 200}
                      cy={200 + (Math.random() - 0.5) * 150}
                      rx={60 + Math.random() * 40}
                      ry={40 + Math.random() * 30}
                      fill={
                        risk.severity === "critical"
                          ? "#ef4444"
                          : risk.severity === "high"
                          ? "#f97316"
                          : risk.severity === "medium"
                          ? "#eab308"
                          : "#22c55e"
                      }
                      opacity={0.3}
                    />
                  ))}

              {/* Lanes */}
              {lanes.slice(0, 20).map((lane) => (
                <line
                  key={lane.id}
                  x1={100 + Math.random() * 600}
                  y1={100 + Math.random() * 300}
                  x2={100 + Math.random() * 600}
                  y2={100 + Math.random() * 300}
                  stroke="#64748b"
                  strokeWidth="2"
                  opacity="0.5"
                />
              ))}

              {/* Shipments */}
              {shipments
                .filter((s) => s.status === "in_transit")
                .slice(0, 10)
                .map((shipment, i) => (
                  <g
                    key={shipment.id}
                    onClick={() => onShipmentClick(shipment)}
                    className="cursor-pointer"
                  >
                    <circle
                      cx={150 + (i % 5) * 120 + Math.random() * 50}
                      cy={120 + Math.floor(i / 5) * 150 + Math.random() * 50}
                      r={8}
                      fill={
                        shipment.status === "delayed"
                          ? "#ef4444"
                          : shipment.status === "rerouted"
                          ? "#f97316"
                          : "#3b82f6"
                      }
                    />
                    <text
                      x={150 + (i % 5) * 120 + Math.random() * 50}
                      y={100 + Math.floor(i / 5) * 150 + Math.random() * 50}
                      fill="white"
                      fontSize="10"
                      textAnchor="middle"
                    >
                      {shipment.tracking_id.slice(-4)}
                    </text>
                  </g>
                ))}
            </svg>

            {/* Legend */}
            <div className="absolute bottom-4 left-4 bg-background/90 p-2 rounded text-xs space-y-1">
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-blue-500"></div>
                <span>In Transit</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-red-500"></div>
                <span>Delayed</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-orange-500"></div>
                <span>Rerouted</span>
              </div>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
