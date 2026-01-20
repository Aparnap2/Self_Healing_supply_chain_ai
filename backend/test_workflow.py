#!/usr/bin/env uv run
"""Test script for full workflow execution."""
import os
import sys

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'settings')
os.environ['OPENAI_API_KEY'] = 'ollama'  # Dummy key for Ollama

import django
django.setup()

from core.models import Shipment, CarrierQuote
from worker.graph import run_workflow, resume_workflow
import structlog

structlog.configure()
logger = structlog.get_logger(__name__)

# Get an in_transit shipment
shipment = Shipment.objects.filter(status='in_transit').first()
if not shipment:
    shipment = Shipment.objects.first()

if shipment:
    logger.info('testing_workflow', shipment_id=str(shipment.id), tracking_id=shipment.tracking_id)
    thread_id = run_workflow(str(shipment.id))
    logger.info('workflow_started', thread_id=thread_id)
    print(f"\n✅ Workflow started for shipment {shipment.tracking_id}")
    print(f"   Thread ID: {thread_id}")
    print("\n--- Resuming with approval ---")
    result = resume_workflow(thread_id, "approve")
    logger.info('workflow_resumed', result=result)
    print(f"\n✅ Workflow completed!")
    print(f"   Final state: {result.get('step', 'unknown')}")
    print(f"   Message: {result.get('message', 'N/A')}")

    # Check quotes
    quotes = CarrierQuote.objects.filter(shipment=shipment).order_by('-is_recommended')
    print(f"\n📦 Carrier Quotes ({quotes.count()} received):")
    for q in quotes[:5]:
        recommended = " ★ RECOMMENDED" if q.is_recommended else ""
        print(f"   - {q.carrier_name} ({q.carrier_type}): ${q.extracted_price} ({q.extracted_eta_days} days){recommended}")

else:
    logger.error('no_shipments_found')
    print("❌ No shipments found in database")
