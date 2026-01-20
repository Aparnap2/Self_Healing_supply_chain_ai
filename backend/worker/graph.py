"""
LangGraph Workflow for Self-Healing Supply Chain.
Orchestrates: Ingest → Assess → Plan → Gate → Logistics → Execute
"""
from typing import Optional, TypedDict, List, Dict, Any
from datetime import datetime, timedelta
import uuid
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt, Command
import structlog

from core.models import Shipment, RiskEvent, ReroutePlan, AuditLog, Lane, CarrierQuote
from worker.solver import RoutingSolver
from worker.agents import RiskNormalizer
from worker.tools.ocr import parse_quote_pdf, compare_quotes, ParsedQuote

logger = structlog.get_logger(__name__)


class WorkflowState(TypedDict):
    """State for the supply chain workflow."""

    shipment_id: Optional[str]
    tracking_id: Optional[str]
    risks: List[Dict[str, Any]]
    risk_score: int  # Urgency score (0-100)
    reroute_plan_id: Optional[str]
    plan_status: str  # pending_approval, approved, rejected, applied
    cost_uplift_pct: float
    message: str
    requires_human_approval: bool
    step: str  # ingest, assess, plan, gate, logistics, execute
    quotes: List[Dict[str, Any]]  # Parsed carrier quotes
    final_booking: Optional[Dict[str, Any]]  # Selected carrier booking


def create_workflow():
    """Create and compile the LangGraph workflow."""

    # Initialize components
    solver = RoutingSolver()
    risk_normalizer = RiskNormalizer()

    # Create state graph
    builder = StateGraph(WorkflowState)

    def ingest_node(state: WorkflowState) -> WorkflowState:
        """Ingestion node: Fetch external data (weather, risks)."""
        logger.info("ingesting_data", shipment_id=state.get("shipment_id"))

        # For demo, simulate weather data
        sample_weather = {
            "location": "Chicago, IL",
            "conditions": "heavy_snow",
            "temperature": -15,
            "wind_speed": 45,
            "visibility": "poor",
            "warning": "Winter Storm Warning",
        }

        return {
            **state,
            "risks": [sample_weather],
            "step": "assess",
            "message": "Data ingested successfully",
        }

    def assess_node(state: WorkflowState) -> WorkflowState:
        """Assessment node: Classify risks using LLM."""
        logger.info("assessing_risks", shipment_id=state.get("shipment_id"))

        assessed_risks = []
        risk_score = 0

        for risk in state.get("risks", []):
            # Process through risk normalizer (in production, this calls the LLM)
            severity = risk.get("warning", "").lower()
            if "storm" in severity or "warning" in severity:
                base_severity = "high"
                base_score = 75
            elif "advisory" in severity:
                base_severity = "medium"
                base_score = 50
            else:
                base_severity = "low"
                base_score = 25

            assessed_risk = {
                "type": "weather",
                "severity": base_severity,
                "confidence": 0.85,
                "description": risk.get("warning", "No significant risk"),
                "start_time": datetime.now().isoformat(),
                "end_time": (datetime.now() + timedelta(hours=24)).isoformat(),
            }
            assessed_risks.append(assessed_risk)
            risk_score = max(risk_score, base_score)

        return {
            **state,
            "risks": assessed_risks,
            "risk_score": risk_score,
            "step": "plan",
            "message": f"Assessed {len(assessed_risks)} risk(s), urgency: {risk_score}",
        }

    def plan_node(state: WorkflowState) -> WorkflowState:
        """Planning node: Generate reroute options."""
        logger.info("planning_reroute", shipment_id=state.get("shipment_id"))

        shipment_id = state.get("shipment_id")
        if not shipment_id:
            return {
                **state,
                "step": "gate",
                "message": "No shipment ID provided",
            }

        # Get shipment and calculate reroute
        try:
            shipment = Shipment.objects.get(id=shipment_id)

            # Parse risks to RiskEvent objects
            risk_events = []
            for r in state.get("risks", []):
                # Create mock RiskEvent for testing
                risk_event = RiskEvent(
                    type=r.get("type", "weather"),
                    severity=r.get("severity", "low"),
                    confidence=r.get("confidence", 0.5),
                    description=r.get("description", ""),
                    start_time=datetime.now(),
                    end_time=datetime.now() + timedelta(hours=24),
                    affected_area=None,  # Would be set from geo data
                )
                risk_events.append(risk_event)

            # Get reroute plan from solver
            reroute_result = solver.reroute_shipment(shipment, risk_events)

            if "error" in reroute_result:
                return {
                    **state,
                    "step": "gate",
                    "message": reroute_result["error"],
                    "requires_human_approval": False,
                }

            requires_approval = reroute_result.get("requires_approval", False)

            # Create ReroutePlan in DB
            plan = ReroutePlan.objects.create(
                shipment=shipment,
                original_lanes=reroute_result["original_lanes"],
                new_lanes=reroute_result["new_lanes"],
                cost_uplift_pct=reroute_result["cost_uplift_pct"],
                reason=reroute_result.get("reason", "Risk avoidance"),
                status="pending_approval" if requires_approval else "approved",
            )

            return {
                **state,
                "reroute_plan_id": str(plan.id),
                "cost_uplift_pct": reroute_result["cost_uplift_pct"],
                "requires_human_approval": requires_approval,
                "step": "gate",
                "message": f"Reroute plan created: {plan.id}",
            }

        except Shipment.DoesNotExist:
            return {
                **state,
                "step": "gate",
                "message": f"Shipment not found: {shipment_id}",
                "requires_human_approval": False,
            }

    def gate_node(state: WorkflowState) -> WorkflowState:
        """Gate node: Human-in-the-loop decision point."""
        logger.info(
            "gate_decision",
            requires_approval=state.get("requires_human_approval"),
            cost_uplift=state.get("cost_uplift_pct"),
        )

        if state.get("requires_human_approval"):
            # Interrupt and wait for human input
            response = interrupt({
                "question": f"Reroute required with {state.get('cost_uplift_pct', 0):.1f}% cost increase. Approve?",
                "options": ["approve", "reject"],
                "plan_id": state.get("reroute_plan_id"),
            })

            # Resume will come through resume_workflow
            # Normalize response to match expected status values
            normalized_status = "approved" if response == "approve" else response if response else "pending_approval"
            return {
                **state,
                "plan_status": normalized_status,
                "step": "logistics",
            }

        # Auto-approve if no human required
        return {
            **state,
            "plan_status": "approved",
            "step": "logistics",
        }

    def logistics_node(state: WorkflowState) -> WorkflowState:
        """
        Logistics Execution Node: Find and process carrier quotes.

        After reroute approval, simulates contacting carriers, parses their quotes,
        and selects the best option based on urgency score.
        """
        logger.info(
            "logistics_execution",
            shipment_id=state.get("shipment_id"),
            risk_score=state.get("risk_score", 0),
        )

        plan_id = state.get("reroute_plan_id")
        plan_status = state.get("plan_status", "approved")
        risk_score = state.get("risk_score", 0)

        if plan_status != "approved" or not plan_id:
            return {
                **state,
                "quotes": [],
                "final_booking": None,
                "step": "execute",
                "message": "Plan not approved, skipping logistics",
            }

        try:
            plan = ReroutePlan.objects.get(id=plan_id)
            shipment = plan.shipment

            # Step 1: Simulate receiving quotes from carriers
            # In production, this would check email/S3 bucket
            mock_quote_files = [
                "quote_dhl_expedited.pdf",
                "quote_maersk_ocean.pdf",
                "quote_fedex_air.pdf",
            ]

            # Step 2: Parse each quote using OCR
            parsed_quotes: List[ParsedQuote] = []
            for file_name in mock_quote_files:
                quote = parse_quote_pdf(file_name)
                parsed_quotes.append(quote)
                logger.info("ocr.parsed_quote", carrier=quote.carrier_name, price=quote.price)

            # Step 3: Compare and select best quote based on urgency
            selected_quote, reason = compare_quotes(parsed_quotes, risk_score)

            # Step 4: Save quotes to database
            db_quotes = []
            for i, pq in enumerate(parsed_quotes):
                is_selected = pq.carrier_name == selected_quote.carrier_name
                db_quote = CarrierQuote.objects.create(
                    shipment=shipment,
                    reroute_plan=plan,
                    carrier_name=pq.carrier_name,
                    carrier_type=pq.carrier_type,
                    quote_file_name=mock_quote_files[i],
                    quote_text=pq.raw_text,
                    extracted_price=pq.price,
                    extracted_eta_days=pq.eta_days,
                    currency=pq.currency,
                    confidence_score=pq.confidence,
                    risk_score=risk_score,
                    status="selected" if is_selected else "pending",
                    is_recommended=is_selected,
                    notes=f"Auto-selected: {reason}" if is_selected else None,
                )
                db_quotes.append({
                    "id": str(db_quote.id),
                    "carrier_name": db_quote.carrier_name,
                    "carrier_type": db_quote.carrier_type,
                    "price": float(db_quote.extracted_price),
                    "eta_days": db_quote.extracted_eta_days,
                    "is_recommended": db_quote.is_recommended,
                    "status": db_quote.status,
                })

            # Step 5: Prepare final booking info
            final_booking = {
                "carrier": selected_quote.carrier_name,
                "carrier_type": selected_quote.carrier_type,
                "price": selected_quote.price,
                "eta_days": selected_quote.eta_days,
                "currency": selected_quote.currency,
                "reason": reason,
                "risk_score": risk_score,
            }

            # Create audit log
            AuditLog.objects.create(
                shipment=shipment,
                reroute_plan=plan,
                action="reroute_planned",
                actor="agent",
                payload={
                    "quotes_received": len(parsed_quotes),
                    "selected_carrier": selected_quote.carrier_name,
                    "selection_reason": reason,
                    "urgency_score": risk_score,
                },
                message=f"Logistics: Booked {selected_quote.carrier_name} - ${selected_quote.price:.2f} ({selected_quote.eta_days} days). {reason}",
            )

            logger.info(
                "logistics.completed",
                selected_carrier=selected_quote.carrier_name,
                price=selected_quote.price,
                eta=selected_quote.eta_days,
            )

            return {
                **state,
                "quotes": db_quotes,
                "final_booking": final_booking,
                "step": "execute",
                "message": f"Booked {selected_quote.carrier_name}: ${selected_quote.price:.2f}, ETA {selected_quote.eta_days} days",
            }

        except ReroutePlan.DoesNotExist:
            return {
                **state,
                "quotes": [],
                "final_booking": None,
                "step": "execute",
                "message": f"Plan not found: {plan_id}",
            }
        except Exception as e:
            logger.error("logistics.error", error=str(e))
            return {
                **state,
                "quotes": [],
                "final_booking": None,
                "step": "execute",
                "message": f"Logistics error: {str(e)}",
            }

    def execute_node(state: WorkflowState) -> WorkflowState:
        """Execution node: Apply the reroute plan."""
        logger.info("executing_plan", plan_id=state.get("reroute_plan_id"))

        plan_id = state.get("reroute_plan_id")
        plan_status = state.get("plan_status", "approved")
        final_booking = state.get("final_booking")

        if plan_status != "approved" or not plan_id:
            return {
                **state,
                "step": "end",
                "message": "Plan not approved, execution skipped",
            }

        try:
            plan = ReroutePlan.objects.get(id=plan_id)

            if plan_status == "approved":
                # Apply the reroute
                plan.status = "applied"
                plan.save()

                # Update shipment
                shipment = plan.shipment
                shipment.current_plan = plan.new_lanes
                shipment.status = "rerouted"
                if final_booking:
                    shipment.carrier = final_booking.get("carrier", shipment.carrier)
                shipment.save()

                # Create audit log with booking info
                audit_payload = {
                    "original_lanes": plan.original_lanes,
                    "new_lanes": plan.new_lanes,
                    "cost_uplift_pct": plan.cost_uplift_pct,
                }
                if final_booking:
                    audit_payload["booking"] = final_booking

                AuditLog.objects.create(
                    shipment=shipment,
                    reroute_plan=plan,
                    action="reroute_applied",
                    actor="agent",
                    payload=audit_payload,
                    message=f"Reroute applied via {final_booking.get('carrier', 'unknown')}: {plan.cost_uplift_pct:.1f}% cost increase",
                )

                return {
                    **state,
                    "step": "end",
                    "message": f"Reroute applied to shipment {shipment.tracking_id}",
                }

            elif plan_status == "rejected":
                plan.status = "rejected"
                plan.save()

                AuditLog.objects.create(
                    shipment=plan.shipment,
                    reroute_plan=plan,
                    action="reroute_rejected",
                    actor="human",
                    message="Reroute plan rejected by human",
                )

                return {
                    **state,
                    "step": "end",
                    "message": "Reroute plan rejected",
                }

        except ReroutePlan.DoesNotExist:
            return {
                **state,
                "step": "end",
                "message": f"Plan not found: {plan_id}",
            }

        return {
            **state,
            "step": "end",
            "message": "Execution complete",
        }

    # Add nodes
    builder.add_node("ingest", ingest_node)
    builder.add_node("assess", assess_node)
    builder.add_node("plan", plan_node)
    builder.add_node("gate", gate_node)
    builder.add_node("logistics", logistics_node)
    builder.add_node("execute", execute_node)

    # Add edges
    builder.add_edge(START, "ingest")
    builder.add_edge("ingest", "assess")
    builder.add_edge("assess", "plan")
    builder.add_edge("plan", "gate")
    builder.add_edge("gate", "logistics")
    builder.add_edge("logistics", "execute")
    builder.add_edge("execute", END)

    # Compile with checkpointer
    memory = InMemorySaver()
    return builder.compile(checkpointer=memory)


# Global workflow instance
_workflow = None


def get_workflow():
    """Get or create the workflow instance."""
    global _workflow
    if _workflow is None:
        _workflow = create_workflow()
    return _workflow


def run_workflow(shipment_id: str, thread_id: Optional[str] = None) -> str:
    """
    Start the workflow for a shipment.
    Returns the thread_id for resuming later.
    """
    workflow = get_workflow()
    thread_id = thread_id or str(uuid.uuid4())

    config = {"configurable": {"thread_id": thread_id}}

    initial_state: WorkflowState = {
        "shipment_id": shipment_id,
        "tracking_id": None,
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

    # Stream the workflow
    for chunk in workflow.stream(initial_state, config):
        logger.info("workflow_chunk", chunk=chunk)

    return thread_id


def resume_workflow(thread_id: str, decision: str) -> dict:
    """
    Resume a paused workflow with a human decision.
    decision: "approve" or "reject"
    """
    workflow = get_workflow()
    config = {"configurable": {"thread_id": thread_id}}

    # Send the decision via Command
    for chunk in workflow.stream(Command(resume=decision), config):
        logger.info("workflow_resumed", chunk=chunk)

    # Return final state
    state = workflow.get_state(config)
    return state.values
