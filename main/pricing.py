from .models import MediaPricingGroup, MediaPricingItem
from .pricing_config import PRICING_TABS


def build_pricing_tabs():
    """Published pricing groups and items grouped by tab for the media page."""
    groups = (
        MediaPricingGroup.objects.filter(is_published=True)
        .prefetch_related('items')
        .order_by('tab', 'order', 'title')
    )
    groups_by_tab = {t['slug']: [] for t in PRICING_TABS}
    for group in groups:
        published_items = [
            item for item in group.items.all()
            if item.is_published
        ]
        if not published_items:
            continue
        groups_by_tab.setdefault(group.tab, []).append({
            'group': group,
            'items': published_items,
        })

    tabs = []
    for index, tab in enumerate(PRICING_TABS):
        tab_groups = groups_by_tab.get(tab['slug'], [])
        if not tab_groups:
            continue
        tabs.append({
            **tab,
            'pane_id': f"{tab['slug']}-pane",
            'tab_id': f"{tab['slug']}-tab",
            'is_first': len(tabs) == 0,
            'groups': tab_groups,
        })
    return tabs
