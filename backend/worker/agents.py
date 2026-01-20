"""
PydanticAI Agents for Supply Chain Risk Assessment.
Uses structured outputs for type-safe agent responses.
"""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.ollama import OllamaProvider
import structlog

from core.models import RiskEvent

logger = structlog.get_logger(__name__)

# Use Ollama's OpenAI-compatible API
# Ollama runs at http://localhost:11434/v1
LLM_MODEL = "qwen2.5-coder:3b"  # Using local Ollama model
OLLAMA_BASE_URL = "http://localhost:11434/v1"


class RiskAssessment(BaseModel):
    """Structured output for risk classification from weather data."""

    risk_type: str = Field(
        description="Type of risk: weather, traffic, strike, congestion, geopolitical, natural_disaster, regulatory, operational"
    )
    severity: str = Field(
        description="Severity level: low, medium, high, critical"
    )
    confidence: float = Field(description="Confidence score 0.0 to 1.0")
    affected_area_description: str = Field(description="Description of affected geographic area")
    start_time: datetime = Field(description="When the risk event starts")
    end_time: datetime = Field(description="When the risk event ends")
    description: str = Field(description="Brief description of the risk")
    recommendation: str = Field(description="Recommended action: monitor, reroute, delay")


class WeatherDataAgent:
    """Agent for analyzing weather data and classifying risks."""

    def __init__(self):
        # Create Ollama provider with custom base URL
        ollama_provider = OllamaProvider(base_url=OLLAMA_BASE_URL)
        # Create model with Ollama provider
        model = OpenAIChatModel(
            model_name=LLM_MODEL,
            provider=ollama_provider,
        )
        self.agent = Agent(
            model,
            output_type=RiskAssessment,
            system_prompt="""
            You are a supply chain risk analyst specializing in weather-related disruptions.
            Analyze the provided weather data and classify any potential risks to transportation.

            Consider:
            - Severe weather warnings (storms, hurricanes, blizzards)
            - Extreme temperatures affecting road conditions
            - Flood warnings or flash flood risks
            - Visibility hazards (fog, dust storms)
            - Wind conditions affecting high-profile vehicles

            Return a detailed risk assessment with geographic scope, timing, and severity.
            If no significant risk exists, indicate "monitor" as the recommendation.
            """,
        )

    async def analyze_weather(
        self,
        location: str,
        weather_data: dict,
        forecast_hours: int = 24,
    ) -> Optional[RiskAssessment]:
        """
        Analyze weather data for a location and return risk assessment.
        """
        prompt = f"""
        Location: {location}
        Forecast Hours: {forecast_hours}

        Weather Data:
        {weather_data}

        Analyze this weather data and identify any transportation risks.
        """

        try:
            result = await self.agent.run(prompt)
            logger.info(
                "weather_analysis_complete",
                location=location,
                risk_type=result.output.risk_type,
                severity=result.output.severity,
            )
            return result.output
        except Exception as e:
            logger.error("weather_analysis_failed", error=str(e), location=location)
            return None


class RiskNormalizer:
    """
    Normalizes various risk signals into structured RiskEvent data.
    Uses LLM to interpret raw signals.
    """

    def __init__(self):
        self.weather_agent = WeatherDataAgent()

    async def process_weather_signal(
        self,
        location: str,
        weather_data: dict,
    ) -> Optional[RiskEvent]:
        """
        Process a weather signal and create a RiskEvent if warranted.
        """
        assessment = await self.weather_agent.analyze_weather(location, weather_data)

        if not assessment:
            return None

        if assessment.recommendation == "monitor":
            logger.info("weather_risk_below_threshold", location=location)
            return None

        # Create RiskEvent from assessment
        # Note: Geometry would be added separately
        risk_event = RiskEvent(
            external_id=f"weather_{location}_{assessment.start_time.isoformat()}",
            type=assessment.risk_type,
            severity=assessment.severity,
            start_time=assessment.start_time,
            end_time=assessment.end_time,
            confidence=assessment.confidence,
            description=assessment.description,
            metadata={
                "location": location,
                "recommendation": assessment.recommendation,
                "area_description": assessment.affected_area_description,
            },
        )

        return risk_event
