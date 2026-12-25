from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse

from apps.accounts.models import Company, Role, User
from apps.ai_engine.services import assistant_answer, score_products
from apps.marketplace.models import Order, Partnership, Product, Quotation


class UdyogLinkEndToEndTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_udyoglink')

    def setUp(self):
        self.client = Client()

    def test_public_pages_load_ok(self):
        for url in [
            reverse('marketplace:landing'),
            reverse('marketplace:product_list'),
            reverse('marketplace:stall_list'),
            reverse('marketplace:compare'),
            reverse('marketplace:requirements'),
            reverse('ai_engine:finder'),
            reverse('accounts:login'),
            reverse('accounts:register'),
        ]:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f'Failed GET {url}')

    def test_product_filter_and_detail(self):
        resp = self.client.get(reverse('marketplace:product_list'), {'q': 'valve', 'channel': 'b2b'})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Gate Valve')

        p = Product.objects.first()
        detail = self.client.get(reverse('marketplace:product_detail', args=[p.slug]))
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, 'Total Landed Cost')

    def test_ai_engine_explainable_and_grounded(self):
        results, parsed = score_products('50 units stainless valves in Maharashtra', quantity=50, dest_state='Maharashtra')
        self.assertTrue(len(results) > 0)
        self.assertEqual(parsed['state'], 'Maharashtra')
        top = results[0]
        self.assertIn('spec', top['breakdown'])
        self.assertGreater(top['total_landed'], 0)
        self.assertTrue(len(top['explanation']) > 10)

        ans = assistant_answer('CNC gear', dest_state='Maharashtra')
        self.assertTrue(len(ans['results']) > 0)
        self.assertIn('₹', ans['summary'])

        api_resp = self.client.get(reverse('ai_engine:assistant_api'), {'q': 'motor'})
        self.assertEqual(api_resp.status_code, 200)
        self.assertIn('summary', api_resp.json())

    def test_multi_role_registration_and_switch(self):
        buyer_role = Role.objects.get(code='buyer')
        seller_role = Role.objects.get(code='seller')
        resp = self.client.post(reverse('accounts:register'), {
            'username': 'new_msme',
            'email': 'new@msme.in',
            'first_name': 'Amit',
            'last_name': 'Verma',
            'company_name': 'Verma Castings Pvt Ltd',
            'phone': '9876543210',
            'city': 'Pune',
            'state': 'Maharashtra',
            'roles': [buyer_role.pk, seller_role.pk],
            'password1': 'strongpass99',
            'password2': 'strongpass99',
        })
        self.assertRedirects(resp, reverse('dashboard:home'))
        user = User.objects.get(username='new_msme')
        self.assertTrue(user.has_role('buyer'))
        self.assertTrue(user.has_role('seller'))
        self.assertTrue(Company.objects.filter(owner=user).exists())

        switch = self.client.post(reverse('accounts:select_role'), {'role': 'seller'})
        self.assertRedirects(switch, reverse('dashboard:home'))

    def test_rfq_reply_accept_order_flow(self):
        buyer = User.objects.get(username='priya_buyer')
        seller = User.objects.get(username='sharma_mfg')
        product = Product.objects.filter(company__owner=seller).first()

        # Buyer requests quote
        self.client.force_login(buyer)
        self.client.post(reverse('marketplace:request_quotation', args=[product.pk]), {
            'quantity': 20,
            'requested_price': 3500,
            'message': 'Test bulk RFQ',
        })
        quote = Quotation.objects.filter(buyer=buyer, product=product, message='Test bulk RFQ').first()
        self.assertIsNotNone(quote)

        # Seller replies
        self.client.force_login(seller)
        self.client.post(reverse('dashboard:quotation_reply', args=[quote.pk]), {
            'quoted_price': 3600,
            'transport_cost_estimate': 1800,
            'lead_time_days': 6,
            'seller_reply': 'Ready to ship in 6 days',
            'status': 'quoted',
        })
        quote.refresh_from_db()
        self.assertEqual(quote.status, 'quoted')

        # Buyer accepts quote -> converts to Order
        self.client.force_login(buyer)
        self.client.get(reverse('dashboard:quotation_accept', args=[quote.pk]))
        quote.refresh_from_db()
        self.assertEqual(quote.status, 'accepted')
        self.assertTrue(Order.objects.filter(quotation=quote).exists())

    def test_all_role_dashboards_and_admin_approval(self):
        for uname, expected_status in [
            ('sharma_mfg', 200),
            ('priya_buyer', 200),
            ('patel_bulk', 200),
            ('apex_dist', 200),
            ('mehta_cnc', 200),
        ]:
            u = User.objects.get(username=uname)
            self.client.force_login(u)
            resp = self.client.get(reverse('dashboard:home'))
            self.assertEqual(resp.status_code, expected_status, f'Dashboard failed for {uname}')

        admin_u = User.objects.get(username='admin')
        self.client.force_login(admin_u)
        self.assertEqual(self.client.get(reverse('dashboard:admin_panel')).status_code, 200)

        p = Product.objects.first()
        self.client.post(reverse('dashboard:admin_toggle_product', args=[p.pk]), {'action': 'reject'})
        p.refresh_from_db()
        self.assertFalse(p.is_approved)
        self.client.post(reverse('dashboard:admin_toggle_product', args=[p.pk]), {'action': 'approve'})
        p.refresh_from_db()
        self.assertTrue(p.is_approved)

    def test_b2d_partnership_request(self):
        dist = User.objects.get(username='apex_dist')
        mfg = Company.objects.get(name='Patel Flow & Solar Corp')
        self.client.force_login(dist)
        self.client.post(reverse('marketplace:request_partnership', args=[mfg.pk]), {
            'territory': 'Goa & Konkan',
            'proposed_volume': '5L/month',
            'message': 'Expanding valve network',
        })
        self.assertTrue(Partnership.objects.filter(manufacturer_company=mfg, territory='Goa & Konkan').exists())
