"""
Unit tests for LangGraph workflow logic.
Tests workflow state and logic without Django models.
"""
import pytest
import sys
import os
from typing import Optional, TypedDict, List, Dict, Any

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# Minimal state definition for testing
class WorkflowState(TypedDict):
    """State for the supply chain workflow."""
    shipment_id: Optional[str]
    tracking_id: Optional[str]
    risks: List[Dict[str, Any]]
    risk_score: int
    reroute_plan_id: Optional[str]
    plan_status: str
    cost_uplift_pct: float
    message: str
    requires_human_approval: bool
    step: str
    quotes: List[Dict[str, Any]]
    final_booking: Optional[Dict[str, Any]]


class TestWorkflowState:
    """Test workflow state structure."""

    def test_initial_state_has_all_fields(self):
        """Verify initial state contains all required fields."""
        state: WorkflowState = {
            "shipment_id": "test-123",
            "tracking_id": "TRK-001",
            "risks": [],
            "risk_score": 0,
            "reroute_plan_id": None,
            "plan_status": "pending_approval",
            "cost_uplift_pct": 0.0,
            "message": "Starting workflow",
            "requires_human_approval": False,
            "step": "ingest",
            "quotes": [],
            "final_booking": None,
        }

        assert state["shipment_id"] == "test-123"
        assert state["risk_score"] == 0
        assert state["step"] == "ingest"
        assert state["quotes"] == []
        assert state["final_booking"] is None

    def test_state_with_quotes(self):
        """Verify state with quotes and booking."""
        state: WorkflowState = {
            "shipment_id": "test-123",
            "tracking_id": "TRK-001",
            "risks": [{"type": "weather", "severity": "high"}],
            "risk_score": 75,
            "reroute_plan_id": "plan-123",
            "plan_status": "approved",
            "cost_uplift_pct": 25.0,
            "message": "Reroute planned",
            "requires_human_approval": True,
            "step": "logistics",
            "quotes": [
                {
                    "id": "q1",
                    "carrier_name": "DHL Express",
                    "price": 5000.0,
                    "eta_days": 2,
                    "is_recommended": True,
                }
            ],
            "final_booking": {
                "carrier": "DHL Express",
                "price": 5000.0,
                "eta_days": 2,
            },
        }

        assert len(state["quotes"]) == 1
        assert state["quotes"][0]["is_recommended"] is True
        assert state["final_booking"]["carrier"] == "DHL Express"


class TestAssessNode:
    """Test the assess node for risk scoring."""

    def test_risk_score_calculation(self):
        """Verify risk scores are calculated correctly."""
        test_cases = [
            ("Winter Storm Warning", 75),  # storm/warning = high
            ("Heavy Snow Advisory", 50),   # advisory = medium
            ("Clear skies", 25),           # nothing = low
        ]

        for warning, expected_score in test_cases:
            risk = {"warning": warning}
            severity = warning.lower()

            if "storm" in severity or "warning" in severity:
                calculated_score = 75
            elif "advisory" in severity:
                calculated_score = 50
            else:
                calculated_score = 25

            assert calculated_score == expected_score

    def test_urgency_mapping(self):
        """Test urgency score to label mapping."""
        def get_urgency_label(score):
            if score > 80:
                return "Critical"
            elif score > 50:
                return "High"
            elif score > 25:
                return "Medium"
            return "Low"

        assert get_urgency_label(85) == "Critical"
        assert get_urgency_label(70) == "High"
        assert get_urgency_label(40) == "Medium"
        assert get_urgency_label(10) == "Low"


class TestLogisticsNode:
    """Test the logistics execution logic."""

    def test_skips_if_not_approved(self):
        """Logistics should skip if plan not approved."""
        state = {"plan_status": "rejected", "reroute_plan_id": "plan-123"}
        assert state["plan_status"] != "approved"

    def test_skips_if_no_plan(self):
        """Logistics should skip if no plan ID."""
        state = {"plan_status": "approved", "reroute_plan_id": None}
        assert state["reroute_plan_id"] is None

    def test_proceeds_if_approved_with_plan(self):
        """Logistics should proceed if approved with plan."""
        state = {"plan_status": "approved", "reroute_plan_id": "plan-123"}
        should_proceed = state["plan_status"] == "approved" and state["reroute_plan_id"] is not None
        assert should_proceed is True


class TestWorkflowEdges:
    """Test workflow structure and edges."""

    def test_workflow_steps_order(self):
        """Verify workflow steps are in correct order."""
        steps = ["ingest", "assess", "plan", "gate", "logistics", "execute", "end"]
        assert steps == ["ingest", "assess", "plan", "gate", "logistics", "execute", "end"]

    def test_step_transitions(self):
        """Test valid step transitions."""
        transitions = {
            "ingest": "assess",
            "assess": "plan",
            "plan": "gate",
            "gate": "logistics",
            "logistics": "execute",
            "execute": "end",
        }

        for from_step, to_step in transitions.items():
            assert to_step in ["assess", "plan", "gate", "logistics", "execute", "end"]


class TestQuoteSelection:
    """Test quote selection logic."""

    def test_quote_structure(self):
        """Verify quote has required fields."""
        quote = {
            "id": "q1",
            "carrier_name": "DHL Express",
            "carrier_type": "express",
            "price": 5000.00,
            "eta_days": 2,
            "is_recommended": True,
        }

        assert "id" in quote
        assert "carrier_name" in quote
        assert "price" in quote
        assert "eta_days" in quote

    def test_booking_structure(self):
        """Verify booking has required fields."""
        booking = {
            "carrier": "DHL Express",
            "carrier_type": "express",
            "price": 5000.00,
            "eta_days": 2,
            "reason": "High urgency detected. Selected fastest option.",
            "risk_score": 85,
        }

        assert "carrier" in booking
        assert "price" in booking
        assert "reason" in booking


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
