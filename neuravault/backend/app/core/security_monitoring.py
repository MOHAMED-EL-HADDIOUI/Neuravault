"""
Security Event Monitoring System

Centralized security event logging and alerting for:
- Failed login attempts
- CSRF violations
- Rate limit violations
- Suspicious file uploads
- API key usage spikes
"""
import logging
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from collections import defaultdict
from enum import Enum

logger = logging.getLogger(__name__)


class SecurityEventType(str, Enum):
    """Types of security events to monitor."""
    FAILED_LOGIN = "failed_login"
    CSRF_VIOLATION = "csrf_violation"
    RATE_LIMIT_HIT = "rate_limit_hit"
    SUSPICIOUS_UPLOAD = "suspicious_upload"
    INVALID_TOKEN = "invalid_token"
    UNAUTHORIZED_ACCESS = "unauthorized_access"
    SQL_INJECTION_ATTEMPT = "sql_injection_attempt"
    XSS_ATTEMPT = "xss_attempt"
    SSRF_ATTEMPT = "ssrf_attempt"
    BRUTE_FORCE_ATTEMPT = "brute_force_attempt"


class SecurityMonitor:
    """
    Centralized security event monitoring and alerting.

    Features:
    - Event logging with structured data
    - Threshold-based alerting
    - Time-windowed event tracking
    - Automatic cleanup of old events
    """

    def __init__(self):
        self.events: Dict[str, list] = defaultdict(list)
        self.alert_thresholds = {
            SecurityEventType.FAILED_LOGIN: 5,  # 5 failures in 5 minutes
            SecurityEventType.CSRF_VIOLATION: 3,
            SecurityEventType.RATE_LIMIT_HIT: 10,
            SecurityEventType.SUSPICIOUS_UPLOAD: 1,
            SecurityEventType.BRUTE_FORCE_ATTEMPT: 3,
            SecurityEventType.SQL_INJECTION_ATTEMPT: 1,
            SecurityEventType.XSS_ATTEMPT: 1,
            SecurityEventType.SSRF_ATTEMPT: 1,
        }
        self.alert_window_minutes = 5
        self.last_cleanup = datetime.utcnow()

    def log_event(
        self,
        event_type: SecurityEventType,
        details: Dict[str, Any],
        severity: str = "warning"
    ):
        """
        Log a security event with structured data.

        Args:
            event_type: Type of security event
            details: Event details (IP, user, action, etc.)
            severity: Log severity (info, warning, error, critical)
        """
        event = {
            "timestamp": datetime.utcnow(),
            "type": event_type.value,
            "details": details,
            "severity": severity
        }

        # Store event
        self.events[event_type.value].append(event)

        # Log to structured logger
        log_method = getattr(logger, severity, logger.warning)
        log_method(
            f"security_event type={event_type.value}",
            extra={
                "security_event": event,
                "event_type": event_type.value,
                **details
            }
        )

        # Check if alert threshold exceeded
        self._check_alert_threshold(event_type)

        # Periodic cleanup
        self._cleanup_old_events()

    def _check_alert_threshold(self, event_type: SecurityEventType):
        """Check if event threshold exceeded and send alert."""
        threshold = self.alert_thresholds.get(event_type, 999)
        cutoff_time = datetime.utcnow() - timedelta(minutes=self.alert_window_minutes)

        recent_events = [
            e for e in self.events[event_type.value]
            if e["timestamp"] > cutoff_time
        ]

        if len(recent_events) >= threshold:
            self._send_alert(event_type, len(recent_events), recent_events)

    def _send_alert(
        self,
        event_type: SecurityEventType,
        count: int,
        recent_events: list
    ):
        """
        Send security alert for threshold violation.

        In production, integrate with:
        - PagerDuty for critical alerts
        - Slack for team notifications
        - Email for security team
        """
        # Extract unique IPs from recent events
        unique_ips = set(
            e["details"].get("ip", "unknown")
            for e in recent_events
        )

        alert_data = {
            "alert_type": event_type.value,
            "event_count": count,
            "time_window": f"{self.alert_window_minutes} minutes",
            "unique_ips": list(unique_ips),
            "threshold": self.alert_thresholds.get(event_type, 0)
        }

        logger.critical(
            f"🚨 SECURITY ALERT: {event_type.value} threshold exceeded",
            extra=alert_data
        )

        # TODO: Integrate with alerting systems
        # - Send to PagerDuty for critical events
        # - Post to Slack security channel
        # - Send email to security team
        # - Create incident ticket

    def _cleanup_old_events(self):
        """Remove events older than 1 hour to prevent memory growth."""
        now = datetime.utcnow()

        # Only cleanup every 10 minutes
        if (now - self.last_cleanup).total_seconds() < 600:
            return

        cutoff_time = now - timedelta(hours=1)

        for event_type in list(self.events.keys()):
            self.events[event_type] = [
                e for e in self.events[event_type]
                if e["timestamp"] > cutoff_time
            ]

            # Remove empty lists
            if not self.events[event_type]:
                del self.events[event_type]

        self.last_cleanup = now

    def get_recent_events(
        self,
        event_type: Optional[SecurityEventType] = None,
        minutes: int = 60
    ) -> list:
        """
        Get recent security events for analysis.

        Args:
            event_type: Filter by event type (None = all types)
            minutes: Time window in minutes

        Returns:
            List of recent events
        """
        cutoff_time = datetime.utcnow() - timedelta(minutes=minutes)

        if event_type:
            return [
                e for e in self.events.get(event_type.value, [])
                if e["timestamp"] > cutoff_time
            ]

        # Return all events
        all_events = []
        for events_list in self.events.values():
            all_events.extend([
                e for e in events_list
                if e["timestamp"] > cutoff_time
            ])

        return sorted(all_events, key=lambda x: x["timestamp"], reverse=True)

    def get_statistics(self, minutes: int = 60) -> Dict[str, Any]:
        """
        Get security event statistics for the specified time window.

        Returns:
            Dictionary with event counts by type
        """
        cutoff_time = datetime.utcnow() - timedelta(minutes=minutes)
        stats = {}

        for event_type, events_list in self.events.items():
            recent = [e for e in events_list if e["timestamp"] > cutoff_time]
            if recent:
                stats[event_type] = {
                    "count": len(recent),
                    "unique_ips": len(set(
                        e["details"].get("ip", "unknown")
                        for e in recent
                    ))
                }

        return stats


# Global security monitor instance
security_monitor = SecurityMonitor()
