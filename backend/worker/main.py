"""
Worker entrypoint for the supply chain control tower.
Runs the LangGraph workflow as a continuous process.
"""
import os
import sys
import asyncio
import signal
from datetime import datetime, timedelta

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Setup Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "backend.settings")

import django
django.setup()

from backend.core.models import Shipment
from backend.worker.graph import run_workflow, resume_workflow, get_workflow
import structlog

logger = structlog.get_logger(__name__)


class Worker:
    """Main worker class for processing shipments."""

    def __init__(self):
        self.running = True
        self.setup_signal_handlers()

    def setup_signal_handlers(self):
        """Handle graceful shutdown."""
        signal.signal(signal.SIGINT, self.shutdown)
        signal.signal(signal.SIGTERM, self.shutdown)

    def shutdown(self, signum, frame):
        """Signal handler for shutdown."""
        logger.info("worker_shutdown_signal", signal=signum)
        self.running = False

    async def process_shipment(self, shipment_id: str) -> dict:
        """Process a single shipment through the workflow."""
        logger.info("processing_shipment", shipment_id=shipment_id)

        try:
            thread_id = run_workflow(shipment_id)
            logger.info("workflow_started", thread_id=thread_id)
            return {"status": "started", "thread_id": thread_id}
        except Exception as e:
            logger.error("workflow_failed", error=str(e), shipment_id=shipment_id)
            return {"status": "failed", "error": str(e)}

    async def run_demo(self):
        """Run a demo workflow with sample data."""
        logger.info("starting_demo")

        # Get or create a sample shipment
        shipment = Shipment.objects.filter(status="in_transit").first()

        if not shipment:
            logger.info("no_active_shipments")
            return {"status": "no_shipments"}

        result = await self.process_shipment(str(shipment.id))
        return result


async def main():
    """Main worker entrypoint."""
    worker = Worker()

    logger.info("worker_started")

    # Demo mode: process one shipment
    if len(sys.argv) > 1 and sys.argv[1] == "--demo":
        result = await worker.run_demo()
        logger.info("demo_complete", result=result)
        return

    # Continuous mode: poll for work
    while worker.running:
        try:
            # In production, this would poll a message queue
            await asyncio.sleep(60)  # Poll every minute
            logger.info("worker_pulse")

        except Exception as e:
            logger.error("worker_error", error=str(e))
            await asyncio.sleep(5)  # Back off on error

    logger.info("worker_stopped")


if __name__ == "__main__":
    asyncio.run(main())
