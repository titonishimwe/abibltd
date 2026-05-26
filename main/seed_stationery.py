import os
import sys
import django
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'abibltd.settings')
django.setup()

from main.models import StationeryCategory, StationeryProduct

CATEGORIES = [
    {"name": "Writing & Pens", "icon": "bi-pen", "order": 1,
     "description": "Pens, pencils, markers & correction"},
    {"name": "Paper & Notebooks", "icon": "bi-journal-text", "order": 2,
     "description": "Copier paper, notebooks & pads"},
    {"name": "Office Supplies", "icon": "bi-briefcase", "order": 3,
     "description": "Daily desk & office essentials"},
    {"name": "Filing & Storage", "icon": "bi-folder2-open", "order": 4,
     "description": "Files, folders & archive boxes"},
    {"name": "School Materials", "icon": "bi-backpack", "order": 5,
     "description": "Student & classroom supplies"},
    {"name": "Art & Craft", "icon": "bi-palette", "order": 6,
     "description": "Colors, craft paper & creative kits"},
    {"name": "Presentation", "icon": "bi-easel", "order": 7,
     "description": "Flip charts, boards & display"},
    {"name": "Adhesives & Tapes", "icon": "bi-tape", "order": 8,
     "description": "Glue, tape & fasteners"},
    {"name": "Desk Accessories", "icon": "bi-scissors", "order": 9,
     "description": "Staplers, punches & organizers"},
    {"name": "Printing & Toners", "icon": "bi-printer", "order": 10,
     "description": "Printers, toners & consumables"},
    {"name": "Ink & Cartridges", "icon": "bi-droplet", "order": 11,
     "description": "Inkjet & laser cartridges"},
    {"name": "Cleaning & Facility", "icon": "bi-sparkles", "order": 12,
     "description": "Workspace cleaning supplies"},
]

PRODUCTS = [
    # Writing & Pens
    {"cat": "Writing & Pens", "name": "Ballpoint Pens (Blue)", "short": "Box of 50, medium tip",
     "desc": "Smooth-writing ballpoint pens ideal for office and school use.", "price": 5000, "unit_type": "box",
     "image_url": "https://images.unsplash.com/photo-1583485088034-697b5bc54ccd?w=400&q=80"},
    {"cat": "Writing & Pens", "name": "Permanent Markers", "short": "Black, chisel tip, pack of 12",
     "desc": "Bold permanent markers for labels and packaging.", "price": 3500, "unit_type": "pack",
     "image_url": "https://images.unsplash.com/photo-1583485088034-697b5bc54ccd?w=400&q=80"},
    {"cat": "Writing & Pens", "name": "Whiteboard Markers", "short": "Assorted colors, pack of 4",
     "desc": "Low-odor markers for meeting rooms and classrooms.", "price": 2800, "unit_type": "pack",
     "image_url": "https://images.unsplash.com/photo-1583485088034-697b5bc54ccd?w=400&q=80"},
    # Paper & Notebooks
    {"cat": "Paper & Notebooks", "name": "A4 Copier Paper", "short": "500 sheets, 80gsm",
     "desc": "Reliable photocopy paper for printers and copiers.", "price": 5000, "unit_type": "ream",
     "image_url": "https://images.unsplash.com/photo-1595225476474-87563907a212?w=400&q=80"},
    {"cat": "Paper & Notebooks", "name": "A5 Notebooks", "short": "96 pages, ruled",
     "desc": "Hardcover ruled notebooks for students.", "price": 800, "unit_type": "piece",
     "image_url": "https://images.unsplash.com/photo-1579299645229-87a32b904dfa?w=400&q=80"},
    {"cat": "Paper & Notebooks", "name": "Spiral Notebook A4", "short": "200 pages, perforated",
     "desc": "Large spiral notebook for lectures and meetings.", "price": 2500, "unit_type": "piece",
     "image_url": "https://images.unsplash.com/photo-1579299645229-87a32b904dfa?w=400&q=80"},
    # Office Supplies
    {"cat": "Office Supplies", "name": "Sticky Notes", "short": "3×3 in, yellow, pack of 12",
     "desc": "Self-adhesive notes for reminders and planning.", "price": 1200, "unit_type": "pack",
     "image_url": "https://images.unsplash.com/photo-1583485088034-697b5bc54ccd?w=400&q=80"},
    {"cat": "Office Supplies", "name": "Envelope Pack", "short": "C5, 500 units, white",
     "desc": "Standard business envelopes for mailing.", "price": 4500, "unit_type": "pack",
     "image_url": "https://images.unsplash.com/photo-1595225476474-87563907a212?w=400&q=80"},
    # Filing & Storage
    {"cat": "Filing & Storage", "name": "Lever Arch File", "short": "A4, blue, 75mm spine",
     "desc": "Heavy-duty archive file with metal mechanism.", "price": 2500, "unit_type": "piece",
     "image_url": "https://images.unsplash.com/photo-1589828131848-61d1ea1787c9?w=400&q=80"},
    {"cat": "Filing & Storage", "name": "Document Tray", "short": "3-tier, black plastic",
     "desc": "Desktop organizer for incoming and outgoing papers.", "price": 6500, "unit_type": "piece",
     "image_url": "https://images.unsplash.com/photo-1589828131848-61d1ea1787c9?w=400&q=80"},
    # School Materials
    {"cat": "School Materials", "name": "Math Geometry Set", "short": "Metal case, full set",
     "desc": "Compass, protractor, rulers and accessories.", "price": 2000, "unit_type": "box",
     "image_url": "https://images.unsplash.com/photo-1629851606820-205118b76eb1?w=400&q=80"},
    {"cat": "School Materials", "name": "Student Pencil Case", "short": "Zippered, assorted colors",
     "desc": "Durable case for pens and small supplies.", "price": 1500, "unit_type": "piece",
     "image_url": "https://images.unsplash.com/photo-1629851606820-205118b76eb1?w=400&q=80"},
    # Art & Craft
    {"cat": "Art & Craft", "name": "Colored Pencils", "short": "24 colors, pre-sharpened",
     "desc": "Vivid colors for drawing and school projects.", "price": 3200, "unit_type": "box",
     "image_url": "https://images.unsplash.com/photo-1513364776144-60967b0f800f?w=400&q=80"},
    {"cat": "Art & Craft", "name": "Craft Paper Pack", "short": "A4 assorted colors, 100 sheets",
     "desc": "Lightweight colored paper for crafts.", "price": 4000, "unit_type": "pack",
     "image_url": "https://images.unsplash.com/photo-1513364776144-60967b0f800f?w=400&q=80"},
    # Presentation
    {"cat": "Presentation", "name": "Flipchart Pad", "short": "25 sheets, white, perforated",
     "desc": "Standard flipchart paper for workshops.", "price": 6500, "unit_type": "pad",
     "image_url": "https://images.unsplash.com/photo-1552664730-d307ca884978?w=400&q=80"},
    {"cat": "Presentation", "name": "Presentation Pointer", "short": "Laser pointer, USB receiver",
     "desc": "Wireless presenter for meetings and training.", "price": 12000, "unit_type": "piece",
     "image_url": "https://images.unsplash.com/photo-1552664730-d307ca884978?w=400&q=80"},
    # Adhesives & Tapes
    {"cat": "Adhesives & Tapes", "name": "Clear Tape Roll", "short": "48mm × 50m",
     "desc": "General-purpose sealing tape.", "price": 900, "unit_type": "roll",
     "image_url": "https://images.unsplash.com/photo-1583485088034-697b5bc54ccd?w=400&q=80"},
    {"cat": "Adhesives & Tapes", "name": "Glue Stick", "short": "40g, washable, pack of 6",
     "desc": "Non-toxic glue sticks for paper and cardboard.", "price": 2400, "unit_type": "pack",
     "image_url": "https://images.unsplash.com/photo-1583485088034-697b5bc54ccd?w=400&q=80"},
    # Desk Accessories
    {"cat": "Desk Accessories", "name": "Desktop Stapler", "short": "Heavy duty, 100-sheet",
     "desc": "Metal stapler with non-slip base.", "price": 8500, "unit_type": "piece",
     "image_url": "https://images.unsplash.com/photo-1589828131848-61d1ea1787c9?w=400&q=80"},
    {"cat": "Desk Accessories", "name": "Hole Punch", "short": "2-hole, 30 sheets",
     "desc": "Compact punch for filing documents.", "price": 5500, "unit_type": "piece",
     "image_url": "https://images.unsplash.com/photo-1589828131848-61d1ea1787c9?w=400&q=80"},
    # Printing & Toners
    {"cat": "Printing & Toners", "name": "HP LaserJet Toner 85A", "short": "Black, ~1,600 pages",
     "desc": "Original HP toner for crisp monochrome printing.", "price": 15000, "unit_type": "cartridge",
     "image_url": "https://images.unsplash.com/photo-1612815154858-60aa4c59eaa6?w=400&q=80"},
    {"cat": "Printing & Toners", "name": "Printer Paper A3", "short": "500 sheets, 80gsm",
     "desc": "Large-format paper for plans and posters.", "price": 12000, "unit_type": "ream",
     "image_url": "https://images.unsplash.com/photo-1612815154858-60aa4c59eaa6?w=400&q=80"},
    # Ink & Cartridges
    {"cat": "Ink & Cartridges", "name": "Inkjet Cartridge Tri-Color", "short": "Compatible tri-pack",
     "desc": "Color cartridge set for inkjet printers.", "price": 18000, "unit_type": "pack",
     "image_url": "https://images.unsplash.com/photo-1612815154858-60aa4c59eaa6?w=400&q=80"},
    # Cleaning & Facility
    {"cat": "Cleaning & Facility", "name": "Hand Sanitizer", "short": "500ml pump bottle",
     "desc": "Alcohol-based sanitizer for shared workspaces.", "price": 2200, "unit_type": "bottle",
     "image_url": "https://images.unsplash.com/photo-1584438784894-6c5d0b9f4f1e?w=400&q=80"},
    {"cat": "Cleaning & Facility", "name": "Tissue Box", "short": "200 pulls, 10 boxes",
     "desc": "Soft facial tissues for office restrooms.", "price": 15000, "unit_type": "carton",
     "image_url": "https://images.unsplash.com/photo-1584438784894-6c5d0b9f4f1e?w=400&q=80"},
]


def seed():
    print("Seeding stationery categories and products...")
    cats = {}
    for info in CATEGORIES:
        cat, created = StationeryCategory.objects.update_or_create(
            name=info["name"],
            defaults={
                "icon": info["icon"],
                "order": info["order"],
                "description": info.get("description", ""),
            },
        )
        cats[info["name"]] = cat
        print(f"{'Created' if created else 'Updated'} category: {cat.name}")

    for prod in PRODUCTS:
        category = cats[prod["cat"]]
        unit_type = prod["unit_type"]
        _, created = StationeryProduct.objects.update_or_create(
            name=prod["name"],
            category=category,
            defaults={
                "short_description": prod["short"],
                "description": prod["desc"],
                "price": prod["price"],
                "unit_type": unit_type,
                "unit": "",
                "image_url": prod["image_url"],
                "is_available": True,
            },
        )
        print(f"{'Created' if created else 'Updated'} product: {prod['name']}")

    print("Seeding completed.")


if __name__ == '__main__':
    seed()
