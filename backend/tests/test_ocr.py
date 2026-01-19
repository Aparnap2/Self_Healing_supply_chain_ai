"""
Unit tests for OCR tool and quote comparison logic.
"""
import pytest
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from worker.tools.ocr import parse_quote_pdf, compare_quotes, ParsedQuote


class TestParseQuotePdf:
    """Test OCR quote parsing functionality."""

    def test_parse_expedited_quote(self):
        """Test parsing expedited/air freight quote."""
        quote = parse_quote_pdf("quote_dhl_expedited.pdf")

        assert quote.carrier_name == "DHL Express"
        assert quote.carrier_type == "express"
        assert quote.price == 5000.00
        assert quote.eta_days == 2
        assert quote.currency == "USD"
        assert quote.confidence >= 0.9

    def test_parse_ocean_quote(self):
        """Test parsing ocean freight quote."""
        quote = parse_quote_pdf("quote_maersk_ocean.pdf")

        assert quote.carrier_name == "Maersk Line"
        assert quote.carrier_type == "standard"
        assert quote.price == 1200.00
        assert quote.eta_days == 15

    def test_parse_fedex_quote(self):
        """Test parsing FedEx air freight quote."""
        quote = parse_quote_pdf("quote_fedex_air.pdf")

        assert quote.carrier_name == "FedEx"
        assert quote.carrier_type == "express"
        assert quote.price == 4200.00
        assert quote.eta_days == 3

    def test_parse_ups_quote(self):
        """Test parsing UPS freight quote."""
        quote = parse_quote_pdf("quote_ups_ground.pdf")

        assert quote.carrier_name == "UPS Freight"
        assert quote.carrier_type == "standard"
        assert quote.price == 2800.00
        assert quote.eta_days == 5

    def test_parse_default_quote(self):
        """Test parsing unknown carrier quote."""
        quote = parse_quote_pdf("random_quote.pdf")

        assert quote.carrier_name == "Generic Carrier"
        assert quote.price == 2500.00
        assert quote.eta_days == 7


class TestCompareQuotes:
    """Test quote comparison and selection logic."""

    def test_high_urgency_selects_fastest(self):
        """When urgency > 80, should select fastest quote."""
        quotes = [
            ParsedQuote("Carrier A", "standard", 1000.0, 10, "USD", 0.9),
            ParsedQuote("Carrier B", "express", 5000.0, 2, "USD", 0.95),
            ParsedQuote("Carrier C", "economy", 800.0, 20, "USD", 0.85),
        ]

        selected, reason = compare_quotes(quotes, urgency_score=90)

        assert selected.carrier_name == "Carrier B"  # Fastest (2 days)
        assert "High urgency" in reason
        assert "fastest" in reason

    def test_low_urgency_selects_cheapest(self):
        """When urgency < 50, should select cheapest quote."""
        quotes = [
            ParsedQuote("Carrier A", "standard", 1000.0, 10, "USD", 0.9),
            ParsedQuote("Carrier B", "express", 5000.0, 2, "USD", 0.95),
            ParsedQuote("Carrier C", "economy", 800.0, 20, "USD", 0.85),
        ]

        selected, reason = compare_quotes(quotes, urgency_score=20)

        assert selected.carrier_name == "Carrier C"  # Cheapest ($800)
        assert "Low urgency" in reason
        assert "cheapest" in reason

    def test_medium_urgency_balances_cost_speed(self):
        """When 50 < urgency <= 80, should balance cost and speed."""
        quotes = [
            ParsedQuote("Carrier A", "standard", 1000.0, 10, "USD", 0.9),  # Score: 1000*0.4 + 10*0.6 = 406
            ParsedQuote("Carrier B", "express", 5000.0, 2, "USD", 0.95),  # Score: 5000*0.4 + 2*0.6 = 2001.2
            ParsedQuote("Carrier C", "economy", 800.0, 20, "USD", 0.85),  # Score: 800*0.4 + 20*0.6 = 332
        ]

        selected, reason = compare_quotes(quotes, urgency_score=60)

        assert selected.carrier_name == "Carrier C"  # Best balance
        assert "Medium urgency" in reason
        assert "Balanced" in reason or "balance" in reason

    def test_single_quote_returns_same(self):
        """When only one quote, should return it."""
        quotes = [
            ParsedQuote("Carrier A", "standard", 1000.0, 10, "USD", 0.9),
        ]

        selected, reason = compare_quotes(quotes, urgency_score=50)

        assert selected.carrier_name == "Carrier A"
        assert "Only one quote" in reason

    def test_empty_raises_error(self):
        """Empty quotes list should raise ValueError."""
        with pytest.raises(ValueError, match="No quotes to compare"):
            compare_quotes([], urgency_score=50)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
