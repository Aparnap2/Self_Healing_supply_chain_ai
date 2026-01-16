# Self-Healing Supply Chain Control Tower

A real-time supply chain monitoring and autonomous rerouting system built with Django, LangGraph, and Next.js.

## Features

- **Real-time Dashboard**: Live visualization of shipments, lanes, and risk events
- **Interactive Map**: Animated shipment tracking with US city network visualization
- **Risk Monitoring**: Automatic detection of weather and disruption events
- **Autonomous Rerouting**: AI-powered route optimization with human-in-the-loop approval
- **Approval Workflow**: Manager approval system for reroute plans

## Architecture

```
supplychain_ai/
├── backend/                 # Django REST API
│   ├── core/               # Core models (Location, Lane, Shipment, RiskEvent, ReroutePlan)
│   ├── api/                # REST API views and serializers
│   ├── worker/             # LangGraph workflow for autonomous rerouting
│   │   ├── graph.py        # Workflow: ingest → assess → plan → gate → execute
│   │   ├── solver.py       # NetworkX-based routing optimization
│   │   └── agents.py       # PydanticAI agents for analysis
│   └── settings.py         # Django configuration
├── frontend/               # Next.js 16 App Router
│   ├── app/dashboard/      # Main dashboard page
│   ├── components/
│   │   ├── dashboard/      # KPI cards, approval queue, shipment details
│   │   └── map/            # Supply chain network map
│   └── lib/api.ts          # Type-safe API client
└── docker-compose.yml      # PostgreSQL, Redis, Ollama
```

## Tech Stack

### Backend
- **Django + DRF**: REST API with PostgreSQL
- **LangGraph**: Workflow orchestration with human-in-the-loop interrupts
- **PydanticAI**: Structured LLM output for risk analysis
- **NetworkX**: Shortest path routing algorithms
- **Ollama**: Local LLM inference (OpenAI-compatible API)

### Frontend
- **Next.js 16**: App Router with TypeScript
- **shadcn/ui**: Component library
- **React Query**: Data fetching and caching
- **SVG Animations**: Interactive map visualization

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Node.js 20+
- Python 3.12+
- Ollama (for local LLM)

### 1. Start Infrastructure

```bash
docker compose up -d
```

Services:
- PostgreSQL: `localhost:5432`
- Redis: `localhost:6379`
- Ollama: `http://localhost:11434`

### 2. Backend Setup

```bash
cd backend
uv venv
source .venv/bin/activate
uv sync

# Run migrations
python manage.py migrate

# Seed sample data
python manage.py seed_data --cities 20 --lanes 60 --shipments 50

# Start Django server
python manage.py runserver 0.0.0.0:8000
```

### 3. Frontend Setup

```bash
cd frontend
pnpm install
pnpm dev
```

Open http://localhost:3000

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/shipments/` | List all shipments |
| GET | `/api/v1/shipments/delayed/` | Get delayed shipments |
| GET | `/api/v1/shipments/{id}/route/` | Get shipment route |
| GET | `/api/v1/lanes/` | List all lanes |
| GET | `/api/v1/risks/active/` | Get active risk events |
| GET | `/api/v1/plans/pending/` | Get pending reroute plans |
| POST | `/api/v1/plans/{id}/approve/` | Approve/reject reroute plan |

## Workflow

```
┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐
│ Ingest  │ → │ Assess  │ → │ Plan    │ → │  Gate   │ → │ Execute │
└─────────┘   └─────────┘   └─────────┘   └─────────┘   └─────────┘
     │            │            │             │              │
  Events      Risk Score   Alternatives   Human          Apply
  Data        Analysis    Generation     Approval       Changes
```

## Environment Variables

```env
# Backend
DJANGO_SECRET_KEY=your-secret-key
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
REDIS_URL=redis://localhost:6379/0

# Frontend
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

## License

MIT
