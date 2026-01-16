# Self-Healing Supply Chain Control Tower - Final Dev Plan

## Project Context & Scope
Build a vertical **regional trucking control tower** that monitors weather forecasts (Open-Meteo) and risk signals, then proactively reroutes shipments through a deterministic optimization layer with human-in-the-loop (HITL) approval gates.

**Core Architecture**:
- **Backend**: Django + DRF + GeoDjango (PostGIS) for domain logic, spatial queries, and API.
- **Worker**: Python process running LangGraph + PydanticAI to execute "detect → assess → plan" workflows.
- **Frontend**: Next.js dashboard with Leaflet maps to visualize routes, risks, and handle approvals. [**"Use `shadcn/ui` for all UI components. Do not write custom CSS classes unless absolutely necessary; leverage Tailwind utility classes and the standard shadcn component registry."** ] 
- ## **1. Layout & Containers (The "Control Tower" Frame)**

  - **`Card`**: Use this for **KPI Widgets** (e.g., "Active Risks: 3", "Shipments Delayed: 12") overlaying the map. Also use for the container of the "Shipment Details" panel.
  - **`Sheet`**: **Crucial.** Use the `Sheet` (Side Drawer) for the **Shipment Detail View**. When a user clicks a shipment on the map or table, slide this in from the right to show the Audit Log and Reroute Plan without navigating away from the map.
  - **`Resizable`**: Use `ResizablePanelGroup` to allow users to adjust the width of the sidebar (Approval Queue) vs. the main Map view.
  - **`ScrollArea`**: Wrap your **Approval Queue** and **Audit Logs** in this to maintain a clean layout without native browser scrollbars messing up the dashboard feel.
  - **`Separator`**: Use to visually divide sections in the Audit Log (e.g., between the "Detection" event and the "Action" taken).

  ## **2. Data Display (The Queue & Logs)**

  - **`Table`**: The core of your **Approval Queue**. You need columns for *Shipment ID*, *Risk Type*, *Cost Impact*, and *Action*.
  - **`Badge`**: Use extensively for status indicators.
    - Red (`destructive` variant) for **"Critical Risk"** or **"Rejected"**.
    - Yellow (custom class) for **"Pending Approval"**.
    - Green (`outline` or `secondary`) for **"On Time"** or **"Approved"**.
  - **`Accordion`**: Use inside the **Audit Log**. Each log entry (e.g., "Weather Event Detected") should be an accordion item that expands to show the raw JSON payload or specific logic used.
  - **`Avatar`**: Use for Carrier logos in the shipment list (optional, but looks polished).

  ## **3. Interactivity & Actions (HITL Controls)**

  - **`Button`**: You need standard variants:
    - `default`: "Approve Plan"
    - `destructive`: "Reject Plan"
    - `outline`: "View Details" or "Filter"
    - `ghost`: For simple icon buttons.
  - **`Dialog`** (or `AlertDialog`): **Mandatory for HITL.** When the user clicks "Approve" on a reroute with >15% cost increase, pop a Dialog requiring final confirmation: *"This action adds $450 to the cost. Confirm?"*
  - **`Tabs`**: Use in the side panel to switch between **"Current Route"**, **"Proposed Plan"**, and **"History"**.

  ## **4. Filters & Inputs (Search & Context)**

  - **`Input`**: For the "Search Shipment ID" bar.
  - **`Select`**: For filtering the map/table (e.g., "Show: All Risks", "Show: Weather Only").
  - **`Switch`**: To toggle map layers (e.g., "Show Weather Overlay", "Show Traffic").
  - **`Calendar`** + **`Popover`**: If you implement a "View Past Events" filter.

  ## **5. Feedback & States**

  - **`Skeleton`**: Display this while the Map or Table is fetching data from the Django API.
  - **`Toast`** (use `Sonner` which is now standard in shadcn): Trigger these on API success/failure (e.g., *"Reroute Plan #123 Approved"*).
  - **`Alert`**: Use at the top of the dashboard if there is a **Global System Warning** (e.g., "API Connection to Open-Meteo Degraded"). 
- **Principle**: The LLM *interprets* signals; a deterministic solver *optimizes* routes; the human *approves* risky changes. [linkedin](https://www.linkedin.com/pulse/development-self-healing-supply-chains-using-agentic-ai-raja-phd-a7ltc)

***

## 1. Repo Structure (Monorepo)

```text
/
├── backend/                 # Django Project
│   ├── core/                # Models (Shipment, Lane, RiskEvent)
│   ├── api/                 # DRF Serializers & ViewSets
│   ├── management/          # Custom commands to seed data
│   └── settings.py          # GeoDjango & Celery config
├── worker/                  # Agentic Workflow
│   ├── graph.py             # LangGraph state machine
│   ├── agents.py            # PydanticAI agents (RiskNormalizer)
│   ├── solver.py            # Deterministic routing logic (NetworkX/OSMnx)
│   └── main.py              # Worker entrypoint
├── frontend/                # Next.js 14+ (App Router)
│   ├── app/                 # Dashboard pages (Map, Approvals, Audit)
│   ├── components/map/      # Leaflet components (No-SSR)
│   └── lib/api.ts           # Fetch client for Django API
└── docker-compose.yml       # Postgres (PostGIS), Redis, Backend, Worker, Frontend
```

***

## 2. Data Models (Django + GeoDjango)

```python
# backend/core/models.py
from django.contrib.gis.db import models
from django.contrib.postgres.fields import ArrayField

class Location(models.Model):
    city = models.CharField(max_length=100)
    point = models.PointField()  # PostGIS Point

class Lane(models.Model):
    origin = models.ForeignKey(Location, related_name='lanes_out', on_delete=models.CASCADE)
    destination = models.ForeignKey(Location, related_name='lanes_in', on_delete=models.CASCADE)
    geometry = models.LineStringField()  # Actual road geometry
    base_transit_hours = models.FloatField()
    base_cost = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)

class Shipment(models.Model):
    STATUS_CHOICES = [('planned', 'Planned'), ('in_transit', 'In Transit'), ('delayed', 'Delayed'), ('rerouted', 'Rerouted')]
    tracking_id = models.CharField(max_length=50, unique=True)
    current_plan = ArrayField(models.CharField(max_length=50))  # List of Lane IDs
    sla_deadline = models.DateTimeField()
    cargo_type = models.CharField(max_length=20, default='standard') # hazmat, etc.
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planned')

class RiskEvent(models.Model):
    SEVERITY_CHOICES = [('low', 'Low'), ('medium', 'Medium'), ('high', 'High'), ('critical', 'Critical')]
    type = models.CharField(max_length=50) # weather, strike, conflict
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES)
    affected_area = models.PolygonField()  # PostGIS Polygon
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    confidence = models.FloatField() # 0.0 - 1.0
    description = models.TextField()

class ReroutePlan(models.Model):
    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE)
    new_lanes = ArrayField(models.CharField(max_length=50))
    cost_uplift_pct = models.FloatField()
    reason = models.TextField()
    status = models.CharField(max_length=20, default='pending_approval') # pending, approved, rejected
    created_at = models.DateTimeField(auto_now_add=True)

class AuditLog(models.Model):
    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE)
    action = models.CharField(max_length=50)
    payload = models.JSONField()  # Full snapshot of state at decision time
    timestamp = models.DateTimeField(auto_now_add=True)
```

***

## 3. Worker Implementation (LangGraph + PydanticAI)

**Imports**: Since it's a monorepo, the worker imports Django models directly (`import django; django.setup()`) to read/write DB. This avoids building a redundant internal API client.

**Graph Nodes (`worker/graph.py`)**:
1.  **Ingest**: Fetch Open-Meteo forecasts for lane regions.
2.  **RiskNormalizer (Agent)**: Use PydanticAI to classify signal → `RiskEvent` struct. Write high-confidence events to DB.
3.  **ImpactMapper**: Run Django spatial query: `Lane.objects.filter(geometry__intersects=risk_event.affected_area)`. Calculate delay factors.
4.  **PlanGenerator**: Build NetworkX graph from `Lane` models. Update weights based on risk. Run Dijkstra to find new path.
5.  **Gatekeeper**:
    *   If `cost_uplift > 15%` OR `cargo_type == 'hazmat'`, set `plan.status='pending_approval'` and **interrupt** graph.
    *   Else, auto-approve.
6.  **Executor**: Update `Shipment.current_plan`. Write `AuditLog`.

**HITL Handling**: The worker exposes a function `resume_workflow(plan_id, decision)` that loads the checkpoint and continues execution based on human input.

***

## 4. Frontend Implementation (Next.js)

**Map View**:
- Use `react-leaflet` (dynamically imported with `ssr: false`).
- Fetch lanes from Django API (`/api/lanes`). Render as Polylines.
- Render `RiskEvent` polygons in red (opacity based on severity).
- Animate active shipments along their current path.

**Approval Queue**:
- Table fetching `/api/reroute-plans/?status=pending_approval`.
- "Approve" button POSTs to `/api/plans/{id}/approve` → triggers backend to call `worker.resume_workflow()`.

***

## 5. Step-by-Step Execution Plan

### Phase 1: Foundation (Days 1-2)
1.  **Init Monorepo**: Set up Django + Next.js + Docker Compose (PostGIS/Redis).
2.  **Models & Migrations**: Define the schemas above. Enable PostGIS extension.
3.  **Seeding Script**: Write a command to populate 20 cities and 60 lanes (use simple LineStrings between lat/lons) and 50 dummy shipments.

### Phase 2: Deterministic Routing (Days 3-4)
4.  **Solver Module**: Implement a pure Python function that takes a graph + start/end and returns the shortest path (using NetworkX).
5.  **Impact Logic**: Implement `Lane.objects.filter(geometry__intersects=risk_polygon)` to identify affected edges.
6.  **Test**: Verify that adding a risk polygon effectively "blocks" a lane and forces the solver to choose an alternate path.

### Phase 3: The Agent (Days 5-6)
7.  **PydanticAI Setup**: Create an agent with a tool to parse text into `RiskEvent` objects.
8.  **Ingest Loop**: Build the worker to poll Open-Meteo API every hour and feed data to the agent.
9.  **LangGraph Assembly**: Connect the nodes: Ingest → Agent → Impact → Solver. Run it without HITL first (auto-approve everything).

### Phase 4: HITL & UI (Days 7-9)
10. **Add Interrupts**: Modify LangGraph to pause if specific constraints are met.
11. **API Endpoints**: Build DRF views for the frontend to consume (Shipments, Plans, Risks).
12. **Next.js Dashboard**: Build the Map and Approval interface. Connect the "Approve" button to the resume logic.

### Phase 5: Demo Polish
13. **Scenario Script**: Create a "Demo Mode" button that injects a simulated "Severe Storm" polygon over a major hub (e.g., Chicago) to force immediate reroutes.
14. **Audit UI**: Ensure the frontend can display the log of *why* a route was changed (e.g., "Rerouted due to Severe Storm; +12% cost accepted").

***

## Critical "Don't Do This" Rules
- **Do not** put LangGraph code inside Django Views. It blocks the thread. Use a worker.
- **Do not** let the frontend calculate routes. It only renders what the backend decided.
- **Do not** skip the Audit Log. "Self-healing" without a log is indistinguishable from a bug.

This plan gives you a robust, portfolio-grade system with a credible separation of concerns and appropriate technology choices.
