"""Contact form helpers — WhatsApp notification text for ABIB staff."""
import urllib.parse

from .whatsapp import (
    CONTACT_SUBJECT_ROUTES,
    build_whatsapp_url,
    normalize_whatsapp_number,
)


CONTACT_SUBJECT_CHOICES = [
    ('stationery', 'Stationery Inquiry'),
    ('media', 'Media Booking'),
    ('it_training', 'IT Training'),
    ('bulk_quote', 'Bulk Order Quote'),
    ('other', 'Other'),
]


def normalize_phone(phone):
    """Backward-compatible alias for centralized normalization."""
    return normalize_whatsapp_number(phone)


def build_inquiry_whatsapp_text(inquiry):
    """Pre-filled message to ABIB company WhatsApp (staff notification)."""
    subject_label = inquiry.get_subject_display()
    lines = [
        '📩 New website inquiry',
        f'Name: {inquiry.name}',
    ]
    if inquiry.phone:
        lines.append(f'Phone: {inquiry.phone}')
    if inquiry.email:
        lines.append(f'Email: {inquiry.email}')
    lines.append(f'Subject: {subject_label}')
    lines.append(f'Message: {inquiry.message}')
    lines.append(f'Ref: Contact #{inquiry.id}')
    return '\n'.join(lines)


def build_company_whatsapp_url(inquiry):
    text = build_inquiry_whatsapp_text(inquiry)
    route = CONTACT_SUBJECT_ROUTES.get(inquiry.subject)
    return build_whatsapp_url(text, route=route)


def build_reply_whatsapp_url(inquiry):
    """Open chat with the client (if phone provided)."""
    phone = normalize_phone(inquiry.phone)
    if not phone:
        return build_company_whatsapp_url(inquiry)
    text = (
        f"Hello {inquiry.name}, thank you for contacting ABIB Ltd "
        f"regarding your {inquiry.get_subject_display()} inquiry. "
    )
    return f"https://wa.me/{phone}?text={urllib.parse.quote(text)}"
