/**
 * Type definitions for the Supply Chain Dashboard
 */

import { Lane, RiskEvent, Shipment, ReroutePlan } from "./api";

export type ShipmentStatus = Shipment["status"];
export type RiskSeverity = RiskEvent["severity"];
export type PlanStatus = ReroutePlan["status"];

export interface MapLayer {
  id: string;
  name: string;
  visible: boolean;
}

export interface DashboardFilters {
  shipmentStatus: ShipmentStatus | "all";
  riskSeverity: RiskSeverity | "all";
  showWeatherLayer: boolean;
  showTrafficLayer: boolean;
}

export interface ApprovalAction {
  planId: string;
  action: "approve" | "reject";
  decidedBy: string;
}
