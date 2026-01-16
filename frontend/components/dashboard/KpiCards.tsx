"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";

interface KpiCardProps {
  title: string;
  value: string | number;
  description?: string;
  trend?: "up" | "down" | "neutral";
  trendValue?: string;
  className?: string;
}

export function KpiCard({
  title,
  value,
  description,
  trend,
  trendValue,
  className,
}: KpiCardProps) {
  return (
    <Card className={cn("min-w-[200px]", className)}>
      <CardHeader className="pb-2">
        <CardTitle className="text-sm font-medium text-muted-foreground">
          {title}
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold">{value}</div>
        {(description || trend) && (
          <div className="flex items-center gap-1 text-xs text-muted-foreground">
            {trend && (
              <span
                className={cn(
                  "font-medium",
                  trend === "up" && "text-red-500",
                  trend === "down" && "text-green-500",
                  trend === "neutral" && "text-yellow-500"
                )}
              >
                {trend === "up" && "↑"}
                {trend === "down" && "↓"}
                {trend === "neutral" && "→"}
              </span>
            )}
            {trendValue || description}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

interface KpiGridProps {
  stats: {
    activeRisks: number;
    delayedShipments: number;
    pendingApprovals: number;
    activeShipments: number;
  };
}

export function KpiGrid({ stats }: KpiGridProps) {
  return (
    <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
      <KpiCard
        title="Active Risks"
        value={stats.activeRisks}
        description="Weather & disruptions"
        trend={stats.activeRisks > 0 ? "up" : "neutral"}
      />
      <KpiCard
        title="Delayed Shipments"
        value={stats.delayedShipments}
        description="Requires attention"
        trend={stats.delayedShipments > 5 ? "up" : "neutral"}
      />
      <KpiCard
        title="Pending Approvals"
        value={stats.pendingApprovals}
        description="Awaiting decision"
        trend={stats.pendingApprovals > 0 ? "up" : "neutral"}
      />
      <KpiCard
        title="Active Shipments"
        value={stats.activeShipments}
        description="In transit"
        trend="neutral"
      />
    </div>
  );
}
