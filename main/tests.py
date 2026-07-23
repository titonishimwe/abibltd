"""Pre-deployment smoke tests: pages, cart/quotation flow, contact form, dashboard CRUD."""
import json

from django.contrib.auth.models import User
from django.test import TestCase, Client
from django.urls import reverse

from .models import (
    StationeryCategory,
    StationeryProduct,
    Customer,
    Quotation,
    QuotationItem,
    GalleryItem,
    MediaPricingGroup,
    MediaPricingItem,
    ContactMessage,
    CompanyDivision,
    WhatsAppEndpoint,
    SiteSettings,
)
from .contact_messages import build_company_whatsapp_url
from .whatsapp import resolve_whatsapp_number


class BaseData(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = StationeryCategory.objects.create(
            name='Paper & Notebooks', slug='paper-notebooks', icon='bi-journal'
        )
        cls.product = StationeryProduct.objects.create(
            category=cls.category,
            name='Test Notebook',
            short_description='96 pages',
            price=2500,
            cost_price=1800,
            stock_quantity=50,
            unit_type='piece',
        )
        cls.gallery_item = GalleryItem.objects.create(
            title='Test Shoot',
            category='photography',
            is_published=True,
        )
        cls.pricing_group = MediaPricingGroup.objects.create(
            tab='wedding', title='Wedding Packages', display_style='table', is_published=True
        )
        cls.pricing_item = MediaPricingItem.objects.create(
            group=cls.pricing_group,
            title='Basic',
            price_amount=100000,
            is_published=True,
        )
        cls.division = CompanyDivision.objects.create(
            title='ABIB Supplies', subtitle='Office materials', is_published=True
        )
        cls.staff = User.objects.create_user(
            username='manager', password='testpass123', is_staff=True
        )


class PublicPagesTest(BaseData):
    def test_public_pages_render(self):
        pages = ['home', 'about', 'stationery', 'media', 'gallery', 'tech', 'contact',
                 'login']
        for name in pages:
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200, f'{name} page failed')

    def test_register_is_staff_only(self):
        # Anonymous visitors are redirected away (only managers may register users)
        response = self.client.get(reverse('register'))
        self.assertEqual(response.status_code, 302)

        self.client.login(username='manager', password='testpass123')
        response = self.client.get(reverse('register'))
        self.assertEqual(response.status_code, 200)

    def test_home_shows_divisions(self):
        response = self.client.get(reverse('home'))
        self.assertContains(response, 'ABIB Supplies')

    def test_gallery_lists_published_items(self):
        response = self.client.get(reverse('gallery'))
        self.assertContains(response, 'Test Shoot')

    def test_media_shows_pricing(self):
        response = self.client.get(reverse('media'))
        self.assertContains(response, 'Wedding Packages')

    def test_stationery_lists_product(self):
        response = self.client.get(reverse('stationery'))
        self.assertContains(response, 'Test Notebook')

    def test_stationery_detail_api(self):
        response = self.client.get(reverse('stationery_detail_api', args=[self.product.id]))
        data = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['name'], 'Test Notebook')
        self.assertEqual(data['price'], 2500)


class PaginationTest(BaseData):
    def test_shop_products_are_paginated(self):
        for index in range(25):
            StationeryProduct.objects.create(
                category=self.category,
                name=f'Pagination Product {index:02d}',
                short_description='Pagination test',
                price=1000 + index,
            )

        response = self.client.get(reverse('stationery'))
        self.assertEqual(response.context['products_page'].paginator.count, 26)
        self.assertEqual(len(response.context['products_page']), 24)
        self.assertContains(response, 'catalog_page=2')

    def test_gallery_is_paginated_and_category_filter_is_server_side(self):
        initial_count = GalleryItem.objects.filter(is_published=True).count()
        for index in range(24):
            GalleryItem.objects.create(
                title=f'Gallery Item {index:02d}',
                category='photography',
                is_published=True,
            )
        GalleryItem.objects.create(
            title='Video Only',
            category='videography',
            is_published=True,
        )

        response = self.client.get(reverse('gallery'))
        self.assertEqual(response.context['gallery_page'].paginator.count, initial_count + 25)
        self.assertContains(response, 'gallery_page=2')

        response = self.client.get(reverse('gallery'), {'gallery_category': 'videography'})
        self.assertGreaterEqual(response.context['gallery_page'].paginator.count, 1)
        self.assertContains(response, 'Video Only')
        self.assertNotContains(response, 'Test Shoot')

    def test_dashboard_contact_messages_are_paginated(self):
        for index in range(16):
            ContactMessage.objects.create(
                name=f'Contact {index:02d}',
                message='Pagination test',
            )

        self.client.login(username='manager', password='testpass123')
        response = self.client.get(reverse('admin_dashboard'))
        page = response.context['contact_messages_page']
        self.assertEqual(page.paginator.count, 16)
        self.assertEqual(len(page), 15)
        self.assertContains(response, 'contact_page=2')

        response = self.client.get(
            reverse('admin_dashboard'),
            {'contact_q': 'Contact 00'},
        )
        self.assertEqual(response.context['contact_messages_page'].paginator.count, 1)
        self.assertContains(response, 'Contact 00')
        self.assertNotContains(response, 'Contact 01')


class CartAndQuotationTest(BaseData):
    def _add_to_cart(self, quantity=2):
        return self.client.post(
            reverse('cart_add_ajax'),
            data=json.dumps({'product_id': self.product.id, 'quantity': quantity}),
            content_type='application/json',
        )

    def test_cart_add_update_clear(self):
        response = self._add_to_cart()
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])
        self.assertEqual(response.json()['cart_count'], 2)

        response = self.client.post(
            reverse('cart_update_ajax'),
            data=json.dumps({'product_id': self.product.id, 'action': 'increase'}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)

        response = self.client.post(reverse('cart_clear_ajax'))
        self.assertEqual(response.status_code, 200)

    def test_quotation_request_creates_record(self):
        self._add_to_cart(quantity=3)
        response = self.client.post(
            reverse('request_quotation_ajax'),
            data=json.dumps({
                'name': 'John Client',
                'whatsapp_number': '250788000000',
                'email': 'client@example.com',
            }),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertTrue(response.json()['success'])
        quote = Quotation.objects.latest('created_at')
        self.assertEqual(quote.name, 'John Client')
        self.assertEqual(quote.total_amount, 3 * 2500)
        self.assertEqual(quote.items.count(), 1)
        self.assertRegex(quote.quote_number, r'^ABIB-Q-\d{4}-\d{5}$')
        self.assertIsNotNone(quote.customer)
        self.assertEqual(Customer.objects.count(), 1)

        item = quote.items.get()
        item.quantity = 4
        item.save()
        self.assertEqual(quote.total_amount, 4 * 2500)

    def test_repeat_customer_is_reused_across_quotations(self):
        for name in ('John Client', 'John Updated'):
            self._add_to_cart()
            response = self.client.post(
                reverse('request_quotation_ajax'),
                data=json.dumps({
                    'name': name,
                    'whatsapp_number': '0788000000',
                    'email': 'client@example.com',
                }),
                content_type='application/json',
            )
            self.assertEqual(response.status_code, 200, response.content)

        self.assertEqual(Customer.objects.count(), 1)
        customer = Customer.objects.get()
        self.assertEqual(customer.quotations.count(), 2)
        self.assertEqual(customer.name, 'John Updated')
        self.assertEqual(
            list(customer.quotations.order_by('created_at').values_list('name', flat=True)),
            ['John Client', 'John Updated'],
        )

    def test_quotation_requires_cart(self):
        response = self.client.post(
            reverse('request_quotation_ajax'),
            data=json.dumps({'name': 'X', 'whatsapp_number': '250788000000'}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)

    def test_quotation_preview_renders_with_cart(self):
        self._add_to_cart()
        response = self.client.get(reverse('quotation_preview'))
        self.assertEqual(response.status_code, 200)


class ContactFormTest(BaseData):
    def test_contact_submit_valid(self):
        response = self.client.post(reverse('contact_submit'), {
            'name': 'Jane Visitor',
            'email': 'jane@example.com',
            'phone': '0788123456',
            'subject': 'stationery',
            'message': 'I need 100 notebooks.',
        })
        self.assertEqual(response.status_code, 200, response.content)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn('wa.me', data['whatsapp_url'])
        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_contact_submit_invalid(self):
        response = self.client.post(reverse('contact_submit'), {'name': ''})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()['success'])


class DashboardAccessTest(BaseData):
    def test_dashboard_requires_login(self):
        response = self.client.get(reverse('admin_dashboard'))
        self.assertEqual(response.status_code, 302)

    def test_dashboard_renders_for_staff(self):
        self.client.login(username='manager', password='testpass123')
        response = self.client.get(reverse('admin_dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Total Cost')
        self.assertContains(response, 'Total Selling')
        self.assertContains(response, 'Profit')

    def test_dashboard_inventory_totals(self):
        self.client.login(username='manager', password='testpass123')
        response = self.client.get(reverse('admin_dashboard'))
        # 50 units: cost 50*1800=90000, selling 50*2500=125000, profit 35000
        self.assertEqual(response.context['total_cost'], 90000)
        self.assertEqual(response.context['total_selling'], 125000)
        self.assertEqual(response.context['total_profit'], 35000)

    def test_all_sales_statuses_can_be_set(self):
        self.client.login(username='manager', password='testpass123')
        quote = Quotation.objects.create(
            name='Status Client',
            whatsapp_number='250788111111',
        )
        for status, label in Quotation.STATUS_CHOICES:
            with self.subTest(status=status):
                response = self.client.post(
                    reverse('update_quotation_status_ajax', args=[quote.id]),
                    data=json.dumps({'status': status}),
                    content_type='application/json',
                )
                self.assertEqual(response.status_code, 200, response.content)
                self.assertEqual(response.json()['status_label'], label)


class DashboardQuotationCrudTest(BaseData):
    def setUp(self):
        self.client.login(username='manager', password='testpass123')
        self.customer = Customer.objects.create(
            name='Original Client',
            whatsapp_number='250788111111',
            email='original@example.com',
        )
        self.quote = Quotation.objects.create(
            customer=self.customer,
            name='Original Client',
            whatsapp_number='250788111111',
            email='original@example.com',
        )
        QuotationItem.objects.create(
            quotation=self.quote,
            product=self.product,
            product_name=self.product.name,
            unit_type='piece',
            unit_label='Piece',
            price=2500,
            quantity=2,
        )

    def test_quotation_detail(self):
        response = self.client.get(
            reverse('quotation_detail_dashboard_ajax', args=[self.quote.id])
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['quotation']['quote_number'], self.quote.quote_number)
        self.assertEqual(response.json()['quotation']['total_amount'], 5000)

    def test_quotation_update(self):
        response = self.client.post(
            reverse('quotation_update_ajax', args=[self.quote.id]),
            {
                'name': 'Updated Client',
                'client_tin': '123456789',
                'whatsapp_number': '0788222333',
                'email': 'updated@example.com',
                'notes': 'Deliver to Kigali.',
            },
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.quote.refresh_from_db()
        self.assertEqual(self.quote.name, 'Updated Client')
        self.assertEqual(self.quote.whatsapp_number, '250788222333')
        self.assertEqual(self.quote.customer.whatsapp_number, '250788222333')
        self.assertEqual(self.quote.total_amount, 5000)

    def test_quotation_delete_cascades_items(self):
        item_id = self.quote.items.get().id
        response = self.client.post(
            reverse('quotation_delete_ajax', args=[self.quote.id])
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertFalse(Quotation.objects.filter(id=self.quote.id).exists())
        self.assertFalse(QuotationItem.objects.filter(id=item_id).exists())


class DashboardProductCrudTest(BaseData):
    def setUp(self):
        self.client = Client()
        self.client.login(username='manager', password='testpass123')

    def test_category_create_update_delete(self):
        response = self.client.post(reverse('category_create_ajax'), {
            'name': 'Writing Tools',
            'icon': 'bi-pencil',
            'description': 'Pens and markers',
            'order': 2,
        })
        self.assertEqual(response.status_code, 200, response.content)
        data = response.json()
        self.assertTrue(data['success'])
        category = StationeryCategory.objects.get(name='Writing Tools')
        self.assertEqual(category.icon, 'bi-pencil')
        self.assertEqual(category.slug, 'writing-tools')

        response = self.client.post(reverse('category_update_ajax', args=[category.id]), {
            'name': 'Writing Tools Updated',
            'icon': 'bi-pen',
            'description': 'Updated description',
            'order': 5,
        })
        self.assertEqual(response.status_code, 200, response.content)
        category.refresh_from_db()
        self.assertEqual(category.name, 'Writing Tools Updated')
        self.assertEqual(category.order, 5)

        response = self.client.post(reverse('category_delete_ajax', args=[category.id]))
        self.assertEqual(response.status_code, 200, response.content)
        self.assertFalse(StationeryCategory.objects.filter(id=category.id).exists())

    def test_category_delete_blocked_when_products_exist(self):
        response = self.client.post(reverse('category_delete_ajax', args=[self.category.id]))
        self.assertEqual(response.status_code, 400)
        self.assertTrue(StationeryCategory.objects.filter(id=self.category.id).exists())

    def test_category_duplicate_name_rejected(self):
        response = self.client.post(reverse('category_create_ajax'), {
            'name': self.category.name,
            'icon': 'bi-folder',
            'order': 0,
        })
        self.assertEqual(response.status_code, 400)

    def test_product_create_with_cost_and_stock(self):
        response = self.client.post(reverse('product_create_ajax'), {
            'category': self.category.id,
            'name': 'New Pen',
            'short_description': 'Blue ink',
            'description': '',
            'price': 500,
            'cost_price': 300,
            'stock_quantity': 120,
            'unit_type': 'piece',
            'image_url': '',
            'is_available': 'on',
        })
        self.assertEqual(response.status_code, 200, response.content)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertEqual(data['product']['cost_price'], 300)
        self.assertEqual(data['product']['stock_quantity'], 120)

    def test_product_whatsapp_defaults_to_admin(self):
        self.assertEqual(
            self.product.get_order_whatsapp_number(),
            SiteSettings.load().contact_whatsapp,
        )
        self.product.whatsapp_number = '0788123456'
        self.product.save()
        self.assertEqual(self.product.get_order_whatsapp_number(), '250788123456')
        self.assertIn('wa.me/250788123456', self.product.get_order_whatsapp_url())

    def test_product_create_with_custom_whatsapp(self):
        response = self.client.post(reverse('product_create_ajax'), {
            'category': self.category.id,
            'name': 'Vendor Item',
            'short_description': 'Sold by partner',
            'price': 1000,
            'unit_type': 'piece',
            'whatsapp_number': '0788999888',
            'is_available': 'on',
        })
        self.assertEqual(response.status_code, 200, response.content)
        product = StationeryProduct.objects.get(name='Vendor Item')
        self.assertEqual(product.whatsapp_number, '250788999888')
        self.assertEqual(product.get_order_whatsapp_number(), '250788999888')

    def test_product_create_without_cost_stock_defaults_zero(self):
        response = self.client.post(reverse('product_create_ajax'), {
            'category': self.category.id,
            'name': 'Legacy Item',
            'short_description': 'No cost given',
            'price': 900,
            'unit_type': 'piece',
            'is_available': 'on',
        })
        self.assertEqual(response.status_code, 200, response.content)
        product = StationeryProduct.objects.get(name='Legacy Item')
        self.assertEqual(product.cost_price, 0)
        self.assertEqual(product.stock_quantity, 0)

    def test_product_update(self):
        response = self.client.post(
            reverse('product_update_ajax', args=[self.product.id]),
            {
                'category': self.category.id,
                'name': 'Test Notebook Updated',
                'short_description': '96 pages',
                'price': 2600,
                'cost_price': 1900,
                'stock_quantity': 40,
                'unit_type': 'piece',
                'is_available': 'on',
            },
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.product.refresh_from_db()
        self.assertEqual(self.product.price, 2600)
        self.assertEqual(self.product.cost_price, 1900)
        self.assertEqual(self.product.stock_quantity, 40)

    def test_product_detail_includes_new_fields(self):
        response = self.client.get(
            reverse('product_detail_dashboard_ajax', args=[self.product.id])
        )
        data = response.json()['product']
        self.assertEqual(data['cost_price'], 1800)
        self.assertEqual(data['stock_quantity'], 50)

    def test_product_toggle_and_delete(self):
        response = self.client.post(
            reverse('toggle_product_availability_ajax', args=[self.product.id])
        )
        self.assertEqual(response.status_code, 200)
        self.product.refresh_from_db()
        self.assertFalse(self.product.is_available)

        response = self.client.post(
            reverse('product_delete_ajax', args=[self.product.id])
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(StationeryProduct.objects.filter(id=self.product.id).exists())

    def test_products_bulk_hide_show_and_delete(self):
        second = StationeryProduct.objects.create(
            category=self.category,
            name='Bulk Mate',
            short_description='Pair item',
            price=750,
            is_available=True,
        )
        hide = self.client.post(
            reverse('products_bulk_ajax'),
            data=json.dumps({
                'action': 'make_hidden',
                'product_ids': [self.product.id, second.id],
            }),
            content_type='application/json',
        )
        self.assertEqual(hide.status_code, 200, hide.content)
        self.assertTrue(hide.json()['success'])
        self.product.refresh_from_db()
        second.refresh_from_db()
        self.assertFalse(self.product.is_available)
        self.assertFalse(second.is_available)

        show = self.client.post(
            reverse('products_bulk_ajax'),
            data=json.dumps({
                'action': 'make_available',
                'product_ids': [self.product.id, second.id],
            }),
            content_type='application/json',
        )
        self.assertEqual(show.status_code, 200, show.content)
        self.product.refresh_from_db()
        second.refresh_from_db()
        self.assertTrue(self.product.is_available)
        self.assertTrue(second.is_available)

        delete = self.client.post(
            reverse('products_bulk_ajax'),
            data=json.dumps({
                'action': 'delete',
                'product_ids': [self.product.id, second.id],
            }),
            content_type='application/json',
        )
        self.assertEqual(delete.status_code, 200, delete.content)
        self.assertEqual(delete.json()['count'], 2)
        self.assertFalse(
            StationeryProduct.objects.filter(id__in=[self.product.id, second.id]).exists()
        )

    def test_products_bulk_requires_selection(self):
        response = self.client.post(
            reverse('products_bulk_ajax'),
            data=json.dumps({'action': 'delete', 'product_ids': []}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)


class SiteSettingsTest(BaseData):
    def test_site_settings_load_no_removed_fields(self):
        site = SiteSettings.load()
        self.assertFalse(hasattr(site, 'advantage_card_title'))
        self.assertFalse(hasattr(site, 'advantage_card_subtitle'))
        self.assertTrue(site.contact_whatsapp)
        self.assertTrue(hasattr(site, 'values_text'))

    def test_about_page_shows_values_under_mission(self):
        site = SiteSettings.load()
        site.values_text = (
            'Integrity — We work honestly.\n'
            'Excellence — We deliver quality.'
        )
        site.save(update_fields=['values_text'])
        response = self.client.get(reverse('about'))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        vision_pos = content.find('Our Vision')
        mission_pos = content.find('Our Mission')
        values_pos = content.find('Our Values')
        self.assertTrue(0 <= vision_pos < mission_pos < values_pos)
        self.assertContains(response, 'Integrity')
        self.assertContains(response, 'We work honestly.')
        self.assertContains(response, 'Excellence')

    def test_tech_page_uses_site_settings_content(self):
        site = SiteSettings.load()
        site.tech_page_title = 'Dynamic Tech Title'
        site.tech_page_subtitle = 'Dynamic tech subtitle'
        site.tech_section_title = 'Dynamic section title'
        site.tech_section_text = 'Dynamic section body copy.'
        site.tech_features_text = 'Feature Alpha\nFeature Beta'
        site.tech_cta_label = 'Book Tech Help'
        site.tech_cta_message = 'Hello Tech team, please help.'
        site.tech_card1_title = 'Card One'
        site.tech_card1_icon = 'bi-pc-display'
        site.tech_card2_title = 'Card Two'
        site.tech_card2_icon = 'bi-windows'
        site.tech_card3_title = ''
        site.tech_card4_title = ''
        site.save()

        response = self.client.get(reverse('tech'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Dynamic Tech Title')
        self.assertContains(response, 'Dynamic tech subtitle')
        self.assertContains(response, 'Dynamic section title')
        self.assertContains(response, 'Dynamic section body copy.')
        self.assertContains(response, 'Feature Alpha')
        self.assertContains(response, 'Feature Beta')
        self.assertContains(response, 'Book Tech Help')
        self.assertContains(response, 'Card One')
        self.assertContains(response, 'Card Two')
        self.assertContains(response, 'wa.me/')
        self.assertContains(response, 'Hello%20Tech%20team')

    def test_staff_can_update_tech_page_settings(self):
        self.client.login(username='manager', password='testpass123')
        detail = self.client.get(reverse('site_settings_detail_ajax')).json()
        payload = detail['settings']
        payload.update({
            'tech_page_title': 'Updated Tech Hub',
            'tech_features_text': 'Updated feature A\nUpdated feature B',
            'tech_cta_label': 'Chat with Tech',
            'tech_card1_title': 'Updated Card',
            'tech_card1_icon': 'bi-gear',
        })
        response = self.client.post(reverse('site_settings_update_ajax'), payload)
        self.assertEqual(response.status_code, 200, response.content)
        self.assertTrue(response.json()['success'])
        site = SiteSettings.load()
        self.assertEqual(site.tech_page_title, 'Updated Tech Hub')
        self.assertEqual(site.get_tech_feature_items(), ['Updated feature A', 'Updated feature B'])
        self.assertEqual(site.tech_cta_label, 'Chat with Tech')
        self.assertEqual(site.get_tech_service_cards()[0]['title'], 'Updated Card')

    def test_tech_card_icon_aliases_resolve(self):
        self.assertEqual(SiteSettings._icon_class('bi-mortarboard'), 'bi bi-mortarboard')
        self.assertEqual(SiteSettings._icon_class('graduation-cap'), 'bi bi-mortarboard')
        self.assertEqual(SiteSettings._icon_class('fa-graduation-cap'), 'bi bi-mortarboard')
        self.assertEqual(SiteSettings._icon_class('briefcase'), 'bi bi-briefcase')

        self.client.login(username='manager', password='testpass123')
        detail = self.client.get(reverse('site_settings_detail_ajax')).json()
        payload = detail['settings']
        payload['tech_card2_title'] = 'IT Support & Training'
        payload['tech_card2_icon'] = 'graduation-cap'
        response = self.client.post(reverse('site_settings_update_ajax'), payload)
        self.assertEqual(response.status_code, 200, response.content)
        site = SiteSettings.load()
        self.assertEqual(site.tech_card2_icon, 'bi-mortarboard')
        card = next(c for c in site.get_tech_service_cards() if c['title'] == 'IT Support & Training')
        self.assertEqual(card['icon_class'], 'bi bi-mortarboard')
        self.assertContains(self.client.get(reverse('tech')), 'bi-mortarboard')

    def test_staff_can_update_dynamic_quotation_details(self):
        self.client.login(username='manager', password='testpass123')
        detail = self.client.get(reverse('site_settings_detail_ajax')).json()
        payload = detail['settings']
        payload.update({
            'company_address': 'New Kigali address',
            'contact_email': 'quotes@example.com',
            'quotation_payment_accounts': (
                'New Bank Account No: 123456\n'
                'MOMO PAY Account No: 999999'
            ),
            'quotation_terms': 'Valid for 14 days.\nDelivery is quoted separately.',
            'quotation_prepared_by': 'Jane Manager',
            'quotation_prepared_title': 'Sales Manager',
        })

        response = self.client.post(reverse('site_settings_update_ajax'), payload)
        self.assertEqual(response.status_code, 200, response.content)

        company = SiteSettings.load().as_company_dict()
        self.assertEqual(company['address'], 'New Kigali address')
        self.assertEqual(company['email'], 'quotes@example.com')
        self.assertEqual(company['payments'], [
            'New Bank Account No: 123456',
            'MOMO PAY Account No: 999999',
        ])
        self.assertEqual(company['terms'], [
            'Valid for 14 days.',
            'Delivery is quoted separately.',
        ])
        self.assertEqual(company['prepared_by'], 'Jane Manager')


class WhatsAppRoutingTest(BaseData):
    def setUp(self):
        site = SiteSettings.load()
        site.contact_whatsapp = '250780000000'
        site.save()
        WhatsAppEndpoint.objects.filter(route='supplies').update(
            whatsapp_number='250781111111', is_active=True
        )
        WhatsAppEndpoint.objects.filter(route='media').update(
            whatsapp_number='250782222222', is_active=True
        )
        WhatsAppEndpoint.objects.filter(route='tech').update(
            whatsapp_number='250783333333', is_active=True
        )

    def test_division_numbers_and_global_fallback(self):
        self.assertEqual(resolve_whatsapp_number('supplies'), '250781111111')
        self.assertEqual(resolve_whatsapp_number('media'), '250782222222')
        self.assertEqual(resolve_whatsapp_number('tech'), '250783333333')
        self.assertEqual(resolve_whatsapp_number(), '250780000000')

        WhatsAppEndpoint.objects.filter(route='media').update(whatsapp_number='')
        self.assertEqual(resolve_whatsapp_number('media'), '250780000000')
        WhatsAppEndpoint.objects.filter(route='tech').update(is_active=False)
        self.assertEqual(resolve_whatsapp_number('tech'), '250780000000')

    def test_product_override_then_supplies_then_global(self):
        self.assertEqual(self.product.get_order_whatsapp_number(), '250781111111')
        self.product.whatsapp_number = '0788444555'
        self.product.save()
        self.assertEqual(self.product.get_order_whatsapp_number(), '250788444555')

    def test_media_pricing_and_gallery_use_media_route(self):
        self.assertIn('wa.me/250782222222', self.pricing_item.get_whatsapp_url())
        media_item = GalleryItem.objects.create(
            title='Wedding Portfolio',
            category='photography',
        )
        self.assertIn('wa.me/250782222222', media_item.get_whatsapp_url())

    def test_server_gallery_item_uses_tech_route(self):
        tech_item = GalleryItem.objects.create(
            title='Server Installation',
            category='studio-tech',
        )
        self.assertIn('wa.me/250783333333', tech_item.get_whatsapp_url())

    def test_contact_subject_routes_to_correct_division(self):
        cases = [
            ('stationery', '250781111111'),
            ('bulk_quote', '250781111111'),
            ('media', '250782222222'),
            ('it_training', '250783333333'),
            ('other', '250780000000'),
        ]
        for subject, number in cases:
            with self.subTest(subject=subject):
                inquiry = ContactMessage(
                    name='Client',
                    phone='250788000000',
                    subject=subject,
                    message='Please contact me about this service.',
                )
                self.assertIn(f'wa.me/{number}', build_company_whatsapp_url(inquiry))

    def test_public_division_ctas_use_routed_numbers(self):
        self.assertContains(self.client.get(reverse('stationery')), 'wa.me/250781111111')
        self.assertContains(self.client.get(reverse('media')), 'wa.me/250782222222')
        self.assertContains(self.client.get(reverse('tech')), 'wa.me/250783333333')
        self.assertContains(self.client.get(reverse('contact')), 'wa.me/250780000000')

    def test_staff_can_update_division_number(self):
        self.client.login(username='manager', password='testpass123')
        response = self.client.post(
            reverse('whatsapp_endpoint_update_ajax', args=['media']),
            {'whatsapp_number': '0788999000', 'is_active': 'on'},
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()['endpoint']['effective_number'], '250788999000')
        endpoint = WhatsAppEndpoint.objects.get(route='media')
        self.assertEqual(endpoint.whatsapp_number, '250788999000')

    def test_blank_division_number_inherits_global(self):
        self.client.login(username='manager', password='testpass123')
        response = self.client.post(
            reverse('whatsapp_endpoint_update_ajax', args=['supplies']),
            {'whatsapp_number': '', 'is_active': 'on'},
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertTrue(response.json()['endpoint']['uses_global_default'])
        self.assertEqual(response.json()['endpoint']['effective_number'], '250780000000')


class AuthFlowTest(BaseData):
    def test_login_flow(self):
        response = self.client.post(reverse('login'), {
            'username': 'manager',
            'password': 'testpass123',
        }, follow=True)
        self.assertEqual(response.status_code, 200)

    def test_logout(self):
        self.client.login(username='manager', password='testpass123')
        response = self.client.get(reverse('logout'), follow=True)
        self.assertEqual(response.status_code, 200)


class AccountSecurityTest(BaseData):
    def setUp(self):
        self.client.login(username='manager', password='testpass123')

    def test_change_password_keeps_session(self):
        response = self.client.post(reverse('account_update_ajax'), {
            'current_password': 'testpass123',
            'new_password1': 'Str0ng-Pass-2026',
            'new_password2': 'Str0ng-Pass-2026',
        })
        self.assertEqual(response.status_code, 200, response.content)
        self.staff.refresh_from_db()
        self.assertTrue(self.staff.check_password('Str0ng-Pass-2026'))
        # Session preserved (update_session_auth_hash) — dashboard still reachable.
        self.assertEqual(self.client.get(reverse('admin_dashboard')).status_code, 200)

    def test_change_username(self):
        response = self.client.post(reverse('account_update_ajax'), {
            'current_password': 'testpass123',
            'new_username': 'manager_renamed',
        })
        self.assertEqual(response.status_code, 200, response.content)
        self.staff.refresh_from_db()
        self.assertEqual(self.staff.username, 'manager_renamed')

    def test_wrong_current_password_rejected(self):
        response = self.client.post(reverse('account_update_ajax'), {
            'current_password': 'wrong-pass',
            'new_password1': 'Str0ng-Pass-2026',
            'new_password2': 'Str0ng-Pass-2026',
        })
        self.assertEqual(response.status_code, 400)
        self.assertIn('current_password', response.json()['errors'])

    def test_password_mismatch_rejected(self):
        response = self.client.post(reverse('account_update_ajax'), {
            'current_password': 'testpass123',
            'new_password1': 'Str0ng-Pass-2026',
            'new_password2': 'Different-2026',
        })
        self.assertEqual(response.status_code, 400)
        self.assertIn('new_password2', response.json()['errors'])

    def test_admin_reset_staff_password(self):
        colleague = User.objects.create_user(
            username='colleague', password='oldpass123', is_staff=True
        )
        response = self.client.post(reverse('staff_password_reset_ajax'), {
            'user_id': colleague.id,
            'new_password1': 'Fresh-Pass-2026',
            'new_password2': 'Fresh-Pass-2026',
        })
        self.assertEqual(response.status_code, 200, response.content)
        colleague.refresh_from_db()
        self.assertTrue(colleague.check_password('Fresh-Pass-2026'))

    def test_non_superuser_cannot_reset_superuser(self):
        admin = User.objects.create_superuser(
            username='root', password='rootpass123', email=''
        )
        response = self.client.post(reverse('staff_password_reset_ajax'), {
            'user_id': admin.id,
            'new_password1': 'Fresh-Pass-2026',
            'new_password2': 'Fresh-Pass-2026',
        })
        self.assertEqual(response.status_code, 403)
        admin.refresh_from_db()
        self.assertTrue(admin.check_password('rootpass123'))

    def test_cannot_reset_non_staff_user(self):
        customer = User.objects.create_user(username='shopper', password='shop12345')
        response = self.client.post(reverse('staff_password_reset_ajax'), {
            'user_id': customer.id,
            'new_password1': 'Fresh-Pass-2026',
            'new_password2': 'Fresh-Pass-2026',
        })
        self.assertEqual(response.status_code, 400)

    def test_account_endpoint_requires_staff(self):
        self.client.logout()
        response = self.client.post(reverse('account_update_ajax'), {
            'current_password': 'testpass123',
            'new_username': 'x',
        })
        self.assertEqual(response.status_code, 302)


class DashboardCsvExportTest(BaseData):
    def setUp(self):
        self.client.login(username='manager', password='testpass123')
        ContactMessage.objects.create(
            name='Alice Contact',
            email='alice@example.com',
            phone='250780000001',
            subject='stationery',
            message='Need pens',
        )
        quote = Quotation.objects.create(
            name='Bob Buyer',
            whatsapp_number='250780000002',
            email='bob@example.com',
            status='pending',
        )
        QuotationItem.objects.create(
            quotation=quote,
            product=self.product,
            product_name=self.product.name,
            packaging_detail=self.product.short_description,
            unit_type=self.product.unit_type,
            unit_label=self.product.get_unit_label(),
            price=self.product.price,
            quantity=3,
        )

    def test_exports_require_staff(self):
        self.client.logout()
        endpoints = [
            'export_products_csv',
            'export_categories_csv',
            'export_quotations_csv',
            'export_quotation_items_csv',
            'export_contacts_csv',
            'export_gallery_csv',
        ]
        for name in endpoints:
            with self.subTest(endpoint=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 302)

    def test_products_csv_contains_catalog_rows(self):
        response = self.client.get(reverse('export_products_csv'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/csv; charset=utf-8')
        self.assertIn('attachment; filename="abib_products_', response['Content-Disposition'])
        body = response.content.decode('utf-8-sig')
        self.assertIn('Test Notebook', body)
        self.assertIn('Paper & Notebooks', body)
        self.assertIn('2500', body)
        self.assertIn('1800', body)

    def test_products_csv_respects_search_filter(self):
        StationeryProduct.objects.create(
            category=self.category,
            name='Hidden Marker',
            short_description='pack',
            price=1000,
        )
        response = self.client.get(reverse('export_products_csv'), {'product_q': 'Hidden Marker'})
        body = response.content.decode('utf-8-sig')
        self.assertIn('Hidden Marker', body)
        self.assertNotIn('Test Notebook', body)

    def test_quotations_csv_includes_total_and_summary(self):
        response = self.client.get(reverse('export_quotations_csv'))
        self.assertEqual(response.status_code, 200)
        body = response.content.decode('utf-8-sig')
        self.assertIn('Bob Buyer', body)
        self.assertIn('7500', body)  # 2500 * 3
        self.assertIn('3x Test Notebook', body)

    def test_quotation_items_csv(self):
        response = self.client.get(reverse('export_quotation_items_csv'))
        self.assertEqual(response.status_code, 200)
        body = response.content.decode('utf-8-sig')
        self.assertIn('Test Notebook', body)
        self.assertIn('Line Total (RWF)', body)

    def test_contacts_and_gallery_csv(self):
        contact_response = self.client.get(reverse('export_contacts_csv'))
        self.assertEqual(contact_response.status_code, 200)
        contact_body = contact_response.content.decode('utf-8-sig')
        self.assertIn('Alice Contact', contact_body)
        self.assertIn('Need pens', contact_body)

        gallery_response = self.client.get(reverse('export_gallery_csv'))
        self.assertEqual(gallery_response.status_code, 200)
        self.assertIn('Test Shoot', gallery_response.content.decode('utf-8-sig'))

    def test_dashboard_shows_export_buttons(self):
        response = self.client.get(reverse('admin_dashboard'))
        self.assertContains(response, 'Export CSV')
        self.assertContains(response, 'Export Quotes')
        self.assertContains(response, reverse('export_products_csv'))
        self.assertContains(response, reverse('export_quotations_csv'))
