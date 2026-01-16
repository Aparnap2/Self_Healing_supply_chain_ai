"use client";

import { useEffect, useState, useRef } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { api, Shipment, Lane, RiskEvent, ReroutePlan, AuditLog } from "@/lib/api";
import { KpiGrid } from "@/components/dashboard/KpiCards";
import { ApprovalQueue } from "@/components/dashboard/ApprovalQueue";
import { ShipmentDetails } from "@/components/dashboard/ShipmentDetails";
import { SupplyChainMap } from "@/components/map/SupplyChainMap";
import { ResizablePanelGroup, ResizablePanel, ResizableHandle } from "@/components/ui/resizable";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { Separator } from "@/components/ui/separator";
import { Badge } from "@/components/ui/badge";
import {
  RefreshCw,
  Search,
  AlertTriangle,
  LayoutDashboard,
  Map,
  ClipboardList,
  Activity,
  Settings,
  Truck,
  Box,
  Zap,
  ChevronDown,
  X,
} from "lucide-react";
import { toast } from "sonner";

// Navigation items
const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/dashboard/map", label: "Map View", icon: Map },
  { href: "/dashboard/shipments", label: "Shipments", icon: Truck },
  { href: "/dashboard/approvals", label: "Approvals", icon: ClipboardList },
  { href: "/dashboard/risks", label: "Risk Monitor", icon: AlertTriangle },
];

export default function DashboardPage() {
  const pathname = usePathname();
  const [shipments, setShipments] = useState<Shipment[]>([]);
  const [lanes, setLanes] = useState<Lane[]>([]);
  const [risks, setRisks] = useState<RiskEvent[]>([]);
  const [pendingPlans, setPendingPlans] = useState<ReroutePlan[]>([]);
  const [selectedShipment, setSelectedShipment] = useState<Shipment | null>(null);
  const [shipmentLanes, setShipmentLanes] = useState<Lane[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);
  const [showDetails, setShowDetails] = useState(false);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const refreshTimeoutRef = useRef<NodeJS.Timeout | null>(null);

  const fetchData = async (showToast = false) => {
    setLoading(true);
    try {
      const [shipmentsData, lanesData, risksData, pendingData] = await Promise.all([
        api.shipments.list(),
        api.lanes.list(),
        api.risks.active(),
        api.plans.pending(),
      ]);

      setShipments(shipmentsData.results || shipmentsData);
      setLanes((lanesData as any).results || lanesData);
      setRisks(risksData);
      setPendingPlans(pendingData);
      setLastUpdated(new Date());

      if (showToast) {
        toast.success("Data refreshed");
      }
    } catch (error) {
      toast.error(`Failed to load data: ${error instanceof Error ? error.message : "Unknown error"}`);
    } finally {
      setLoading(false);
    }
  };

  const fetchShipmentDetails = async (shipment: Shipment) => {
    setSelectedShipment(shipment);
    try {
      const [routeData, logsData] = await Promise.all([
        api.shipments.route(shipment.id),
        api.audit.byShipment(shipment.id),
      ]);
      setShipmentLanes(routeData);
      setAuditLogs(logsData);
    } catch (error) {
      console.error("Failed to fetch shipment details:", error);
    }
    setShowDetails(true);
  };

  const handleApprovalUpdate = () => {
    fetchData(true);
  };

  // Only fetch once on mount - no auto-refresh
  useEffect(() => {
    fetchData(false);
  }, []);

  const filteredShipments = shipments.filter((s) => {
    const matchesSearch = s.tracking_id.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesStatus = statusFilter === "all" || s.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  const stats = {
    activeRisks: risks.length,
    delayedShipments: shipments.filter((s) => s.status === "delayed").length,
    pendingApprovals: pendingPlans.length,
    activeShipments: shipments.filter((s) => s.status === "in_transit").length,
    totalShipments: shipments.length,
    totalLanes: lanes.length,
  };

  return (
    <div className="flex min-h-screen bg-background">
      {/* Sidebar */}
      <aside
        className={`${sidebarOpen ? "w-64" : "w-16"} transition-all duration-300 border-r bg-card flex flex-col`}
      >
        {/* Logo */}
        <div className="p-4 border-b">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center">
              <Activity className="h-5 w-5 text-primary-foreground" />
            </div>
            {sidebarOpen && (
              <span className="font-bold text-lg">Supply Chain</span>
            )}
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex-1 p-2 space-y-1">
          {NAV_ITEMS.map((item) => {
            const isActive = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-3 px-3 py-2 rounded-lg transition-colors ${
                  isActive
                    ? "bg-primary text-primary-foreground"
                    : "hover:bg-muted text-muted-foreground hover:text-foreground"
                }`}
              >
                <item.icon className="h-5 w-5 flex-shrink-0" />
                {sidebarOpen && <span>{item.label}</span>}
              </Link>
            );
          })}
        </nav>

        {/* Toggle & Settings */}
        <div className="p-2 border-t">
          <Button
            variant="ghost"
            size="sm"
            className="w-full justify-start"
            onClick={() => setSidebarOpen(!sidebarOpen)}
          >
            <ChevronDown
              className={`h-4 w-4 transition-transform ${sidebarOpen ? "rotate-90" : ""}`}
            />
            {sidebarOpen && <span className="ml-2">Collapse</span>}
          </Button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 flex flex-col overflow-hidden">
        {/* Header */}
        <header className="h-16 border-b bg-card px-6 flex items-center justify-between">
          <div>
            <h1 className="text-xl font-bold">Control Tower</h1>
            {lastUpdated && (
              <p className="text-xs text-muted-foreground">
                Last updated: {lastUpdated.toLocaleTimeString()}
              </p>
            )}
          </div>
          <div className="flex items-center gap-4">
            <Button onClick={() => fetchData(true)} variant="outline" size="sm">
              <RefreshCw className="h-4 w-4 mr-2" />
              Refresh
            </Button>
          </div>
        </header>

        {/* Content Area */}
        <div className="flex-1 overflow-auto p-6">
          {loading ? (
            <div className="space-y-6">
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
                {[1, 2, 3, 4].map((i) => (
                  <Skeleton key={i} className="h-32" />
                ))}
              </div>
              <Skeleton className="h-[500px]" />
            </div>
          ) : (
            <div className="space-y-6">
              {/* Global Alert */}
              {stats.activeRisks > 0 && (
                <div className="flex items-center justify-between p-4 border rounded-lg bg-orange-50 dark:bg-orange-950/20 border-orange-200 dark:border-orange-800">
                  <div className="flex items-center gap-2">
                    <AlertTriangle className="h-5 w-5 text-orange-500" />
                    <span className="font-medium">
                      {stats.activeRisks} active risk event(s) detected
                    </span>
                  </div>
                  <Button variant="outline" size="sm" asChild>
                    <Link href="/dashboard/risks">View Details</Link>
                  </Button>
                </div>
              )}

              {/* KPI Cards */}
              <KpiGrid stats={stats} />

              {/* Main Content */}
              <ResizablePanelGroup orientation="horizontal" className="min-h-[500px] border rounded-lg bg-card">
                <ResizablePanel defaultSize={65} minSize={40}>
                  <div className="p-4 space-y-4 h-full flex flex-col">
                    {/* Filters */}
                    <div className="flex items-center gap-4 flex-shrink-0">
                      <div className="relative flex-1 max-w-sm">
                        <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                        <Input
                          placeholder="Search shipments..."
                          value={searchQuery}
                          onChange={(e) => setSearchQuery(e.target.value)}
                          className="pl-9"
                        />
                      </div>
                      <Select value={statusFilter} onValueChange={setStatusFilter}>
                        <SelectTrigger className="w-[180px]">
                          <SelectValue placeholder="Filter by status" />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="all">All Statuses</SelectItem>
                          <SelectItem value="planned">Planned</SelectItem>
                          <SelectItem value="in_transit">In Transit</SelectItem>
                          <SelectItem value="delayed">Delayed</SelectItem>
                          <SelectItem value="rerouted">Rerouted</SelectItem>
                          <SelectItem value="delivered">Delivered</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>

                    {/* Map - takes remaining space */}
                    <div className="flex-1 min-h-0">
                      <SupplyChainMap
                        shipments={filteredShipments}
                        lanes={lanes}
                        risks={risks}
                        onShipmentClick={fetchShipmentDetails}
                      />
                    </div>
                  </div>
                </ResizablePanel>

                <ResizableHandle />

                <ResizablePanel defaultSize={35} minSize={25}>
                  <div className="p-4 h-full overflow-auto">
                    <ApprovalQueue
                      plans={pendingPlans}
                      onUpdate={handleApprovalUpdate}
                    />
                  </div>
                </ResizablePanel>
              </ResizablePanelGroup>
            </div>
          )}
        </div>
      </main>

      {/* Shipment Details Sheet */}
      <ShipmentDetails
        shipment={selectedShipment}
        lanes={shipmentLanes}
        auditLogs={auditLogs}
        open={showDetails}
        onOpenChange={setShowDetails}
      />
    </div>
  );
}
