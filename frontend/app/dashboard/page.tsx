"use client";

import { useEffect, useState } from "react";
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
import { RefreshCw, Search, AlertTriangle } from "lucide-react";
import { toast } from "sonner";

export default function DashboardPage() {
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

  const fetchData = async () => {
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

      toast.success("Dashboard refreshed");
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
    fetchData();
  };

  useEffect(() => {
    fetchData();
    // Set up auto-refresh every 30 seconds
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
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
  };

  if (loading) {
    return (
      <div className="container mx-auto py-6 space-y-6">
        <div className="flex items-center justify-between">
          <h1 className="text-3xl font-bold">Supply Chain Control Tower</h1>
        </div>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-32" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto py-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold">Supply Chain Control Tower</h1>
        <Button onClick={fetchData} variant="outline" size="sm">
          <RefreshCw className="h-4 w-4 mr-2" />
          Refresh
        </Button>
      </div>

      {/* Global Alert */}
      {stats.activeRisks > 0 && (
        <div className="flex items-center gap-2 p-4 border rounded-lg bg-orange-50 dark:bg-orange-950/20 border-orange-200 dark:border-orange-800">
          <AlertTriangle className="h-5 w-5 text-orange-500" />
          <span className="font-medium">
            {stats.activeRisks} active risk event(s) detected
          </span>
          <span className="text-muted-foreground">
            - Monitor conditions and approve reroutes as needed
          </span>
        </div>
      )}

      {/* KPI Cards */}
      <KpiGrid stats={stats} />

      {/* Main Content */}
      <ResizablePanelGroup orientation="horizontal" className="min-h-[600px] border rounded-lg">
        <ResizablePanel defaultSize={65} minSize={40}>
          <div className="p-4 space-y-4">
            {/* Filters */}
            <div className="flex items-center gap-4">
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

            {/* Map */}
            <SupplyChainMap
              shipments={filteredShipments}
              lanes={lanes}
              risks={risks}
              onShipmentClick={fetchShipmentDetails}
            />
          </div>
        </ResizablePanel>

        <ResizableHandle />

        <ResizablePanel defaultSize={35} minSize={25}>
          <div className="p-4">
            <ApprovalQueue
              plans={pendingPlans}
              onUpdate={handleApprovalUpdate}
            />
          </div>
        </ResizablePanel>
      </ResizablePanelGroup>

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
