"use client";

import { useEffect, useRef, useState } from "react";
import { Shipment, Lane, RiskEvent } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Switch } from "@/components/ui/switch";
import { Label } from "@/components/ui/label";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";

// US City positions for realistic map visualization
const US_CITIES = {
  "New York": { x: 720, y: 140 },
  "Los Angeles": { x: 120, y: 280 },
  "Chicago": { x: 580, y: 170 },
  "Houston": { x: 480, y: 380 },
  "Phoenix": { x: 180, y: 320 },
  "Philadelphia": { x: 700, y: 160 },
  "San Antonio": { x: 440, y: 400 },
  "San Diego": { x: 130, y: 300 },
  "Dallas": { x: 450, y: 360 },
  "San Jose": { x: 100, y: 250 },
  "Austin": { x: 450, y: 390 },
  "Jacksonville": { x: 640, y: 400 },
  "Fort Worth": { x: 450, y: 355 },
  "Columbus": { x: 620, y: 190 },
  "Charlotte": { x: 680, y: 280 },
  "Seattle": { x: 120, y: 80 },
  "Denver": { x: 320, y: 260 },
  "Boston": { x: 740, y: 130 },
  "Nashville": { x: 580, y: 270 },
  "Detroit": { x: 610, y: 150 },
  "Portland": { x: 120, y: 110 },
  "Las Vegas": { x: 180, y: 300 },
  "Miami": { x: 680, y: 430 },
  "Atlanta": { x: 620, y: 330 },
  "St. Louis": { x: 530, y: 240 },
  "Baltimore": { x: 700, y: 175 },
  "Minneapolis": { x: 520, y: 120 },
  "Cleveland": { x: 630, y: 170 },
  "Salt Lake City": { x: 250, y: 240 },
  "Pittsburgh": { x: 660, y: 180 },
};

interface SupplyChainMapProps {
  shipments: Shipment[];
  lanes: Lane[];
  risks: RiskEvent[];
  onShipmentClick: (shipment: Shipment) => void;
}

interface ShipmentPosition {
  shipment: Shipment;
  x: number;
  y: number;
  targetX: number;
  targetY: number;
}

interface TooltipData {
  x: number;
  y: number;
  content: string;
}

export function SupplyChainMap({
  shipments,
  lanes,
  risks,
  onShipmentClick,
}: SupplyChainMapProps) {
  const [showWeather, setShowWeather] = useState(true);
  const [hoveredShipment, setHoveredShipment] = useState<string | null>(null);
  const [hoveredLane, setHoveredLane] = useState<string | null>(null);
  const [tooltip, setTooltip] = useState<TooltipData | null>(null);
  const [shipmentPositions, setShipmentPositions] = useState<ShipmentPosition[]>([]);
  const animationRef = useRef<number | undefined>(undefined);

  // Generate shipment positions
  useEffect(() => {
    const inTransit = shipments.filter((s) => s.status === "in_transit");
    const positions: ShipmentPosition[] = inTransit.map((shipment, i) => {
      const cityNames = Object.keys(US_CITIES);
      const origin = cityNames[Math.floor(Math.random() * cityNames.length)];
      const dest = cityNames[Math.floor(Math.random() * cityNames.length)];
      const startX = US_CITIES[origin as keyof typeof US_CITIES]?.x ?? 400;
      const startY = US_CITIES[origin as keyof typeof US_CITIES]?.y ?? 250;
      const endX = US_CITIES[dest as keyof typeof US_CITIES]?.x ?? 400;
      const endY = US_CITIES[dest as keyof typeof US_CITIES]?.y ?? 250;

      return {
        shipment,
        x: startX,
        y: startY,
        targetX: endX,
        targetY: endY,
      };
    });
    setShipmentPositions(positions);
  }, [shipments]);

  // Animation loop for moving shipments
  useEffect(() => {
    const animate = () => {
      setShipmentPositions((prev) =>
        prev.map((pos) => {
          const dx = pos.targetX - pos.x;
          const dy = pos.targetY - pos.y;
          const distance = Math.sqrt(dx * dx + dy * dy);

          if (distance < 2) {
            // Swap target to create continuous movement
            const cityNames = Object.keys(US_CITIES);
            const newDest = cityNames[Math.floor(Math.random() * cityNames.length)];
            return {
              ...pos,
              targetX: US_CITIES[newDest as keyof typeof US_CITIES]?.x ?? 400,
              targetY: US_CITIES[newDest as keyof typeof US_CITIES]?.y ?? 250,
            };
          }

          return {
            ...pos,
            x: pos.x + (dx / distance) * 0.5,
            y: pos.y + (dy / distance) * 0.5,
          };
        })
      );

      animationRef.current = requestAnimationFrame(animate);
    };

    animationRef.current = requestAnimationFrame(animate);

    return () => {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
    };
  }, []);

  const getLaneCoordinates = (lane: Lane) => {
    const originName = lane.origin_details?.city || lane.origin;
    const destName = lane.destination_details?.city || lane.destination;
    const origin = US_CITIES[originName as keyof typeof US_CITIES];
    const dest = US_CITIES[destName as keyof typeof US_CITIES];

    if (origin && dest) {
      return { x1: origin.x, y1: origin.y, x2: dest.x, y2: dest.y };
    }

    // Fallback to random positions
    return {
      x1: 100 + Math.random() * 600,
      y1: 100 + Math.random() * 300,
      x2: 100 + Math.random() * 600,
      y2: 100 + Math.random() * 300,
    };
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case "delayed":
        return "#ef4444";
      case "rerouted":
        return "#f97316";
      case "in_transit":
        return "#3b82f6";
      case "delivered":
        return "#22c55e";
      default:
        return "#8b5cf6";
    }
  };

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case "critical":
        return { fill: "#dc2626", stroke: "#7f1d1d", opacity: 0.4 };
      case "high":
        return { fill: "#ea580c", stroke: "#7c2d12", opacity: 0.35 };
      case "medium":
        return { fill: "#ca8a04", stroke: "#713f12", opacity: 0.3 };
      default:
        return { fill: "#16a34a", stroke: "#14532d", opacity: 0.25 };
    }
  };

  return (
    <Card className="h-full border-0 shadow-none bg-transparent">
      <CardHeader className="pb-2 px-0">
        <div className="flex items-center justify-between">
          <CardTitle className="text-lg font-semibold">Network Map</CardTitle>
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2">
              <Switch
                id="weather-layer"
                checked={showWeather}
                onCheckedChange={setShowWeather}
                className="scale-90"
              />
              <Label
                htmlFor="weather-layer"
                className="text-xs text-muted-foreground cursor-pointer"
              >
                Risk Zones
              </Label>
            </div>
          </div>
        </div>
      </CardHeader>
      <CardContent className="p-0">
        <TooltipProvider>
          <div className="relative w-full h-[450px] bg-slate-50 dark:bg-slate-950 rounded-xl overflow-hidden border">
            {/* Subtle grid pattern */}
            <div
              className="absolute inset-0 opacity-5"
              style={{
                backgroundImage: `linear-gradient(rgba(0,0,0,0.1) 1px, transparent 1px),
                                linear-gradient(90deg, rgba(0,0,0,0.1) 1px, transparent 1px)`,
                backgroundSize: "40px 40px",
              }}
            />

            {/* Map SVG */}
            <svg className="w-full h-full" viewBox="0 0 800 500">
              <defs>
                {/* Gradients */}
                <linearGradient id="laneGradient" x1="0%" y1="0%" x2="100%" y2="0%">
                  <stop offset="0%" stopColor="#6366f1" stopOpacity="0.1" />
                  <stop offset="50%" stopColor="#6366f1" stopOpacity="0.4" />
                  <stop offset="100%" stopColor="#6366f1" stopOpacity="0.1" />
                </linearGradient>
                <filter id="glow">
                  <feGaussianBlur stdDeviation="2" result="coloredBlur" />
                  <feMerge>
                    <feMergeNode in="coloredBlur" />
                    <feMergeNode in="SourceGraphic" />
                  </feMerge>
                </filter>
                <filter id="shadow">
                  <feDropShadow dx="0" dy="2" stdDeviation="3" floodOpacity="0.3" />
                </filter>
              </defs>

              {/* US Outline (simplified) */}
              <path
                d="M100,120 Q150,80 200,90 Q280,60 350,80 Q420,70 480,100 Q550,90 620,110 Q680,100 720,130 Q760,160 750,220 Q740,280 700,320 Q650,370 600,400 Q520,450 450,460 Q380,470 320,450 Q250,440 200,400 Q150,350 130,300 Q110,250 120,200 Q110,160 100,120 Z"
                fill="#e2e8f0"
                stroke="#94a3b8"
                strokeWidth="1"
                className="dark:fill-slate-800 dark:stroke-slate-700"
              />

              {/* City markers */}
              {Object.entries(US_CITIES).map(([city, pos]) => (
                <g key={city}>
                  <circle
                    cx={pos.x}
                    cy={pos.y}
                    r={3}
                    fill="#64748b"
                    className="dark:fill-slate-400"
                  />
                  <text
                    x={pos.x}
                    y={pos.y + 15}
                    fill="#64748b"
                    fontSize={9}
                    textAnchor="middle"
                    className="dark:fill-slate-400"
                  >
                    {city.length > 8 ? city.slice(0, 7) + "." : city}
                  </text>
                </g>
              ))}

              {/* Risk zones */}
              {showWeather &&
                risks
                  .filter((r) => r.is_active)
                  .map((risk, i) => {
                    const cityNames = Object.keys(US_CITIES);
                    const centerCity = cityNames[i % cityNames.length];
                    const center = US_CITIES[centerCity as keyof typeof US_CITIES];
                    const severityStyle = getSeverityColor(risk.severity);

                    return (
                      <ellipse
                        key={risk.id}
                        cx={center.x + (Math.random() - 0.5) * 60}
                        cy={center.y + (Math.random() - 0.5) * 60}
                        rx={risk.severity === "critical" ? 70 : 50 + Math.random() * 30}
                        ry={risk.severity === "critical" ? 50 : 35 + Math.random() * 20}
                        fill={severityStyle.fill}
                        stroke={severityStyle.stroke}
                        strokeWidth="1"
                        opacity={severityStyle.opacity}
                        className="animate-pulse"
                      />
                    );
                  })}

              {/* Lanes */}
              {lanes.slice(0, 25).map((lane) => {
                const coords = getLaneCoordinates(lane);
                const isHovered = hoveredLane === lane.id;
                const isActive = lane.is_active;

                return (
                  <g key={lane.id}>
                    <line
                      x1={coords.x1}
                      y1={coords.y1}
                      x2={coords.x2}
                      y2={coords.y2}
                      stroke={isActive ? (isHovered ? "#818cf8" : "#6366f1") : "#475569"}
                      strokeWidth={isHovered ? 3 : 1.5}
                      strokeDasharray={isActive ? "none" : "4,4"}
                      opacity={isActive ? (isHovered ? 0.9 : 0.5) : 0.3}
                      className="transition-all duration-200"
                      onMouseEnter={() => setHoveredLane(lane.id)}
                      onMouseLeave={() => setHoveredLane(null)}
                    />
                    {/* Animated dash for active lanes */}
                    {isActive && (
                      <line
                        x1={coords.x1}
                        y1={coords.y1}
                        x2={coords.x2}
                        y2={coords.y2}
                        stroke="#818cf8"
                        strokeWidth="1"
                        strokeDasharray="8,8"
                        opacity="0.6"
                        className="animate-pulse"
                      />
                    )}
                  </g>
                );
              })}

              {/* Animated shipments */}
              {shipmentPositions.map((pos) => (
                <g
                  key={pos.shipment.id}
                  onClick={() => onShipmentClick(pos.shipment)}
                  onMouseEnter={() => {
                    setHoveredShipment(pos.shipment.id);
                    setTooltip({
                      x: pos.x,
                      y: pos.y - 30,
                      content: `${pos.shipment.tracking_id} - ${pos.shipment.carrier}`,
                    });
                  }}
                  onMouseLeave={() => {
                    setHoveredShipment(null);
                    setTooltip(null);
                  }}
                  className="cursor-pointer"
                  style={{ transform: `translate(${pos.x}px, ${pos.y}px)` }}
                >
                  {/* Glow effect */}
                  <circle
                    r={hoveredShipment === pos.shipment.id ? 14 : 10}
                    fill={getStatusColor(pos.shipment.status)}
                    opacity="0.3"
                    className="transition-all duration-200"
                    filter="url(#glow)"
                  />
                  {/* Main circle */}
                  <circle
                    r={hoveredShipment === pos.shipment.id ? 8 : 6}
                    fill={getStatusColor(pos.shipment.status)}
                    filter="url(#shadow)"
                    className="transition-all duration-200"
                  />
                  {/* Inner dot */}
                  <circle r={3} fill="white" opacity="0.9" />
                  {/* Tracking ID label on hover */}
                  {hoveredShipment === pos.shipment.id && (
                    <g>
                      <rect
                        x={-30}
                        y={-35}
                        width={60}
                        height={18}
                        rx={4}
                        fill="background"
                        stroke="border"
                        strokeWidth={1}
                      />
                      <text
                        y={-23}
                        fill="foreground"
                        fontSize={9}
                        textAnchor="middle"
                        fontWeight={500}
                      >
                        {pos.shipment.tracking_id}
                      </text>
                    </g>
                  )}
                </g>
              ))}
            </svg>

            {/* Risk legend */}
            {risks.filter((r) => r.is_active).length > 0 && (
              <div className="absolute top-4 right-4 bg-background/95 p-2 rounded-lg border shadow-sm">
                <p className="text-xs font-medium mb-1">Active Risks</p>
                <div className="space-y-1">
                  {["critical", "high", "medium", "low"].map((sev) => {
                    const count = risks.filter(
                      (r) => r.is_active && r.severity === sev
                    ).length;
                    if (count === 0) return null;
                    const color = getSeverityColor(sev);

                    return (
                      <div key={sev} className="flex items-center gap-2">
                        <div
                          className="w-3 h-3 rounded-full"
                          style={{ backgroundColor: color.fill }}
                        />
                        <span className="text-xs capitalize">{sev}</span>
                        <Badge variant="secondary" className="text-[10px] px-1">
                          {count}
                        </Badge>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {/* Status legend */}
            <div className="absolute bottom-4 left-4 bg-background/95 p-2 rounded-lg border shadow-sm">
              <p className="text-xs font-medium mb-1">Shipments</p>
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <div className="w-3 h-3 rounded-full bg-blue-500" />
                  <span className="text-xs">In Transit</span>
                  <Badge variant="secondary" className="text-[10px] px-1">
                    {shipments.filter((s) => s.status === "in_transit").length}
                  </Badge>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-3 h-3 rounded-full bg-red-500" />
                  <span className="text-xs">Delayed</span>
                  <Badge variant="secondary" className="text-[10px] px-1">
                    {shipments.filter((s) => s.status === "delayed").length}
                  </Badge>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-3 h-3 rounded-full bg-orange-500" />
                  <span className="text-xs">Rerouted</span>
                  <Badge variant="secondary" className="text-[10px] px-1">
                    {shipments.filter((s) => s.status === "rerouted").length}
                  </Badge>
                </div>
              </div>
            </div>

            {/* Live indicator */}
            <div className="absolute top-4 left-4 flex items-center gap-2">
              <div className="flex items-center gap-1.5 bg-background/95 px-2 py-1 rounded-full border shadow-sm">
                <div className="w-2 h-2 rounded-full bg-green-500 animate-pulse" />
                <span className="text-xs font-medium">Live</span>
              </div>
            </div>
          </div>
        </TooltipProvider>
      </CardContent>
    </Card>
  );
}
