"""Huawei Ecosystem Integration Adapters.

All Huawei-specific services (MindSpore, Ascend 310B / Orange Pi AIPro, ModelArts,
IoTDA, Huawei Cloud OBS) sit behind clean interfaces.

HONESTY GUARANTEE:
When Huawei credentials or hardware endpoints are not configured, every adapter
explicitly reports `status: "development_stub"` and `connected: False`.
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, List

from app.core.config import get_settings

settings = get_settings()


class HuaweiAdapterBase(ABC):
    name: str = "huawei_base"

    @abstractmethod
    def status(self) -> Dict[str, Any]:
        ...


class MindSporeInferenceAdapter(HuaweiAdapterBase):
    name = "huawei_mindspore"

    def status(self) -> Dict[str, Any]:
        configured = bool(settings.HUAWEI_MINDSPORE_MODEL_DIR)
        return {
            "service": "Huawei MindSpore / MindSpore Lite",
            "connected": False,  # Requires mindspore runtime + .mindir/.ms artifacts
            "mode": "configured_runtime_pending" if configured else "development_stub",
            "model_dir": settings.HUAWEI_MINDSPORE_MODEL_DIR or None,
            "fallback": "Python Hybrid Physics-ML Adapter (active)",
            "honesty_note": "Running local Python inference adapter because MindSpore native runtime / Ascend NPU is not attached in this environment.",
        }

    def infer(self, model_name: str, features: Dict[str, float]) -> Dict[str, Any]:
        return {
            "adapter": self.name,
            "mode": "development_stub",
            "model_name": model_name,
            "features_received": features,
            "hardware_accelerated": False,
        }


class AscendEdgeGatewayAdapter(HuaweiAdapterBase):
    name = "huawei_ascend_310b_edge"

    def status(self) -> Dict[str, Any]:
        configured = bool(settings.HUAWEI_ASCEND_GATEWAY_URL)
        return {
            "service": "Huawei Ascend 310B / Orange Pi AIPro Edge Gateway",
            "connected": False,
            "mode": "endpoint_configured" if configured else "development_stub",
            "gateway_url": settings.HUAWEI_ASCEND_GATEWAY_URL or None,
            "offline_capabilities": ["local_mindspore_lite_inference", "local_siren_gpio_trigger", "sqlite_store_and_forward"],
            "honesty_note": "Edge gateway daemon package is included under earlyguard/edge/; live Ascend 310B hardware is not attached to this dev server.",
        }

    def trigger_local_siren(self, gateway_code: str, severity: str, language: str = "lhx") -> Dict[str, Any]:
        return {
            "gateway_code": gateway_code,
            "action": "siren_trigger",
            "severity": severity,
            "language": language,
            "delivered": False,
            "mode": "simulated_edge_trigger",
            "note": "Simulated siren trigger recorded (no physical Ascend gateway connected).",
        }


class ModelArtsAdapter(HuaweiAdapterBase):
    name = "huawei_modelarts"

    def status(self) -> Dict[str, Any]:
        has_creds = bool(settings.HUAWEI_MODELARTS_ENDPOINT and settings.HUAWEI_CLOUD_AK and settings.HUAWEI_CLOUD_SK)
        return {
            "service": "Huawei Cloud ModelArts",
            "connected": False,
            "mode": "credentials_present_unverified" if has_creds else "development_stub",
            "endpoint": settings.HUAWEI_MODELARTS_ENDPOINT or None,
            "capabilities": ["model_training_jobs", "mindir_export", "model_version_sync"],
        }


class HuaweiIoTDAAdapter(HuaweiAdapterBase):
    name = "huawei_iotda"

    def status(self) -> Dict[str, Any]:
        has_creds = bool(settings.HUAWEI_IOTDA_ENDPOINT and settings.HUAWEI_CLOUD_AK)
        return {
            "service": "Huawei Cloud IoTDA",
            "connected": False,
            "mode": "credentials_present_unverified" if has_creds else "development_stub",
            "endpoint": settings.HUAWEI_IOTDA_ENDPOINT or None,
            "capabilities": ["mqtt_device_shadow", "sensor_provisioning", "ota_edge_model_push"],
        }


class HuaweiEcosystemRegistry:
    def __init__(self) -> None:
        self.mindspore = MindSporeInferenceAdapter()
        self.ascend_edge = AscendEdgeGatewayAdapter()
        self.modelarts = ModelArtsAdapter()
        self.iotda = HuaweiIoTDAAdapter()

    def all_statuses(self) -> List[Dict[str, Any]]:
        return [
            self.mindspore.status(),
            self.ascend_edge.status(),
            self.modelarts.status(),
            self.iotda.status(),
        ]


huawei_registry = HuaweiEcosystemRegistry()
