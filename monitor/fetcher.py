from .models import ContentItem
from django.utils.dateparse import parse_datetime

MOCK_DATA = [
    {"title": "Learn Django Fast", "body": "Django is a powerful Python framework", "source": "mock", "last_updated": "2026-03-20T10:00:00Z"},
    {"title": "Cooking Tips", "body": "Best recipes for beginners", "source": "mock", "last_updated": "2026-03-20T10:00:00Z"},
    {"title": "Automation in Python", "body": "Automate tasks with Python scripts", "source": "mock", "last_updated": "2026-03-20T10:00:00Z"},
    {"title": "Building a Data Pipeline", "body": "ETL workflows and data pipeline best practices", "source": "mock", "last_updated": "2026-03-20T10:00:00Z"},
]

def fetch_and_store_content():
    items = []
    for entry in MOCK_DATA:
        obj, _ = ContentItem.objects.update_or_create(
            title=entry['title'],
            source=entry['source'],
            defaults={
                'body': entry['body'],
                'last_updated': parse_datetime(entry['last_updated']),
            }
        )
        items.append(obj)
    return items