import os
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import logging

from jinja2 import Environment, FileSystemLoader, select_autoescape

logger = logging.getLogger(__name__)


class EmailTemplateRenderer:
    def __init__(self, template_dir: str = None):
        if template_dir is None:
            template_dir = os.path.join(
                os.path.dirname(os.path.dirname(__file__)), "templates"
            )

        self.env = Environment(
            loader=FileSystemLoader(template_dir),
            autoescape=select_autoescape(["html", "xml"]),
            trim_blocks=True,
            lstrip_blocks=True,
        )

        self.env.filters["time_ago"] = self._time_ago_filter
        self.env.filters["date"] = self._date_filter

    def render_weekly_digest(
        self,
        user_name: str,
        period_start: datetime,
        period_end: datetime,
        stats: Dict[str, int],
        recent_documents: List[Dict[str, Any]] = None,
        top_tags: List[Dict[str, Any]] = None,
        insights: List[Dict[str, str]] = None,
        reminders: List[Dict[str, Any]] = None,
        dashboard_url: str = "https://app.neuravault.com/dashboard",
        settings_url: str = "https://app.neuravault.com/settings",
        unsubscribe_url: str = "https://app.neuravault.com/unsubscribe",
    ) -> str:
        context = {
            "title": f"Hi {user_name}, here's your weekly knowledge digest",
            "period_start": period_start,
            "period_end": period_end,
            "stats": stats,
            "recent_documents": recent_documents or [],
            "top_tags": top_tags or [],
            "insights": insights or [],
            "reminders": reminders or [],
            "dashboard_url": dashboard_url,
            "settings_url": settings_url,
            "unsubscribe_url": unsubscribe_url,
        }

        return self.env.get_template("weekly_digest.html").render(**context)

    def render_monthly_digest(
        self,
        user_name: str,
        month: int,
        year: int,
        stats: Dict[str, Any],
        top_topics: List[Dict[str, Any]] = None,
        activity_timeline: List[Dict[str, str]] = None,
        knowledge_insights: Dict[str, str] = None,
        achievement: Dict[str, str] = None,
        dashboard_url: str = "https://app.neuravault.com/dashboard",
        settings_url: str = "https://app.neuravault.com/settings",
        unsubscribe_url: str = "https://app.neuravault.com/unsubscribe",
    ) -> str:
        month_names = [
            "",
            "January",
            "February",
            "March",
            "April",
            "May",
            "June",
            "July",
            "August",
            "September",
            "October",
            "November",
            "December",
        ]

        context = {
            "title": f"Hi {user_name}, here's your monthly knowledge report",
            "month_name": month_names[month],
            "year": year,
            "stats": stats,
            "top_topics": top_topics or [],
            "activity_timeline": activity_timeline or [],
            "knowledge_insights": knowledge_insights,
            "achievement": achievement,
            "dashboard_url": dashboard_url,
            "settings_url": settings_url,
            "unsubscribe_url": unsubscribe_url,
        }

        return self.env.get_template("monthly_digest.html").render(**context)

    @staticmethod
    def _time_ago_filter(dt: datetime) -> str:
        if isinstance(dt, str):
            return dt

        now = datetime.utcnow()
        delta = now - dt

        if delta.days > 365:
            years = delta.days // 365
            return f"{years} year{'s' if years > 1 else ''} ago"
        elif delta.days > 30:
            months = delta.days // 30
            return f"{months} month{'s' if months > 1 else ''} ago"
        elif delta.days > 0:
            return f"{delta.days} day{'s' if delta.days > 1 else ''} ago"
        elif delta.seconds > 3600:
            hours = delta.seconds // 3600
            return f"{hours} hour{'s' if hours > 1 else ''} ago"
        elif delta.seconds > 60:
            minutes = delta.seconds // 60
            return f"{minutes} minute{'s' if minutes > 1 else ''} ago"
        else:
            return "just now"

    @staticmethod
    def _date_filter(dt: datetime) -> str:
        if isinstance(dt, str):
            return dt
        return dt.strftime("%B %d, %Y")


renderer = EmailTemplateRenderer()
