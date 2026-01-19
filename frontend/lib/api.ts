/**
 * API Client for Supply Chain Backend
 * Type-safe fetch wrapper for Django REST API
 */

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

interface FetchOptions extends RequestInit {
  params?: Record<string, string | number | boolean | undefined | null>;
}

async function fetchApi<T>(
  endpoint: string,
  options: FetchOptions = {}
): Promise<T> {
  const { params, ...fetchOptions } = options;

  // Build URL with query params
  let url = `${API_BASE}${endpoint}`;
  if (params) {
    const searchParams = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null) {
        searchParams.append(key, String(value));
      }
    });
    const query = searchParams.toString();
    if (query) url += `?${query}`;
  }

  const response = await fetch(url, {
    ...fetchOptions,
    headers: {
      "Content-Type": "application/json",
      ...fetchOptions.headers,
    },
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.detail || `API Error: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

// API Types
export interface Location {
  id: string;
  city: string;
  state: string;
  country: string;
  point: { type: string; coordinates: [number, number] };
  created_at: string;
}

export interface Lane {
  id: string;
  origin: string;
  destination: string;
  origin_details: Location;
  destination_details: Location;
  geometry: { type: string; coordinates: number[][] };
  base_transit_hours: number;
  base_cost: number;
  is_active: boolean;
  created_at: string;
}

export interface Shipment {
  id: string;
  tracking_id: string;
  carrier: string;
  current_plan: string[];
  current_position: { type: string; coordinates: [number, number] } | null;
  sla_deadline: string;
  cargo_type: string;
  status: "planned" | "in_transit" | "delayed" | "rerouted" | "delivered";
  priority: number;
  created_at: string;
}

export interface RiskEvent {
  id: string;
  external_id: string | null;
  type: string;
  severity: "low" | "medium" | "high" | "critical";
  affected_area: { type: string; coordinates: number[][][] };
  start_time: string;
  end_time: string;
  confidence: number;
  description: string;
  is_active: boolean;
  created_at: string;
}

export interface ReroutePlan {
  id: string;
  shipment: string;
  shipment_details: Shipment;
  risk_event: string | null;
  original_lanes: string[];
  new_lanes: string[];
  cost_uplift_pct: number;
  time_impact_hours: number;
  reason: string;
  status: "pending_approval" | "approved" | "rejected" | "applied" | "expired";
  decided_by: string;
  decided_at: string | null;
  created_at: string;
}

export interface AuditLog {
  id: string;
  shipment: string | null;
  reroute_plan: string | null;
  risk_event: string | null;
  action: string;
  actor: string;
  payload: Record<string, unknown>;
  message: string;
  timestamp: string;
}

export interface CarrierQuote {
  id: string;
  shipment: string;
  reroute_plan: string | null;
  carrier_name: string;
  carrier_type: "express" | "standard" | "economy" | "freight";
  quote_file_name: string;
  extracted_price: number;
  extracted_eta_days: number;
  currency: string;
  confidence_score: number;
  risk_score: number;
  status: "pending" | "selected" | "rejected" | "expired";
  is_recommended: boolean;
  received_at: string;
  expires_at: string | null;
  notes: string;
}

export interface QuoteComparison {
  quotes: CarrierQuote[];
  recommended_id: string | null;
  urgency_score: number;
}

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

// API Functions
export const api = {
  // Locations
  locations: {
    list: (params?: { city?: string; country?: string }) =>
      fetchApi<Location[]>("/locations/", { params }),
    get: (id: string) => fetchApi<Location>(`/locations/${id}/`),
  },

  // Lanes
  lanes: {
    list: (params?: { is_active?: boolean }) =>
      fetchApi<PaginatedResponse<Lane>>("/lanes/", { params }),
    get: (id: string) => fetchApi<Lane>(`/lanes/${id}/`),
  },

  // Shipments
  shipments: {
    list: (params?: { status?: string; cargo_type?: string }) =>
      fetchApi<PaginatedResponse<Shipment>>("/shipments/", { params }),
    get: (id: string) => fetchApi<Shipment>(`/shipments/${id}/`),
    delayed: () => fetchApi<Shipment[]>("/shipments/delayed/"),
    route: (id: string) => fetchApi<Lane[]>(`/shipments/${id}/route/`),
  },

  // Risk Events
  risks: {
    list: (params?: { type?: string; severity?: string; is_active?: boolean }) =>
      fetchApi<RiskEvent[]>("/risks/", { params }),
    get: (id: string) => fetchApi<RiskEvent>(`/risks/${id}/`),
    active: () => fetchApi<RiskEvent[]>("/risks/active/"),
  },

  // Reroute Plans
  plans: {
    list: (params?: { status?: string; shipment?: string }) =>
      fetchApi<PaginatedResponse<ReroutePlan>>("/plans/", { params }),
    get: (id: string) => fetchApi<ReroutePlan>(`/plans/${id}/`),
    pending: () => fetchApi<ReroutePlan[]>("/plans/pending/"),
    approve: (id: string, decision: "approved" | "rejected", decidedBy: string) =>
      fetchApi<ReroutePlan>(`/plans/${id}/approve/`, {
        method: "POST",
        body: JSON.stringify({ decision, decided_by: decidedBy }),
      }),
  },

  // Audit Logs
  audit: {
    list: (params?: { action?: string; shipment?: string }) =>
      fetchApi<AuditLog[]>("/audit-logs/", { params }),
    byShipment: (shipmentId: string) =>
      fetchApi<AuditLog[]>(`/audit-logs/by_shipment/`, {
        params: { shipment_id: shipmentId },
      }),
  },

  // Carrier Quotes
  quotes: {
    list: (params?: { status?: string; shipment?: string }) =>
      fetchApi<CarrierQuote[]>("/quotes/", { params }),
    get: (id: string) => fetchApi<CarrierQuote>(`/quotes/${id}/`),
    byShipment: (shipmentId: string) =>
      fetchApi<CarrierQuote[]>(`/quotes/by_shipment/`, {
        params: { shipment_id: shipmentId },
      }),
    comparison: (shipmentId: string) =>
      fetchApi<QuoteComparison>(`/quotes/comparison/`, {
        params: { shipment_id: shipmentId },
      }),
    select: (id: string) =>
      fetchApi<CarrierQuote>(`/quotes/${id}/select/`, {
        method: "POST",
      }),
  },
};
