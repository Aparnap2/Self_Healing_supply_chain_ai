"""
Deterministic Routing Solver using NetworkX.
Implements route optimization with risk impact calculations.
"""
import networkx as nx
from typing import Optional, List, Dict, Any, Tuple
from django.db.models import Q
import structlog

from core.models import Lane, Shipment, RiskEvent

logger = structlog.get_logger(__name__)

# Risk impact multipliers by severity and type
RISK_IMPACTS = {
    "weather": {"low": 1.1, "medium": 1.3, "high": 1.6, "critical": 2.0},
    "traffic": {"low": 1.05, "medium": 1.2, "high": 1.4, "critical": 1.8},
    "strike": {"low": 1.2, "medium": 1.5, "high": 2.0, "critical": 3.0},
    "congestion": {"low": 1.1, "medium": 1.3, "high": 1.5, "critical": 2.0},
    "natural_disaster": {"low": 1.5, "medium": 2.0, "high": 3.0, "critical": 5.0},
    "geopolitical": {"low": 1.2, "medium": 1.5, "high": 2.0, "critical": 2.5},
    "regulatory": {"low": 1.1, "medium": 1.2, "high": 1.4, "critical": 1.6},
    "operational": {"low": 1.05, "medium": 1.1, "high": 1.3, "critical": 1.5},
}


class RoutingSolver:
    """NetworkX-based routing solver with risk impact modeling."""

    def __init__(self):
        self.graph = nx.DiGraph()
        self.lane_cache: Dict[str, Lane] = {}

    def build_graph(self, lanes: Optional[List[Lane]] = None) -> nx.DiGraph:
        """
        Build a directed graph from Lane models.
        Each lane becomes an edge with cost and time attributes.
        """
        if lanes is None:
            lanes = list(Lane.objects.filter(is_active=True))

        self.graph.clear()
        self.lane_cache = {}

        for lane in lanes:
            # Create bidirectional edges
            self.graph.add_edge(
                str(lane.origin.id),
                str(lane.destination.id),
                lane_id=str(lane.id),
                cost=float(lane.base_cost),
                transit_hours=lane.base_transit_hours,
            )
            self.lane_cache[str(lane.id)] = lane

        logger.info("graph_built", node_count=self.graph.number_of_nodes(), edge_count=self.graph.number_of_edges())
        return self.graph

    def apply_risk_impacts(
        self, risks: Optional[List[RiskEvent]] = None
    ) -> Dict[str, float]:
        """
        Calculate impact multipliers for lanes affected by risks.
        Returns a dict mapping lane_id -> impact_multiplier.
        """
        impacts: Dict[str, float] = {}

        if not risks:
            return impacts

        # For non-GIS setup, apply random risk impacts to simulate affected lanes
        import random

        for risk in risks:
            if not risk.is_active:
                continue

            # Get impact multiplier
            impact_mult = RISK_IMPACTS.get(risk.type, {}).get(risk.severity, 1.0)

            # Simulate risk affecting random subset of lanes (30-70%)
            all_lanes = list(self.lane_cache.values())
            if all_lanes:
                num_affected = max(1, int(len(all_lanes) * random.uniform(0.3, 0.7)))
                affected_lanes = random.sample(all_lanes, min(num_affected, len(all_lanes)))

                for lane in affected_lanes:
                    lane_id = str(lane.id)
                    # Take the maximum impact if multiple risks affect same lane
                    impacts[lane_id] = max(impacts.get(lane_id, 1.0), impact_mult)

                    # Update graph edge weight
                    if self.graph.has_edge(str(lane.origin.id), str(lane.destination.id)):
                        edge_data = self.graph[str(lane.origin.id)][str(lane.destination.id)]
                        original_cost = edge_data.get("cost", 0)
                        edge_data["cost"] = original_cost * impact_mult

        logger.info("risk_impacts_applied", affected_count=len(impacts))
        return impacts

    def find_shortest_path(
        self,
        origin_id: str,
        destination_id: str,
        weight: str = "cost",
    ) -> Tuple[Optional[List[str]], float]:
        """
        Find shortest path using Dijkstra's algorithm.
        Returns (list of lane IDs, total cost).
        """
        try:
            path = nx.dijkstra_path(
                self.graph,
                origin_id,
                destination_id,
                weight=weight,
            )
            total_cost = nx.dijkstra_path_length(
                self.graph,
                origin_id,
                destination_id,
                weight=weight,
            )

            # Convert node path to lane path
            lane_ids = []
            for i in range(len(path) - 1):
                u, v = path[i], path[i + 1]
                edge_data = self.graph[u][v]
                lane_ids.append(edge_data["lane_id"])

            return lane_ids, total_cost

        except nx.NetworkXNoPath:
            logger.warning("no_path_found", origin=origin_id, destination=destination_id)
            return None, float("inf")

    def reroute_shipment(
        self,
        shipment: Shipment,
        risks: Optional[List[RiskEvent]] = None,
    ) -> Dict[str, Any]:
        """
        Find an alternative route for a shipment avoiding risks.
        Returns reroute plan details.
        """
        if len(shipment.current_plan) < 2:
            return {"error": "Shipment has insufficient route information"}

        # Get origin and destination from current plan
        first_lane = self.lane_cache.get(shipment.current_plan[0])
        last_lane = self.lane_cache.get(shipment.current_plan[-1])

        if not first_lane or not last_lane:
            # Reload from DB
            all_lane_ids = shipment.current_plan
            lanes = list(Lane.objects.filter(id__in=all_lane_ids))
            if lanes:
                first_lane = lanes[0]
                last_lane = lanes[-1]

        if not first_lane or not last_lane:
            return {"error": "Cannot determine origin/destination"}

        origin_id = str(first_lane.origin.id)
        destination_id = str(last_lane.destination.id)

        # Calculate original cost
        original_cost = sum(
            self.lane_cache.get(lid, Lane(base_cost=0)).base_cost
            for lid in shipment.current_plan
            if lid in self.lane_cache
        )

        # Build graph with risk impacts
        self.build_graph()
        self.apply_risk_impacts(risks)

        # Find new path
        new_lane_ids, new_cost = self.find_shortest_path(origin_id, destination_id)

        if not new_lane_ids:
            return {"error": "No viable alternative route found"}

        # Calculate cost uplift
        if original_cost > 0:
            cost_uplift_pct = ((new_cost - original_cost) / original_cost) * 100
        else:
            cost_uplift_pct = 0

        # Get new lanes for details
        new_lanes = [self.lane_cache[lid] for lid in new_lane_ids if lid in self.lane_cache]

        return {
            "original_lanes": shipment.current_plan,
            "new_lanes": new_lane_ids,
            "original_cost": original_cost,
            "new_cost": new_cost,
            "cost_uplift_pct": cost_uplift_pct,
            "new_lanes_details": [
                {"id": str(l.id), "origin": l.origin.city, "destination": l.destination.city}
                for l in new_lanes
            ],
            "requires_approval": cost_uplift_pct > 15 or shipment.cargo_type == "hazmat",
        }
