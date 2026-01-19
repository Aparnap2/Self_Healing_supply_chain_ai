"""
pytest configuration for SupplyChain tests.
"""
import pytest
import sys
import os

# Add backend to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def pytest_configure(config):
    """Configure pytest with Django settings."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'settings')
    os.environ.setdefault('DEBUG', 'True')


@pytest.fixture
def sample_risk_events():
    """Sample risk events for testing."""
    return [
        {"type": "weather", "severity": "critical", "description": "Category 5 Hurricane"},
        {"type": "strike", "severity": "high", "description": "Port worker strike"},
        {"type": "traffic", "severity": "low", "description": "Minor traffic delay"},
    ]


@pytest.fixture
def sample_quotes():
    """Sample carrier quotes for testing."""
    return [
        {
            "carrier_name": "DHL Express",
            "carrier_type": "express",
            "price": 5000.00,
            "eta_days": 2,
            "confidence": 0.95,
        },
        {
            "carrier_name": "Maersk Line",
            "carrier_type": "standard",
            "price": 1200.00,
            "eta_days": 15,
            "confidence": 0.92,
        },
        {
            "carrier_name": "FedEx",
            "carrier_type": "express",
            "price": 4200.00,
            "eta_days": 3,
            "confidence": 0.94,
        },
    ]
