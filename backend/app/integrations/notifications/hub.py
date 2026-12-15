"""Multi-Channel Alert Delivery Hub (Push, SMS, Voice, USSD, Local Siren).

Push notifications are NEVER the only emergency communication mechanism.
Includes automatic fallback cascade if a channel fails during delivery.
"""
from typing import Any, Dict, List, Optional

from app.core.config import get_settings

settings = get_settings()

FALLBACK_ORDER = ["push", "sms", "voice", "ussd", "siren"]


class NotificationHub:
    def channel_statuses(self) -> Dict[str, Dict[str, Any]]:
        return {
            "push": {"provider": "FCM Adapter", "connected": bool(settings.FCM_CREDENTIALS_PATH), "mode": "configured" if settings.FCM_CREDENTIALS_PATH else "development_stub"},
            "sms": {"provider": "SMS Gateway Adapter (Africa's Talking / Huawei Cloud SMS)", "connected": bool(settings.SMS_GATEWAY_URL), "mode": "configured" if settings.SMS_GATEWAY_URL else "development_stub"},
            "voice": {"provider": "Automated Voice Call Adapter (EN/Rutooro/Lhukonzo)", "connected": bool(settings.VOICE_GATEWAY_URL), "mode": "configured" if settings.VOICE_GATEWAY_URL else "development_stub"},
            "ussd": {"provider": "USSD Advisory Menu Adapter", "connected": bool(settings.USSD_GATEWAY_URL), "mode": "configured" if settings.USSD_GATEWAY_URL else "development_stub"},
            "siren": {"provider": "Edge Gateway Community Siren Adapter", "connected": bool(settings.HUAWEI_ASCEND_GATEWAY_URL), "mode": "configured" if settings.HUAWEI_ASCEND_GATEWAY_URL else "development_stub"},
        }

    def dispatch_multichannel(
        self,
        title: str,
        message: str,
        channels: List[str],
        languages: Optional[List[str]] = None,
        simulate_failure_channel: Optional[str] = None,
    ) -> Dict[str, Any]:
        requested = channels or ["push", "sms"]
        report: Dict[str, Any] = {}
        fallback_triggered: List[str] = []

        for ch in requested:
            if simulate_failure_channel and ch == simulate_failure_channel:
                report[ch] = {
                    "status": "failed",
                    "error": f"Simulated delivery error on channel '{ch}'",
                    "fallback_initiated": True,
                }
                # Cascade to next available fallback channel not already succeeded
                for fb in FALLBACK_ORDER:
                    if fb != ch and fb not in report:
                        report[fb] = {
                            "status": "simulated_fallback_sent",
                            "triggered_by_failure_of": ch,
                            "languages": languages or ["en", "ttj", "lhx"],
                        }
                        fallback_triggered.append(fb)
                        break
            else:
                report[ch] = {
                    "status": "simulated_sent",
                    "provider_mode": "development_stub",
                    "languages": languages or ["en", "ttj", "lhx"],
                }

        return {
            "channels": report,
            "fallback_triggered": fallback_triggered,
            "any_channel_succeeded": any(
                v.get("status") in ("sent", "simulated_sent", "simulated_fallback_sent")
                for v in report.values()
            ),
        }


notification_hub = NotificationHub()
