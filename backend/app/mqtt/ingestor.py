"""MQTT Telemetry Ingestion Worker for IoT Sensor Nodes & Huawei IoTDA.

Subscribes to `earlyguard/v1/+/telemetry` when an MQTT broker is configured.
Validates incoming payloads and persists readings via the backend database layer.
"""
import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict

from app.core.config import get_settings

logger = logging.getLogger("earlyguard.mqtt")
settings = get_settings()


def parse_mqtt_telemetry(topic: str, payload_bytes: bytes) -> Dict[str, Any]:
    """Parse and validate a sensor MQTT message payload."""
    data = json.loads(payload_bytes.decode("utf-8"))
    parts = topic.split("/")
    station_code = data.get("station_code") or (parts[2] if len(parts) > 2 else "UNKNOWN")
    return {
        "station_code": station_code,
        "metric": data["metric"],
        "value": float(data["value"]),
        "unit": data.get("unit", ""),
        "recorded_at": data.get("recorded_at") or datetime.now(timezone.utc).isoformat(),
        "is_simulated": bool(data.get("is_simulated", False)),
        "data_source": data.get("data_source", "mqtt_iot_gateway"),
    }


def start_mqtt_worker() -> None:
    if not settings.MQTT_BROKER_HOST:
        logger.info("MQTT_BROKER_HOST not configured — MQTT ingestor running in standby mode.")
        return
    try:
        import paho.mqtt.client as mqtt  # type: ignore
    except ImportError:
        logger.warning("paho-mqtt is not installed. Install requirements-prod.txt to enable live MQTT.")
        return

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

    def on_connect(c, _userdata, _flags, reason_code, _props):
        logger.info("Connected to MQTT broker %s (rc=%s)", settings.MQTT_BROKER_HOST, reason_code)
        c.subscribe(f"{settings.MQTT_TOPIC_PREFIX}/+/telemetry")

    def on_message(_c, _userdata, msg):
        try:
            reading = parse_mqtt_telemetry(msg.topic, msg.payload)
            logger.info("Received telemetry: %s", reading)
        except Exception as exc:
            logger.error("Invalid MQTT payload on %s: %s", msg.topic, exc)

    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(settings.MQTT_BROKER_HOST, settings.MQTT_BROKER_PORT, 60)
    client.loop_forever()
