"""Seed default media packages & pricing from the original static media page."""


def seed_pricing(apps, schema_editor):
    MediaPricingGroup = apps.get_model('main', 'MediaPricingGroup')
    MediaPricingItem = apps.get_model('main', 'MediaPricingItem')

    def add_group(tab, title, icon, style, header='Includes', footer='', order=0):
        return MediaPricingGroup.objects.create(
            tab=tab,
            title=title,
            header_icon=icon,
            display_style=style,
            table_details_header=header,
            footer_note=footer,
            order=order,
            is_published=True,
        )

    def add_table_item(group, tier, badge, price, details, order):
        MediaPricingItem.objects.create(
            group=group,
            tier_label=tier,
            badge_style=badge,
            price_amount=price,
            details=details,
            book_button_text='Book',
            order=order,
            is_published=True,
        )

    def add_card_item(group, badge, badge_style, title, subtitle, heading, options, btn, order):
        MediaPricingItem.objects.create(
            group=group,
            tier_label=badge,
            badge_style=badge_style,
            title=title,
            details=subtitle,
            options_heading=heading,
            options_text=options,
            book_button_text=btn,
            order=order,
            is_published=True,
        )

    wedding = add_group('wedding', 'OUR WEDDING PACKAGES', 'bi-camera-fill', 'table', order=1)
    for i, (tier, badge, price, details) in enumerate([
        ('Ultimate', 'danger', 1500000, 'Livestreaming, Photos, Full Video, 60pg Book, Frames, 2 Highlights, Documentary'),
        ('Premium', 'primary', 1000000, 'Photos, Full Video, 60pg Book, Frames, 2 Highlights, Documentary'),
        ('Standard', 'info', 800000, 'Photos, Full Video, 30pg Book, Frames, 1 Highlight'),
        ('Classic', 'warning', 500000, 'Photos, Full Video, 320 Album, Frames, 1 Highlight'),
        ('Basic', 'secondary', 300000, 'Photos, 200 Album, Frames, Full Video'),
        ('Entry', 'dark', 150000, 'Photos (no album), Full Video'),
    ]):
        add_table_item(wedding, tier, badge, price, details, i)

    live = add_group(
        'wedding',
        'LIVESTREAMING ONLY',
        'bi-broadcast',
        'table',
        header='Cameras Setup',
        footer='Prices are for one-day events. Extra days require negotiation.',
        order=2,
    )
    for i, (tier, badge, price, details) in enumerate([
        ('Broadcast', 'danger', 1000000, '4 Cameras'),
        ('Professional', 'primary', 600000, '3 Cameras'),
        ('Standard', 'info', 350000, '2 Cameras'),
        ('Basic', 'secondary', 150000, '1 Camera'),
    ]):
        add_table_item(live, tier, badge, price, details, i)

    meetings_opts = (
        'Half-Day (4 hrs)|120,000 Rwf|Photos + 1 Videographer, digital delivery.\n'
        'Full-Day (8 hrs)|200,000 Rwf|Photos + 1 Videographer, highlight clip.\n'
        'Full-Day + Live Stream|400,000 Rwf|Full day coverage, 2-camera live stream, raw videos.'
    )
    parties_opts = (
        'Standard Party|100,000 Rwf|3 hours, professional photography, digital delivery of all edited images.\n'
        'Premium Party|220,000 Rwf|5 hours, photography, 2-minute cinematic highlight reel, 1 large framed photo print.'
    )
    podcast_opts = (
        'Audio Only|30,000 Rwf / Hour|Professional multi-mic audio recording, sound mixing & mastering.\n'
        'Video Podcast (Multi-Cam)|70,000 Rwf / Hour|3-camera 4K setup, studio lighting, live switcher, fully edited episode.\n'
        'Additional|Custom rates|Custom rates for editing, intros/outros and social media clips creation.'
    )

    events = add_group('events', 'Events & Studio', 'bi-calendar-event-fill', 'cards', order=1)
    add_card_item(events, 'Corporate', 'warning', 'Meetings & Events',
                  'Professional coverage for AGMs & Corporate meetings', 'Options:', meetings_opts, 'Book Package', 0)
    add_card_item(events, 'Celebrations', 'primary', 'Birthdays & Parties',
                  'Capture the joy of birthday, graduation, or family celebrations', 'Options:', parties_opts, 'Book Package', 1)
    add_card_item(events, 'Studio', 'danger', 'Podcast in ABIB Studio',
                  'Record inside our soundproof, fully equipped media studio', 'Rates:', podcast_opts, 'Book Studio', 2)

    marketing_opts = (
        'Social Media Ad (30-60s)|150,000 Rwf|Concept script support, 1 shooting session, color grading, fast delivery.\n'
        'Corporate Promo (2-3 min)|400,000 Rwf|Full scripting, professional voiceover, drone footage, motion graphics & full edit.'
    )
    interview_opts = (
        'Standard Interview|80,000 Rwf / Hour|Single camera setup, lapel microphone, professional studio lighting, edited cut.\n'
        'Multi-Angle Interview|150,000 Rwf / Hour|Two-camera setup, premium audio sync, multi-cam editing and grading.'
    )
    film_opts = (
        'Music Video / Creative|From 600,000 Rwf|Full concept direction, cinema-grade camera, advanced lighting & color grading.\n'
        'Documentary Feature|From 900,000 Rwf|Multi-day shooting, scripting, archive integrations, narrative story editing.'
    )

    video = add_group('video', 'Video Production', 'bi-play-btn-fill', 'cards', order=1)
    add_card_item(video, 'Commercial', 'primary', 'Marketing Videos',
                  'Promote your brand, products, or campaigns with high-impact video',
                  'Options:', marketing_opts, 'Book Package', 0)
    add_card_item(video, 'Q&A Shoot', 'success', 'Interviews & Profiles',
                  'Professional talking heads, documentaries, or client testimonials',
                  'Rates:', interview_opts, 'Book Package', 1)
    add_card_item(video, 'Cinematic', 'danger', 'Film Making',
                  'High-end music videos, mini-documentaries, and creative films',
                  'Pricing:', film_opts, 'Inquire Project', 2)
