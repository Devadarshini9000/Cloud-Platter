from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from kitchen.models import UserProfile, Category, MenuItem, Order, OrderItem, KitchenFile
from decimal import Decimal
from django.core.files.base import ContentFile

class Command(BaseCommand):
    help = 'Seeds initial sample data for Cloud Platter (2 roles: Customer, Admin)'

    def handle(self, *args, **options):
        self.stdout.write("Seeding sample data for Cloud Platter (Customer & Admin)...")

        # 1. Create Default Users (Admin & Customers)
        users_info = [
            {
                'username': 'admin',
                'password': 'admin123',
                'email': 'admin@kitchensync.com',
                'first_name': 'Aarav',
                'last_name': 'Sharma',
                'role': 'admin',
                'phone': '+91 9811122233',
                'address': 'Cloud Kitchen HQ - Central Station, Hub 1',
                'is_staff': True,
                'is_superuser': True
            },
            {
                'username': 'customer_maya',
                'password': 'cust123',
                'email': 'maya@example.com',
                'first_name': 'Maya',
                'last_name': 'Patel',
                'role': 'customer',
                'phone': '+91 9877788899',
                'address': 'Apartment 402, Green Orchid Heights, Tech City',
                'is_staff': False,
                'is_superuser': False
            },
            {
                'username': 'customer_rahul',
                'password': 'cust123',
                'email': 'rahul@example.com',
                'first_name': 'Rahul',
                'last_name': 'Verma',
                'role': 'customer',
                'phone': '+91 9866655544',
                'address': 'House 12, Lake View Colony, Sector 4',
                'is_staff': False,
                'is_superuser': False
            }
        ]

        created_users = {}
        for udata in users_info:
            user, created = User.objects.get_or_create(username=udata['username'], defaults={
                'email': udata['email'],
                'first_name': udata['first_name'],
                'last_name': udata['last_name'],
                'is_staff': udata['is_staff'],
                'is_superuser': udata['is_superuser']
            })
            user.set_password(udata['password'])
            user.save()

            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.role = udata['role']
            profile.phone = udata['phone']
            profile.address = udata['address']
            profile.save()

            created_users[udata['username']] = user
            self.stdout.write(f"  Configured user: {udata['username']} (Role: {udata['role']})")

        # 2. Create Food Categories
        categories_data = [
            ("Artisanal Pizzas", "Hand-stretched sourdough pizzas baked at 450°C"),
            ("Burgers & Wraps", "Gourmet brioche burgers and wholesome grilled wraps"),
            ("Biryani & Bowls", "Slow-cooked dum biryanis and hearty rice bowls"),
            ("Beverages & Shakes", "Chilled artisan mocktails, shakes, and cold brews"),
        ]

        cats = {}
        for cname, cdesc in categories_data:
            cat, created = Category.objects.get_or_create(name=cname, defaults={'description': cdesc})
            cats[cname] = cat

        # 3. Create Sample Menu Items (With availability statuses)
        menu_items_data = [
            # Pizzas
            ("Artisanal Margherita Pizza", cats["Artisanal Pizzas"], "Fresh mozzarella, san marzano tomato sauce, basil, extra virgin olive oil.", Decimal("12.99"), True, 18, True),
            ("Smoked Pepperoni Feast", cats["Artisanal Pizzas"], "Crispy cured beef pepperoni, mozzarella, hot honey drizzle.", Decimal("15.49"), False, 20, True),
            ("Truffle Mushroom Pizza", cats["Artisanal Pizzas"], "Wild forest mushrooms, creamy truffle sauce, shaved parmesan.", Decimal("16.99"), True, 22, False), # Over / Out of stock sample!

            # Burgers & Wraps
            ("Classic Smash Cheeseburger", cats["Burgers & Wraps"], "Double smashed beef patty, cheddar, caramelized onions, secret sauce on brioche.", Decimal("11.50"), False, 15, True),
            ("Crispy Paneer Tikka Wrap", cats["Burgers & Wraps"], "Marinated grilled cottage cheese cubes, mint chutney, bell peppers in paratha.", Decimal("9.99"), True, 12, True),
            ("Spicy Peri-Peri Chicken Burger", cats["Burgers & Wraps"], "Crispy buttermilk fried chicken, fiery peri-peri slaw, pickles.", Decimal("11.99"), False, 16, True),

            # Biryani & Bowls
            ("Royal Hyderabadi Dum Biryani", cats["Biryani & Bowls"], "Fragrant basmati rice layered with spiced tender chicken and saffron.", Decimal("14.50"), False, 25, True),
            ("Shahi Paneer Dum Biryani", cats["Biryani & Bowls"], "Slow-cooked aromatic basmati rice with paneer cubes and fried onions.", Decimal("12.50"), True, 20, True),

            # Beverages & Shakes
            ("Berry Mint Sparkler", cats["Beverages & Shakes"], "Muddled wild berries, fresh mint sprigs, lime, chilled sparkling water.", Decimal("4.99"), True, 5, True),
            ("Belgian Dark Chocolate Shake", cats["Beverages & Shakes"], "Rich 70% dark Belgian chocolate blend with whole milk and cocoa nibs.", Decimal("5.99"), True, 7, True),
        ]

        created_items = []
        for name, cat, desc, price, is_veg, ptime, is_avail in menu_items_data:
            item, created = MenuItem.objects.get_or_create(
                name=name,
                defaults={
                    'category': cat,
                    'description': desc,
                    'price': price,
                    'is_veg': is_veg,
                    'preparation_time': ptime,
                    'is_available': is_avail
                }
            )
            item.is_available = is_avail
            item.price = price
            item.save()
            created_items.append(item)

        # 4. Create Sample Orders for Customers with full cost breakdown & payment method
        cust_maya = created_users['customer_maya']
        if not Order.objects.filter(customer=cust_maya).exists():
            sub = Decimal("24.49")
            tax = (sub * Decimal("0.05")).quantize(Decimal("0.01")) # 1.22
            del_fee = Decimal("3.00")
            tot = sub + tax + del_fee

            o1 = Order.objects.create(
                customer=cust_maya,
                customer_name="Maya Patel",
                customer_phone="+91 9877788899",
                delivery_address="Apartment 402, Green Orchid Heights, Tech City",
                special_instructions="Ring the bell twice.",
                subtotal=sub,
                tax_amount=tax,
                delivery_fee=del_fee,
                total_amount=tot,
                payment_method='UPI',
                payment_status='PAID',
                status='PREPARING'
            )
            OrderItem.objects.create(order=o1, menu_item=created_items[0], item_name=created_items[0].name, price=created_items[0].price, quantity=1)
            OrderItem.objects.create(order=o1, menu_item=created_items[3], item_name=created_items[3].name, price=created_items[3].price, quantity=1)

            # Order 2: Delivered
            sub2 = Decimal("19.49")
            tax2 = (sub2 * Decimal("0.05")).quantize(Decimal("0.01"))
            tot2 = sub2 + tax2 + del_fee

            o2 = Order.objects.create(
                customer=cust_maya,
                customer_name="Maya Patel",
                customer_phone="+91 9877788899",
                delivery_address="Apartment 402, Green Orchid Heights, Tech City",
                special_instructions="Leave at the door.",
                subtotal=sub2,
                tax_amount=tax2,
                delivery_fee=del_fee,
                total_amount=tot2,
                payment_method='COD',
                payment_status='PENDING',
                status='DELIVERED'
            )
            OrderItem.objects.create(order=o2, menu_item=created_items[6], item_name=created_items[6].name, price=created_items[6].price, quantity=1)
            OrderItem.objects.create(order=o2, menu_item=created_items[8], item_name=created_items[8].name, price=created_items[8].price, quantity=1)
            self.stdout.write("  Created sample orders for Maya.")

        # 5. Create Sample Kitchen Document (Manage Files)
        admin_user = created_users['admin']
        if not KitchenFile.objects.exists():
            sample_content = b"KITCHEN SAFETY & HYGIENE AUDIT REPORT\nDate: 2026-11-19\nStatus: PASSED\nAuditor: Central Inspection Team\nTemperature: 3.8C\nCleanliness Score: 98/100"
            f = KitchenFile.objects.create(
                uploaded_by=admin_user,
                title="Weekly Cloud Kitchen Hygiene & Food Safety Certification",
                file_type="audit",
                description="Verified regulatory kitchen inspection and sanitization checklist."
            )
            f.file.save("kitchen_hygiene_certificate.txt", ContentFile(sample_content))
            self.stdout.write("  Created sample Kitchen File for Manage Files.")

        self.stdout.write(self.style.SUCCESS("Database seeded successfully with 2 roles (Customer & Admin)!"))
