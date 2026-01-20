"""
Supply Chain Core Models
Defines the domain models for the Self-Healing Supply Chain Control Tower.
"""
import uuid
from django.db import models
from django.contrib.postgres.fields import ArrayField


class Location(models.Model):
    """Represents a geographic location with city name and coordinates."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    city = models.CharField(max_length=100, db_index=True)
    state = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, default="USA")
    # Store coordinates as JSON for portability: {"type": "Point", "coordinates": [lon, lat]}
    point = models.JSONField(default=dict)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["city"]),
            models.Index(fields=["country"]),
        ]

    def __str__(self) -> str:
        return f"{self.city}, {self.state or self.country}"

    def save(self, *args, **kwargs):
        # Extract lat/lon from point JSON if available
        if self.point and "coordinates" in self.point:
            self.longitude = self.point["coordinates"][0]
            self.latitude = self.point["coordinates"][1]
        super().save(*args, **kwargs)


class Lane(models.Model):
    """Represents a shipping lane between two locations."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    origin = models.ForeignKey(
        Location, related_name="lanes_out", on_delete=models.CASCADE
    )
    destination = models.ForeignKey(
        Location, related_name="lanes_in", on_delete=models.CASCADE
    )
    # Store geometry as JSON: {"type": "LineString", "coordinates": [[lon, lat], ...]}
    geometry = models.JSONField(default=dict)
    base_transit_hours = models.FloatField()
    base_cost = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["is_active"]),
            models.Index(fields=["origin"]),
            models.Index(fields=["destination"]),
        ]

    def __str__(self) -> str:
        return f"{self.origin.city} → {self.destination.city}"


class Shipment(models.Model):
    """Represents an active shipment being tracked."""

    STATUS_CHOICES = [
        ("planned", "Planned"),
        ("in_transit", "In Transit"),
        ("delayed", "Delayed"),
        ("rerouted", "Rerouted"),
        ("delivered", "Delivered"),
    ]

    CARGO_TYPE_CHOICES = [
        ("standard", "Standard"),
        ("hazmat", "Hazardous Materials"),
        ("perishable", "Perishable"),
        ("fragile", "Fragile"),
        ("oversized", "Oversized"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tracking_id = models.CharField(max_length=50, unique=True, db_index=True)
    carrier = models.CharField(max_length=100, blank=True)
    current_plan = ArrayField(
        models.CharField(max_length=50), default=list  # List of Lane IDs
    )
    # Store position as JSON: {"type": "Point", "coordinates": [lon, lat]}
    current_position = models.JSONField(default=dict, null=True, blank=True)
    sla_deadline = models.DateTimeField(db_index=True)
    cargo_type = models.CharField(
        max_length=20, choices=CARGO_TYPE_CHOICES, default="standard"
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="planned")
    priority = models.IntegerField(default=0)  # Higher = more urgent
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["tracking_id"]),
            models.Index(fields=["sla_deadline"]),
        ]
        ordering = ["-priority", "sla_deadline"]

    def __str__(self) -> str:
        return f"{self.tracking_id} ({self.status})"


class RiskEvent(models.Model):
    """Represents a detected risk event (weather, strike, etc.)."""

    SEVERITY_CHOICES = [
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
        ("critical", "Critical"),
    ]

    TYPE_CHOICES = [
        ("weather", "Weather"),
        ("traffic", "Traffic"),
        ("strike", "Labor Strike"),
        ("congestion", "Port Congestion"),
        ("geopolitical", "Geopolitical"),
        ("natural_disaster", "Natural Disaster"),
        ("regulatory", "Regulatory"),
        ("operational", "Operational"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    external_id = models.CharField(max_length=100, unique=True, null=True, blank=True)
    type = models.CharField(max_length=50, choices=TYPE_CHOICES, db_index=True)
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, db_index=True)
    # Store polygon as JSON: {"type": "Polygon", "coordinates": [[[lon, lat], ...]]}
    affected_area = models.JSONField(default=dict)
    start_time = models.DateTimeField(db_index=True)
    end_time = models.DateTimeField()
    confidence = models.FloatField()  # 0.0 - 1.0
    description = models.TextField()
    metadata = models.JSONField(default=dict)  # Additional event data
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["type", "severity"]),
            models.Index(fields=["is_active", "start_time"]),
        ]
        ordering = ["-severity", "-confidence", "-start_time"]

    def __str__(self) -> str:
        return f"{self.type.upper()} - {self.severity} ({self.start_time:%Y-%m-%d})"


class ReroutePlan(models.Model):
    """Represents a proposed reroute plan awaiting approval."""

    STATUS_CHOICES = [
        ("pending_approval", "Pending Approval"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
        ("applied", "Applied"),
        ("expired", "Expired"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE)
    risk_event = models.ForeignKey(
        RiskEvent, on_delete=models.SET_NULL, null=True, blank=True
    )
    original_lanes = ArrayField(models.CharField(max_length=50), default=list)
    new_lanes = ArrayField(models.CharField(max_length=50), default=list)
    cost_uplift_pct = models.FloatField()
    time_impact_hours = models.FloatField(default=0.0)
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending_approval")
    decided_by = models.CharField(max_length=100, blank=True)  # User or "auto"
    decided_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["shipment", "status"]),
        ]
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Plan for {self.shipment.tracking_id} ({self.status})"


class AuditLog(models.Model):
    """Audit trail for all actions taken in the system."""

    ACTION_CHOICES = [
        ("risk_detected", "Risk Detected"),
        ("impact_assessed", "Impact Assessed"),
        ("reroute_planned", "Reroute Planned"),
        ("reroute_approved", "Reroute Approved"),
        ("reroute_rejected", "Reroute Rejected"),
        ("reroute_applied", "Reroute Applied"),
        ("shipment_created", "Shipment Created"),
        ("shipment_updated", "Shipment Updated"),
        ("shipment_delayed", "Shipment Delayed"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE, null=True, blank=True)
    reroute_plan = models.ForeignKey(
        ReroutePlan, on_delete=models.CASCADE, null=True, blank=True
    )
    risk_event = models.ForeignKey(
        RiskEvent, on_delete=models.SET_NULL, null=True, blank=True
    )
    action = models.CharField(max_length=50, choices=ACTION_CHOICES, db_index=True)
    actor = models.CharField(max_length=100, default="system")  # User or "agent"
    payload = models.JSONField(default=dict)  # Full snapshot of state
    message = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        indexes = [
            models.Index(fields=["action", "timestamp"]),
            models.Index(fields=["shipment", "timestamp"]),
        ]
        ordering = ["-timestamp"]

    def __str__(self) -> str:
        return f"{self.action} at {self.timestamp:%Y-%m-%d %H:%M}"


class CarrierQuote(models.Model):
    """Represents a carrier quote received after reroute approval."""

    STATUS_CHOICES = [
        ("pending", "Pending Review"),
        ("selected", "Selected"),
        ("rejected", "Rejected"),
        ("expired", "Expired"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE)
    reroute_plan = models.ForeignKey(
        ReroutePlan, on_delete=models.SET_NULL, null=True, blank=True
    )
    carrier_name = models.CharField(max_length=100)
    carrier_type = models.CharField(
        max_length=50,
        choices=[
            ("express", "Express"),
            ("standard", "Standard"),
            ("economy", "Economy"),
            ("freight", "Freight"),
        ],
        default="standard",
    )
    # Quote file reference (for OCR processing)
    quote_file_name = models.CharField(max_length=255, blank=True)
    quote_text = models.TextField(blank=True)  # Raw extracted text from PDF

    # Extracted data from OCR
    extracted_price = models.DecimalField(max_digits=12, decimal_places=2)
    extracted_eta_days = models.IntegerField()
    currency = models.CharField(max_length=3, default="USD")

    # Trust signals
    confidence_score = models.FloatField(default=1.0)  # OCR confidence
    risk_score = models.IntegerField(default=0)  # Urgency score used for decision

    # Selection state
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    is_recommended = models.BooleanField(default=False)

    # Metadata
    received_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["shipment", "status"]),
            models.Index(fields=["carrier_name"]),
            models.Index(fields=["received_at"]),
        ]
        ordering = ["-is_recommended", "extracted_price"]

    def __str__(self) -> str:
        return f"{self.carrier_name} - ${self.extracted_price} ({self.extracted_eta_days} days)"
