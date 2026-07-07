import re
from dataclasses import dataclass

from app.core.settings import get_settings


@dataclass
class StructuredExtraction:
    category: str
    summary: str
    amount: str | None
    due_date: str | None
    tags: list[str]
    reminder_title: str | None

    def to_dict(self) -> dict:
        return {
            "category": self.category,
            "summary": self.summary,
            "amount": self.amount,
            "due_date": self.due_date,
            "tags": self.tags,
            "reminder_title": self.reminder_title,
        }


class AIService:
    def __init__(self):
        self.settings = get_settings()

    def analyze(self, title: str, content: str) -> StructuredExtraction:
        normalized = f"{title}\n{content}".lower()
        amount_match = re.search(r"(\$?\d+[.,]?\d*)", content)
        due_date_match = re.search(r"(20\d{2}-\d{2}-\d{2})", content)

        if "bill" in normalized or "amount due" in normalized:
            category = "bill"
            tags = ["finance", "payment"]
        elif "delivery" in normalized or "tracking" in normalized or "package" in normalized:
            category = "courier"
            tags = ["logistics"]
        elif "renew" in normalized or "subscription" in normalized:
            category = "subscription"
            tags = ["subscription", "renewal"]
        else:
            category = "general"
            tags = ["general"]

        return StructuredExtraction(
            category=category,
            summary=content[:180],
            amount=amount_match.group(1) if amount_match else None,
            due_date=due_date_match.group(1) if due_date_match else None,
            tags=tags,
            reminder_title=f"Follow up: {title}" if due_date_match else None,
        )
