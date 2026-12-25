from decimal import Decimal

from django.core.management.base import BaseCommand

from apps.accounts.models import Company, CompanyImage, Role, User
from apps.marketplace.models import (
    ExhibitionStall,
    Industry,
    Notification,
    Order,
    Partnership,
    Product,
    ProductImage,
    Quotation,
    Requirement,
)


class Command(BaseCommand):
    help = 'Seed realistic Indian MSME demo data for UdyogLink'

    def handle(self, *args, **options):
        # 1. Roles
        roles_data = [
            ('buyer', 'Buyer', 'Search verified suppliers, compare pricing, post RFQs and track orders.', 'bi-bag-check'),
            ('seller', 'Seller / Manufacturer', 'Manage factory profile, exhibition stall, bulk/retail catalog and enquiries.', 'bi-building-gear'),
            ('wholesaler', 'Wholesaler', 'Bulk purchasing, inventory listings and pan-India supplier discovery.', 'bi-boxes'),
            ('distributor', 'Distributor', 'Discover manufacturers, request territory partnerships and manage dealer lines.', 'bi-diagram-3'),
            ('service_provider', 'Industrial Service Provider', 'List CNC job work, calibration, fabrication and maintenance capabilities.', 'bi-tools'),
            ('admin', 'Admin', 'Approve MSME businesses, moderate products, view GMV and platform activity.', 'bi-shield-check'),
        ]
        role_map = {}
        for code, name, desc, icon in roles_data:
            obj, _ = Role.objects.get_or_create(code=code, defaults={'name': name, 'description': desc, 'icon': icon})
            role_map[code] = obj

        # 2. Industries
        industries_data = [
            ('Precision Engineering & CNC', 'bi-gear-wide-connected', 'CNC gears, shafts, dies, turned components', 1),
            ('Electric Motors & Drives', 'bi-lightning-charge', '3-phase induction motors, VFDs, switchgear', 2),
            ('Industrial Valves & Pipes', 'bi-droplet-half', 'SS flanged gate valves, ball valves, fittings', 3),
            ('Solar & Clean Energy', 'bi-sun', 'Solar inverters, panel arrays, industrial UPS', 4),
            ('Packaging & Automation', 'bi-box-seam', 'Conveyor lines, sealing, cartoning machinery', 5),
            ('Hydraulic & Pneumatic', 'bi-speedometer2', 'Pumps, cylinders, manifolds, hoses', 6),
            ('Industrial Fabrication', 'bi-hammer', 'Sheet metal, laser cutting, welding services', 7),
            ('Testing & Maintenance', 'bi-wrench-adjustable', 'ISO calibration, AMC, plant commissioning', 8),
        ]
        ind_map = {}
        for name, icon, desc, order in industries_data:
            obj, _ = Industry.objects.get_or_create(
                name=name, defaults={'icon': icon, 'description': desc, 'display_order': order}
            )
            ind_map[name] = obj

        # 3. Users
        def upsert_user(username, email, password, first, last, city, state, role_codes, is_staff=False):
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': email,
                    'first_name': first,
                    'last_name': last,
                    'city': city,
                    'state': state,
                    'phone': '+91 98200 00001',
                    'is_staff': is_staff,
                    'is_superuser': is_staff,
                },
            )
            if created:
                user.set_password(password)
                user.save()
            for rc in role_codes:
                user.roles.add(role_map[rc])
            if not user.active_role:
                user.active_role = role_map[role_codes[0]]
                user.save(update_fields=['active_role'])
            return user

        admin_user = upsert_user('admin', 'admin@udyoglink.in', 'admin1234', 'Platform', 'Admin', 'Pune', 'Maharashtra', ['admin'], is_staff=True)
        sharma = upsert_user('sharma_mfg', 'sharma@udyoglink.in', 'demo1234', 'Rajesh', 'Sharma', 'Pune', 'Maharashtra', ['seller', 'buyer'])
        patel = upsert_user('patel_bulk', 'patel@udyoglink.in', 'demo1234', 'Kiran', 'Patel', 'Ahmedabad', 'Gujarat', ['wholesaler', 'seller'])
        mehta = upsert_user('mehta_cnc', 'mehta@udyoglink.in', 'demo1234', 'Vikram', 'Mehta', 'Coimbatore', 'Tamil Nadu', ['service_provider', 'seller'])
        dist = upsert_user('apex_dist', 'apex@udyoglink.in', 'demo1234', 'Neha', 'Kulkarni', 'Mumbai', 'Maharashtra', ['distributor', 'buyer'])
        buyer = upsert_user('priya_buyer', 'priya@udyoglink.in', 'demo1234', 'Priya', 'Nair', 'Bengaluru', 'Karnataka', ['buyer'])

        # 4. Companies
        def upsert_company(owner, name, btype, gst, udyam, city, state, year, rel, desc, caps='', terr='', banner='img/hero_industrial.jpg'):
            c, _ = Company.objects.get_or_create(
                name=name,
                defaults={
                    'owner': owner,
                    'business_type': btype,
                    'gst_number': gst,
                    'udyam_number': udyam,
                    'city': city,
                    'state': state,
                    'established_year': year,
                    'reliability_score': Decimal(str(rel)),
                    'description': desc,
                    'capabilities': caps,
                    'target_territories': terr,
                    'banner_static': banner,
                    'is_verified': True,
                    'is_approved': True,
                },
            )
            return c

        c_sharma = upsert_company(
            sharma, 'Sharma Precision Works', 'manufacturer', '27AABCS1234F1Z5', 'UDYAM-MH-26-001122',
            'Pune', 'Maharashtra', 2012, 95.5,
            'ISO 9001:2015 manufacturer of CNC machined gears, induction motors, and heavy-duty industrial assemblies for OEMs across India.',
            '5-Axis CNC Machining, Gear Hobbing, Dynamic Balancing, ISO 9001:2015', '', 'img/prod_cnc_machinery.jpg'
        )
        c_patel = upsert_company(
            patel, 'Patel Flow & Solar Corp', 'wholesaler', '24AADCP5678K1Z9', 'UDYAM-GJ-01-004455',
            'Ahmedabad', 'Gujarat', 2010, 93.0,
            'Leading Gujarat hub supplying SS 304/316 industrial gate valves, flanged pipe fittings, and commercial solar power inverters.',
            'Bulk Warehouse Stocking, Pan-India Dispatch, Hydro-Testing Certified', '', 'img/prod_valves_steel.jpg'
        )
        c_mehta = upsert_company(
            mehta, 'Mehta AutoPack & CNC Services', 'service_provider', '33AACCM9988L1Z2', 'UDYAM-TN-03-007788',
            'Coimbatore', 'Tamil Nadu', 2016, 91.5,
            'Automated packaging line builder and precision CNC job-work service provider serving FMCG, pharma, and automotive plants.',
            'Turnkey Packaging Automation, Custom CNC Job Work, Annual Maintenance Contracts', '', 'img/prod_packaging_line.jpg'
        )
        c_dist = upsert_company(
            dist, 'Apex Industrial Distributors', 'distributor', '27AAFCA4321M1Z1', 'UDYAM-MH-19-002299',
            'Mumbai', 'Maharashtra', 2015, 90.0,
            'Authorized industrial distribution network covering Western Maharashtra, Konkan, and South Gujarat with 45+ dealer outlets.',
            'Warehouse Storage, Last-Mile Industrial Delivery, Technical Sales Team', 'Maharashtra, Gujarat, Goa', 'img/hero_industrial.jpg'
        )

        # Factory Gallery
        for c, img_path, cap in [
            (c_sharma, 'img/hero_industrial.jpg', 'Pune CNC Expo & Assembly Hall'),
            (c_sharma, 'img/prod_cnc_machinery.jpg', 'Precision Gear Quality Bench'),
            (c_patel, 'img/prod_valves_steel.jpg', 'Ahmedabad Valve Showroom'),
            (c_mehta, 'img/prod_packaging_line.jpg', 'Automated Conveyor Integration Bay'),
        ]:
            CompanyImage.objects.get_or_create(company=c, static_path=img_path, defaults={'caption': cap})

        # 5. Digital Exhibition Stalls
        for company, num, pav, tag, banner, hl in [
            (c_sharma, 'A-101', 'Hall A — Precision Engineering', 'OEM-grade CNC gears & IE3 industrial motors ready to dispatch', 'img/prod_cnc_machinery.jpg', 'ISO 9001:2015 Certified\n24-Hour Quote Turnaround\nPan-India Freight Dispatch'),
            (c_patel, 'B-204', 'Hall B — Flow & Clean Energy', 'SS flanged valves & grid-tie solar inverters at factory wholesale', 'img/prod_valves_steel.jpg', 'Ready Stock 10,000+ Units\nHydro-Tested Valves\nDealer Margins Available'),
            (c_mehta, 'C-309', 'Hall C — Automation & Services', 'Automated packaging lines & precision CNC job-work services', 'img/prod_packaging_line.jpg', 'Turnkey Plant Setup\nOn-Site Commissioning\n12-Month AMC Included'),
            (c_dist, 'D-112', 'Hall D — Distribution Hub', 'Trusted B2D distribution partner for Maharashtra & Gujarat', 'img/hero_industrial.jpg', '45+ Active Dealer Outlets\nSame-Day Mumbai Dispatch\nGST Credit Billing'),
        ]:
            ExhibitionStall.objects.get_or_create(
                company=company,
                defaults={
                    'stall_number': num,
                    'pavilion': pav,
                    'tagline': tag,
                    'banner_static': banner,
                    'highlights': hl,
                    'is_featured': True,
                    'views_count': 120 + company.pk * 37,
                },
            )

        # 6. Products & Services
        products_spec = [
            (c_sharma, 'Precision Engineering & CNC', 'Precision CNC Helical Gear Set', 'product', True, True, True, 'Hardened EN24 & SS304 CNC machined gear assemblies for heavy industrial gearboxes.', 'Material: EN24 Alloy Steel / SS 304\nTolerance: ±0.01 mm\nFinish: Precision Ground\nWarranty: 18 Months', 'set', 4800, 3650, 15, 180, 5, 6.5, 'img/prod_cnc_machinery.jpg', True),
            (c_sharma, 'Electric Motors & Drives', '5HP 3-Phase Cast Iron Induction Motor', 'product', True, True, True, 'IE3 high-efficiency squirrel cage electric motor with copper winding and IP55 enclosure.', 'Power: 5 HP (3.7 kW)\nVoltage: 415V 3-Phase 50Hz\nSpeed: 1440 RPM\nProtection: IP55 Cast Iron', 'unit', 18500, 14900, 10, 65, 6, 38.0, 'img/prod_electric_motor.jpg', True),
            (c_sharma, 'Electric Motors & Drives', '10HP Heavy-Duty IE3 Industrial Motor', 'product', True, True, True, 'Continuous-duty S1 industrial induction motor engineered for pumps, compressors & crushers.', 'Power: 10 HP (7.5 kW)\nEfficiency: IE3\nMounting: B3 Foot Mounted\nInsulation: Class F', 'unit', 31000, 25800, 5, 40, 8, 62.0, 'img/prod_electric_motor.jpg', True),
            (c_patel, 'Industrial Valves & Pipes', 'SS 304 Flanged Gate Valve (DN100)', 'product', True, True, True, 'Corrosion-resistant ANSI Class 150 stainless steel flanged gate valve for process lines.', 'Size: DN100 (4 inch)\nBody: CF8 / SS 304\nPressure Rating: PN16 / Class 150\nTesting: Hydro Tested API 598', 'unit', 9200, 7100, 20, 240, 4, 18.5, 'img/prod_valves_steel.jpg', True),
            (c_patel, 'Industrial Valves & Pipes', 'High-Pressure SS Pipe Fittings Kit', 'product', True, True, False, 'Precision butt-weld elbows, tees, and reducers in SS 316L for chemical & pharma plants.', 'Grade: SS 316L\nSchedule: Sch 40\nStandard: ASTM A403\nPack Size: 12 pieces/kit', 'kit', 6400, 4950, 25, 320, 3, 9.0, 'img/prod_valves_steel.jpg', False),
            (c_patel, 'Solar & Clean Energy', '15kW Commercial Hybrid Solar Inverter', 'product', True, True, True, 'Three-phase industrial solar inverter with dual MPPT, remote monitoring & surge protection.', 'Capacity: 15 kW\nPhase: 3-Phase 415V\nEfficiency: 98.4%\nWarranty: 5 Years', 'unit', 128000, 108500, 3, 28, 7, 42.0, 'img/prod_solar_inverter.jpg', True),
            (c_patel, 'Solar & Clean Energy', '550W Mono-PERC Industrial Solar Panel', 'product', True, False, True, 'High-output monocrystalline half-cut solar modules built for factory rooftop arrays.', 'Wattage: 550 Wp\nCell Type: Mono-PERC Half-Cut\nFrame: Anodized Aluminum\nWarranty: 25 Years Performance', 'panel', 14800, 11900, 20, 450, 5, 27.5, 'img/prod_solar_inverter.jpg', False),
            (c_mehta, 'Packaging & Automation', 'Automated Carton Packaging & Conveyor Line', 'product', True, False, True, 'Stainless steel modular conveyor with automatic case sealing & pick-and-place cell.', 'Throughput: 1200 boxes/hr\nFrame: SS 304 + Powder Coated Steel\nControl: Siemens PLC HMI\nPower: 3-Phase 415V', 'line', 485000, 425000, 1, 6, 18, 420.0, 'img/prod_packaging_line.jpg', True),
            (c_mehta, 'Precision Engineering & CNC', 'Custom 5-Axis CNC Machining Job Work', 'service', True, True, False, 'On-demand precision turning, milling, and prototyping from CAD drawings (STEP/IGES).', 'Tolerance: ±0.008 mm\nMaterials: Steel, Aluminum, Brass, Delrin\nMin Batch: 5 parts\nQA: CMM Inspection Report', 'batch', 12000, 8800, 5, 99, 5, 5.0, 'img/prod_cnc_machinery.jpg', True),
            (c_mehta, 'Testing & Maintenance', 'Annual Plant Automation AMC Service', 'service', True, False, False, 'Preventive maintenance, PLC diagnostics, sensor calibration & emergency breakdown SLA.', 'Coverage: Pan-India On-Site\nSLA: 24-Hour Remote / 48-Hr Visit\nIncludes: Quarterly Audits\nTeam: Certified Engineers', 'contract', 45000, 36000, 1, 50, 3, 1.0, 'img/hero_industrial.jpg', False),
        ]

        created_products = []
        for (comp, ind_name, name, ltype, b2b, b2c, b2d, short_d, specs, unit, r_price, b_price, moq, stock, lead, wt, img_path, feat) in products_spec:
            p, created = Product.objects.get_or_create(
                name=name,
                company=comp,
                defaults={
                    'industry': ind_map[ind_name],
                    'listing_type': ltype,
                    'channel_b2b': b2b,
                    'channel_b2c': b2c,
                    'channel_b2d': b2d,
                    'short_description': short_d,
                    'description': f'{short_d} Manufactured and quality-checked at {comp.name}, {comp.city}, {comp.state}. Ready for GST-invoiced B2B bulk, B2C single-unit, and B2D distribution supply.',
                    'specifications': specs,
                    'unit': unit,
                    'retail_price': Decimal(str(r_price)),
                    'bulk_price': Decimal(str(b_price)),
                    'moq': moq,
                    'bulk_tier_note': f'Order {moq * 2}+ {unit} for additional 4% volume rebate.',
                    'stock_quantity': stock,
                    'lead_time_days': lead,
                    'weight_kg': Decimal(str(wt)),
                    'location_city': comp.city,
                    'location_state': comp.state,
                    'is_approved': True,
                    'is_featured': feat,
                    'is_active': True,
                    'views_count': 45 + moq * 3,
                },
            )
            if created:
                ProductImage.objects.create(product=p, static_path=img_path, is_primary=True, caption=name)
            created_products.append(p)

        # 7. Requirements
        req1, _ = Requirement.objects.get_or_create(
            buyer=buyer,
            title='30x SS 304 Flanged Gate Valves DN100',
            defaults={
                'industry': ind_map['Industrial Valves & Pipes'],
                'description': 'Looking for hydro-tested stainless steel flanged gate valves with API 598 certificate for Bengaluru pharma plant.',
                'quantity': 30,
                'unit': 'units',
                'target_budget_per_unit': Decimal('7400'),
                'preferred_state': 'Karnataka',
                'delivery_deadline_days': 14,
                'status': 'open',
            },
        )
        Requirement.objects.get_or_create(
            buyer=buyer,
            title='20 Sets Precision CNC Helical Gears (EN24)',
            defaults={
                'industry': ind_map['Precision Engineering & CNC'],
                'description': 'Need hardened EN24 gear assemblies with ±0.01 mm tolerance and CMM report.',
                'quantity': 20,
                'unit': 'sets',
                'target_budget_per_unit': Decimal('3800'),
                'preferred_state': 'Maharashtra',
                'delivery_deadline_days': 10,
                'status': 'open',
            },
        )

        # 8. Quotations, Orders & Partnerships
        if created_products:
            q1, _ = Quotation.objects.get_or_create(
                product=created_products[1],
                buyer=buyer,
                seller_company=c_sharma,
                defaults={
                    'quantity': 12,
                    'requested_price': Decimal('14500'),
                    'quoted_price': Decimal('14750'),
                    'transport_cost_estimate': Decimal('4200'),
                    'lead_time_days': 6,
                    'message': 'Need IE3 test certificates with dispatch to Bengaluru.',
                    'seller_reply': 'Includes IE3 test reports and wooden pallet packing.',
                    'status': 'quoted',
                },
            )
            Order.objects.get_or_create(
                buyer=buyer,
                seller_company=c_patel,
                product=created_products[3],
                defaults={
                    'channel': 'b2b',
                    'quantity': 20,
                    'unit_price': Decimal('7100'),
                    'transport_cost': Decimal('4100'),
                    'total_amount': Decimal('146100'),
                    'shipping_address': 'Peenya Industrial Area Phase 2, Bengaluru, Karnataka 560058',
                    'status': 'processing',
                },
            )
            Partnership.objects.get_or_create(
                distributor_company=c_dist,
                manufacturer_company=c_sharma,
                territory='Western Maharashtra',
                defaults={
                    'proposed_volume': '₹8–12 Lakhs / month',
                    'message': 'We operate 45+ industrial dealers across Mumbai, Thane, Pune, and Nashik.',
                    'status': 'pending',
                },
            )
            Notification.objects.get_or_create(
                user=buyer,
                title='Quote Reply Ready — 5HP Induction Motor',
                message='Sharma Precision Works replied with ₹14,750/unit including IE3 reports.',
                defaults={'link': '/dashboard/quotations/'},
            )
            Notification.objects.get_or_create(
                user=sharma,
                title='New B2D Partnership Request',
                message='Apex Industrial Distributors requested Western Maharashtra rights.',
                defaults={'link': '/dashboard/partnerships/'},
            )

        self.stdout.write(self.style.SUCCESS('UdyogLink demo data seeded successfully!'))
