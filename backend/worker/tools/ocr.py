"""
OCR Tool for parsing carrier quote PDFs.

For the MVP, this module provides mock OCR functionality.
In production, integrate with docling or similar OCR libraries.
"""
from dataclasses import dataclass
from typing import Optional
import structlog

logger = structlog.get_logger(__name__)


@dataclass
class ParsedQuote:
    """Structured data extracted from a carrier quote PDF."""
    carrier_name: str
    carrier_type: str  # express, standard, economy, freight
    price: float
    eta_days: int
    currency: str = "USD"
    confidence: float = 1.0
    raw_text: str = ""


def parse_quote_pdf(file_path: str, file_content: Optional[bytes] = None) -> ParsedQuote:
    """
    Parse a carrier quote PDF and extract key information.

    For MVP: Uses mock data based on filename patterns.
    Production: Would use docling.DocumentConverter().convert(file_path)

    Args:
        file_path: Path or name of the quote file
        file_content: Raw file content (optional, for production OCR)

    Returns:
        ParsedQuote with extracted data
    """
    logger.info("ocr.reading_file", file=file_path)

    # MVP: Mock extraction based on filename patterns
    # In production, this would process the actual PDF
    file_lower = file_path.lower()

    if "expedited" in file_lower or "express" in file_lower or "dhl" in file_lower:
        return ParsedQuote(
            carrier_name="DHL Express",
            carrier_type="express",
            price=5000.00,
            eta_days=2,
            currency="USD",
            confidence=0.95,
            raw_text=f"MOCK OCR: Expedited quote from DHL Express\nPrice: $5,000.00\nETA: 2 days",
        )
    elif "maersk" in file_lower or "ocean" in file_lower:
        return ParsedQuote(
            carrier_name="Maersk Line",
            carrier_type="standard",
            price=1200.00,
            eta_days=15,
            currency="USD",
            confidence=0.92,
            raw_text=f"MOCK OCR: Ocean freight quote from Maersk\nPrice: $1,200.00\nETA: 15 days",
        )
    elif "fedex" in file_lower or "air" in file_lower:
        return ParsedQuote(
            carrier_name="FedEx",
            carrier_type="express",
            price=4200.00,
            eta_days=3,
            currency="USD",
            confidence=0.94,
            raw_text=f"MOCK OCR: Air freight quote from FedEx\nPrice: $4,200.00\nETA: 3 days",
        )
    elif "ups" in file_lower:
        return ParsedQuote(
            carrier_name="UPS Freight",
            carrier_type="standard",
            price=2800.00,
            eta_days=5,
            currency="USD",
            confidence=0.93,
            raw_text=f"MOCK OCR: Ground quote from UPS\nPrice: $2,800.00\nETA: 5 days",
        )
    elif "usps" in file_lower or "priority" in file_lower:
        return ParsedQuote(
            carrier_name="USPS Priority",
            carrier_type="express",
            price=3500.00,
            eta_days=4,
            currency="USD",
            confidence=0.90,
            raw_text=f"MOCK OCR: Priority mail from USPS\nPrice: $3,500.00\nETA: 4 days",
        )
    else:
        # Default mock quote
        return ParsedQuote(
            carrier_name="Generic Carrier",
            carrier_type="standard",
            price=2500.00,
            eta_days=7,
            currency="USD",
            confidence=0.85,
            raw_text=f"MOCK OCR: Standard quote\nPrice: $2,500.00\nETA: 7 days",
        )


def compare_quotes(quotes: list[ParsedQuote], urgency_score: int) -> tuple[ParsedQuote, str]:
    """
    Compare multiple quotes and select the best one based on urgency.

    Args:
        quotes: List of parsed quotes
        urgency_score: Risk urgency score (0-100). Higher = more urgent.

    Returns:
        Tuple of (selected_quote, reason)
    """
    if not quotes:
        raise ValueError("No quotes to compare")

    if len(quotes) == 1:
        return quotes[0], "Only one quote available"

    if urgency_score > 80:
        # High urgency: prioritize speed
        selected = min(quotes, key=lambda q: q.eta_days)
        reason = f"High urgency (score: {urgency_score}). Selected fastest option."
    elif urgency_score > 50:
        # Medium urgency: balance cost and speed
        # Use a weighted score: cost * 0.4 + eta * 0.6
        best_score = float("inf")
        selected = quotes[0]
        for q in quotes:
            score = (q.price * 0.4) + (q.eta_days * 0.6)
            if score < best_score:
                best_score = score
                selected = q
        reason = f"Medium urgency (score: {urgency_score}). Balanced cost and speed."
    else:
        # Low urgency: prioritize cost
        selected = min(quotes, key=lambda q: q.price)
        reason = f"Low urgency (score: {urgency_score}). Selected cheapest option."

    return selected, reason
