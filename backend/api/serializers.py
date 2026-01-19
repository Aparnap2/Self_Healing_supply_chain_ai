"""
Django REST Framework Serializers for Supply Chain API.
"""
from rest_framework import serializers
from backend.core.models import Location, Lane, Shipment, RiskEvent, ReroutePlan, AuditLog, CarrierQuote


class LocationSerializer(serializers.ModelSerializer):
    """Serializer for Location model."""

    class Meta:
        model = Location
        fields = [
            "id",
            "city",
            "state",
            "country",
            "point",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class LaneSerializer(serializers.ModelSerializer):
    """Serializer for Lane model."""
    origin_details = LocationSerializer(source="origin", read_only=True)
    destination_details = LocationSerializer(source="destination", read_only=True)

    class Meta:
        model = Lane
        fields = [
            "id",
            "origin",
            "origin_details",
            "destination",
            "destination_details",
            "geometry",
            "base_transit_hours",
            "base_cost",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class RiskEventSerializer(serializers.ModelSerializer):
    """Serializer for RiskEvent model."""

    class Meta:
        model = RiskEvent
        fields = [
            "id",
            "external_id",
            "type",
            "severity",
            "affected_area",
            "start_time",
            "end_time",
            "confidence",
            "description",
            "metadata",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class ShipmentSerializer(serializers.ModelSerializer):
    """Serializer for Shipment model."""

    class Meta:
        model = Shipment
        fields = [
            "id",
            "tracking_id",
            "carrier",
            "current_plan",
            "current_position",
            "sla_deadline",
            "cargo_type",
            "status",
            "priority",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class ReroutePlanSerializer(serializers.ModelSerializer):
    """Serializer for ReroutePlan model."""
    shipment_details = ShipmentSerializer(source="shipment", read_only=True)

    class Meta:
        model = ReroutePlan
        fields = [
            "id",
            "shipment",
            "shipment_details",
            "risk_event",
            "original_lanes",
            "new_lanes",
            "cost_uplift_pct",
            "time_impact_hours",
            "reason",
            "status",
            "decided_by",
            "decided_at",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class AuditLogSerializer(serializers.ModelSerializer):
    """Serializer for AuditLog model."""

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "shipment",
            "reroute_plan",
            "risk_event",
            "action",
            "actor",
            "payload",
            "message",
            "timestamp",
        ]
        read_only_fields = ["id", "timestamp"]


class RerouteApprovalSerializer(serializers.Serializer):
    """Serializer for approving/rejecting reroute plans."""
    decision = serializers.ChoiceField(choices=["approved", "rejected"])
    decided_by = serializers.CharField(max_length=100, default="human_operator")
    comment = serializers.CharField(max_length=500, required=False, allow_blank=True)


class CarrierQuoteSerializer(serializers.ModelSerializer):
    """Serializer for CarrierQuote model."""

    class Meta:
        model = CarrierQuote
        fields = [
            "id",
            "shipment",
            "reroute_plan",
            "carrier_name",
            "carrier_type",
            "quote_file_name",
            "extracted_price",
            "extracted_eta_days",
            "currency",
            "confidence_score",
            "risk_score",
            "status",
            "is_recommended",
            "received_at",
            "expires_at",
            "notes",
        ]
        read_only_fields = ["id", "received_at"]


class QuoteComparisonSerializer(serializers.Serializer):
    """Serializer for comparing multiple quotes."""
    quotes = CarrierQuoteSerializer(many=True)
    recommended_id = serializers.UUIDField()
    urgency_score = serializers.IntegerField()
