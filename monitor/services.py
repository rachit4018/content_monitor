from .models import Keyword, ContentItem, Flag
from django.utils import timezone

# --- Scoring Logic ---
def compute_score(keyword_name, content_item):
    kw = keyword_name.lower()
    title = content_item.title.lower()
    body = content_item.body.lower()

    if kw == title or f' {kw} ' in f' {title} ':      # exact match in title
        return 100
    elif kw in title:                                   # partial match in title
        return 70
    elif kw in body:                                    # keyword only in body
        return 40
    return 0

# --- Suppression Logic ---
def should_suppress(flag, content_item):
    """
    Suppress if flag is irrelevant AND content hasn't changed since it was marked irrelevant.
    """
    if flag.status == 'irrelevant':
        if flag.content_snapshot_time and content_item.last_updated <= flag.content_snapshot_time:
            return True
    return False

# --- Main Scan Logic ---
def run_scan(content_items):
    keywords = Keyword.objects.all()
    created, skipped = 0, 0

    for item in content_items:
        for keyword in keywords:
            score = compute_score(keyword.name, item)
            if score == 0:
                continue

            existing_flag = Flag.objects.filter(keyword=keyword, content_item=item).first()

            if existing_flag and should_suppress(existing_flag, item):
                skipped += 1
                continue

            # Create or update the flag
            Flag.objects.update_or_create(
                keyword=keyword,
                content_item=item,
                defaults={
                    'score': score,
                    'status': 'pending',
                    'content_snapshot_time': item.last_updated,
                }
            )
            created += 1

    return {'flags_created_or_updated': created, 'suppressed': skipped}