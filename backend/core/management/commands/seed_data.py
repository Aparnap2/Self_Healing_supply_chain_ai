"""
Management command to seed the database with sample data.
Creates 20 cities and 60 lanes connecting them.
"""
import random
from datetime import datetime, timedelta
from django.core.management.base import BaseCommand
from backend.core.models import Location, Lane, Shipment, RiskEvent
import structlog

logger = structlog.get_logger(__name__)


# Major US cities with coordinates
CITIES = [
    ("New York", "NY", 40.7128, -74.0060),
    ("Los Angeles", "CA", 34.0522, -118.2437),
    ("Chicago", "IL", 41.8781, -87.6298),
    ("Houston", "TX", 29.7604, -95.3698),
    ("Phoenix", "AZ", 33.4484, -112.0740),
    ("Philadelphia", "PA", 39.9526, -75.1652),
    ("San Antonio", "TX", 29.4241, -98.4936),
    ("San Diego", "CA", 32.7157, -117.1611),
    ("Dallas", "TX", 32.7767, -96.7970),
    ("San Jose", "CA", 37.3382, -121.8863),
    ("Austin", "TX", 30.2672, -97.7431),
    ("Jacksonville", "FL", 30.3322, -81.6557),
    ("Fort Worth", "TX", 32.7555, -97.3308),
    ("Columbus", "OH", 39.9612, -82.9988),
    ("Charlotte", "NC", 35.2271, -80.8431),
    ("Seattle", "WA", 47.6062, -122.3321),
    ("Denver", "CO", 39.7392, -104.9903),
    ("Boston", "MA", 42.3601, -71.0589),
    ("Nashville", "TN", 36.1627, -86.7816),
    ("Detroit", "MI", 42.3314, -83.0458),
    ("Portland", "OR", 45.5152, -122.6784),
    ("Las Vegas", "NV", 36.1699, -115.1398),
    ("Miami", "FL", 25.7617, -80.1918),
    ("Atlanta", "GA", 33.7490, -84.3880),
    ("St. Louis", "MO", 38.6270, -90.1994),
    ("Baltimore", "MD", 39.2904, -76.6122),
    ("Minneapolis", "MN", 44.9778, -93.2650),
    ("Cleveland", "OH", 41.4993, -81.6944),
    ("Salt Lake City", "UT", 40.7608, -111.8910),
    ("Pittsburgh", "PA", 40.4406, -79.9959),
]

CARRIERS = [
    "FedEx",
    "UPS",
    "USPS",
    "DHL",
    "J.B. Hunt",
    "Schneider National",
    "Swift Transportation",
    "XPO Logistics",
    "Knight-Swift",
    "Old Dominion",
]


class Command(BaseCommand):
    help = "Seed the database with sample supply chain data"

    def add_arguments(self, parser):
        parser.add_argument(
            "--cities",
            type=int,
            default=20,
            help="Number of cities to create",
        )
        parser.add_argument(
            "--lanes",
            type=int,
            default=60,
            help="Number of lanes to create",
        )
        parser.add_argument(
            "--shipments",
            type=int,
            default=50,
            help="Number of shipments to create",
        )

    def handle(self, *args, **options):
        num_cities = min(options["cities"], len(CITIES))
        num_lanes = options["lanes"]
        num_shipments = options["shipments"]

        self.stdout.write(f"Seeding {num_cities} cities, {num_lanes} lanes, {num_shipments} shipments...")

        # Create cities
        locations = self.create_locations(num_cities)

        # Create lanes
        self.create_lanes(locations, num_lanes)

        # Create shipments
        self.create_shipments(num_shipments)

        self.stdout.write(self.style.SUCCESS("Seeding complete!"))

    def create_locations(self, count: int) -> list:
        """Create sample locations."""
        locations = []

        for i in range(count):
            city, state, lat, lon = CITIES[i]
            # Store as GeoJSON Point
            point = {"type": "Point", "coordinates": [lon, lat]}

            location, created = Location.objects.get_or_create(
                city=city,
                state=state,
                defaults={
                    "point": point,
                    "latitude": lat,
                    "longitude": lon,
                    "country": "USA",
                },
            )
            locations.append(location)

            if created:
                self.stdout.write(f"  Created: {city}, {state}")

        return locations

    def create_lanes(self, locations: list, count: int) -> None:
        """Create sample lanes between cities."""
        created = 0
        attempts = 0
        max_attempts = count * 3

        while created < count and attempts < max_attempts:
            attempts += 1

            # Random origin and destination
            origin = random.choice(locations)
            destination = random.choice(locations)

            if origin.id == destination.id:
                continue

            # Check if lane already exists
            existing = Lane.objects.filter(
                origin=origin,
                destination=destination,
            ).exists()

            if existing:
                continue

            # Create line geometry as GeoJSON LineString
            line = {
                "type": "LineString",
                "coordinates": [
                    [origin.longitude, origin.latitude],
                    [destination.longitude, destination.latitude],
                ],
            }

            # Random cost and transit time based on approximate distance
            base_cost = random.randint(500, 3000)
            transit_hours = random.randint(4, 72)

            Lane.objects.create(
                origin=origin,
                destination=destination,
                geometry=line,
                base_transit_hours=transit_hours,
                base_cost=base_cost,
                is_active=True,
            )
            created += 1
            self.stdout.write(f"  Created lane: {origin.city} -> {destination.city}")

    def create_shipments(self, count: int) -> None:
        """Create sample shipments."""
        lanes = list(Lane.objects.all())
        if not lanes:
            self.stdout.write(self.style.WARNING("No lanes available for shipments"))
            return

        for i in range(count):
            # Create a random route
            route_length = random.randint(2, 5)
            route = random.sample(lanes, min(route_length, len(lanes)))

            tracking_id = f"SHIP-{random.randint(10000, 99999)}"
            sla_deadline = datetime.now() + timedelta(days=random.randint(1, 7))

            shipment, created = Shipment.objects.get_or_create(
                tracking_id=tracking_id,
                defaults={
                    "carrier": random.choice(CARRIERS),
                    "current_plan": [str(l.id) for l in route],
                    "sla_deadline": sla_deadline,
                    "cargo_type": random.choice(["standard", "hazmat", "perishable", "fragile"]),
                    "status": random.choice(["planned", "in_transit", "delayed"]),
                    "priority": random.randint(0, 10),
                },
            )

            if created:
                self.stdout.write(f"  Created shipment: {tracking_id}")
