import os
from pathlib import Path
from django.core.management.base import BaseCommand
from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFont
import io

from accounts.models import CustomUser, Address
from products.models import Category, Product, ProductImage
from reviews.models import Review
from orders.models import Order, OrderItem, Payment

class Command(BaseCommand):
    help = "Seeds database with initial categories, realistic products, images, users, and orders."

    def create_placeholder_image(self, text, bg_color, size=(600, 600)):
        image = Image.new('RGB', size, color=bg_color)
        draw = ImageDraw.Draw(image)
        
        # Draw elegant inner border & gradient shape
        w, h = size
        draw.rectangle([20, 20, w-20, h-20], outline=(255, 255, 255, 180), width=3)
        
        # Text drawing
        try:
            font = ImageFont.truetype("arial.ttf", 36)
            sub_font = ImageFont.truetype("arial.ttf", 20)
        except IOError:
            font = ImageFont.load_default()
            sub_font = ImageFont.load_default()

        # Draw main text in center
        draw.text((w/2, h/2 - 20), text, fill=(255, 255, 255), anchor="mm", font=font)
        draw.text((w/2, h/2 + 30), "VELORA STORE", fill=(240, 240, 240), anchor="mm", font=sub_font)
        
        buffer = io.BytesIO()
        image.save(buffer, format='JPEG', quality=90)
        return ContentFile(buffer.getvalue(), name=f"{text.lower().replace(' ', '_')[:15]}.jpg")

    def handle(self, *args, **options):
        self.stdout.write("Starting database seeding...")

        # Ensure media directory exists
        media_dir = Path(settings.MEDIA_ROOT)
        media_dir.mkdir(parents=True, exist_ok=True)
        (media_dir / 'products').mkdir(parents=True, exist_ok=True)
        (media_dir / 'categories').mkdir(parents=True, exist_ok=True)

        # 1. Create Superuser (Admin)
        admin_email = "admin@example.com"
        admin_user, created = CustomUser.objects.get_or_create(
            email=admin_email,
            defaults={
                'username': 'admin',
                'first_name': 'Admin',
                'last_name': 'User',
                'user_type': 'admin',
                'is_staff': True,
                'is_superuser': True,
                'mobile_number': '+19876543210'
            }
        )
        if created or not admin_user.check_password('admin123'):
            admin_user.set_password('admin123')
            admin_user.save()
            self.stdout.write(self.style.SUCCESS("Superuser created: admin@example.com / admin123"))

        # 2. Create Sample Customer
        customer_email = "customer@example.com"
        customer, created = CustomUser.objects.get_or_create(
            email=customer_email,
            defaults={
                'username': 'johndoe',
                'first_name': 'John',
                'last_name': 'Doe',
                'user_type': 'customer',
                'mobile_number': '+1234567890'
            }
        )
        if created or not customer.check_password('customer123'):
            customer.set_password('customer123')
            customer.save()
            self.stdout.write(self.style.SUCCESS("Sample Customer created: customer@example.com / customer123"))

        # Customer Address
        Address.objects.get_or_create(
            user=customer,
            is_default=True,
            defaults={
                'full_name': 'John Doe',
                'mobile': '+1234567890',
                'email': 'customer@example.com',
                'address_line': '742 Evergreen Terrace',
                'city': 'Springfield',
                'state': 'New York',
                'pincode': '10001'
            }
        )

        # 3. Create Categories
        categories_data = [
            ("Men's Clothing", "Stylish jacket, shirts, denim and formal menswear.", "#3b82f6"),
            ("Women's Clothing", "Trendy dresses, tops, outerwear and ethnic wear.", "#ec4899"),
            ("Electronics", "Smartphones, noise-canceling headphones, laptops and smartwatches.", "#6366f1"),
            ("Shoes", "Athletic running shoes, casual sneakers and luxury leather boots.", "#f59e0b"),
            ("Beauty", "Skincare serums, luxury perfumes and cosmetic products.", "#10b981"),
            ("Accessories", "Designer sunglasses, leather belts and chronograph watches.", "#8b5cf6"),
            ("Home & Kitchen", "Modern cookware sets, coffee makers and ambient decor.", "#06b6d4"),
            ("Bags", "Travel backpacks, leather messenger bags and handbags.", "#64748b"),
        ]

        category_objs = {}
        for cat_name, cat_desc, color in categories_data:
            cat, created = Category.objects.get_or_create(
                name=cat_name,
                defaults={'description': cat_desc}
            )
            if not cat.image:
                img_file = self.create_placeholder_image(cat_name, color, (400, 400))
                cat.image.save(f"cat_{cat.slug}.jpg", img_file, save=True)
            category_objs[cat_name] = cat
            self.stdout.write(f"Category: {cat_name}")

        # 4. Create 20+ Realistic Products
        products_data = [
            # Men's Clothing
            {
                "category": "Men's Clothing",
                "name": "Classic Navy Tailored Blazer",
                "brand": "Raymond & Co",
                "description": "Premium wool-blend tailored suit jacket with notch lapel, dual vents, and breathable lining. Perfect for formal business meetings and evening dinners.",
                "price": 3499.00,
                "discount_price": 2799.00,
                "stock": 25,
                "sizes": "S, M, L, XL, XXL",
                "colors": "Navy Blue, Charcoal Gray, Black",
                "is_featured": True,
                "bg_color": "#1e3a8a"
            },
            {
                "category": "Men's Clothing",
                "name": "Slim-Fit Oxford Denim Shirt",
                "brand": "Levi's",
                "description": "100% combed cotton denim shirt featuring a button-down collar, curved hemline, and durable chest pocket.",
                "price": 1499.00,
                "discount_price": 1199.00,
                "stock": 40,
                "sizes": "S, M, L, XL",
                "colors": "Light Blue, Dark Indigo",
                "is_featured": True,
                "bg_color": "#2563eb"
            },
            {
                "category": "Men's Clothing",
                "name": "Urban Fleece Hoodie Jacket",
                "brand": "Nike Apparel",
                "description": "Ultra-soft cotton fleece hooded sweatshirt with kangaroo pocket, ribbed cuffs, and adjustable drawstring.",
                "price": 1899.00,
                "discount_price": 1499.00,
                "stock": 30,
                "sizes": "M, L, XL",
                "colors": "Heather Gray, Jet Black, Forest Green",
                "is_featured": False,
                "bg_color": "#475569"
            },

            # Women's Clothing
            {
                "category": "Women's Clothing",
                "name": "Floral Chiffon Midi Summer Dress",
                "brand": "Zara Wear",
                "description": "Lightweight breathable chiffon fabric with vibrant floral print, wrap waist tie, and elegant ruffle hem.",
                "price": 2499.00,
                "discount_price": 1899.00,
                "stock": 18,
                "sizes": "XS, S, M, L",
                "colors": "Rose Pink, Floral White, Emerald",
                "is_featured": True,
                "bg_color": "#db2777"
            },
            {
                "category": "Women's Clothing",
                "name": "High-Waist Stretch Denim Jeans",
                "brand": "Mango",
                "description": "Flattering high-rise slim stretch denim designed for shape retention and all-day comfort.",
                "price": 1999.00,
                "discount_price": None,
                "stock": 35,
                "sizes": "26, 28, 30, 32",
                "colors": "Classic Blue, Washed Black",
                "is_featured": False,
                "bg_color": "#3b82f6"
            },
            {
                "category": "Women's Clothing",
                "name": "Cashmere Blend Knit Sweater",
                "brand": "H&M Premium",
                "description": "Soft knit crewneck sweater crafted from fine Mongolian cashmere wool blend.",
                "price": 2999.00,
                "discount_price": 2299.00,
                "stock": 12,
                "sizes": "S, M, L",
                "colors": "Beige, Powder Blue, Off-White",
                "is_featured": True,
                "bg_color": "#e11d48"
            },

            # Electronics
            {
                "category": "Electronics",
                "name": "Noise-Canceling Wireless Headphones",
                "brand": "Sony",
                "description": "Industry-leading active noise canceling, 30-hour battery life, touch controls, and crystal-clear hands-free mic.",
                "price": 12999.00,
                "discount_price": 9999.00,
                "stock": 15,
                "sizes": "Standard",
                "colors": "Matte Black, Silver",
                "is_featured": True,
                "bg_color": "#0f172a"
            },
            {
                "category": "Electronics",
                "name": "Ultra-Slim OLED Smartwatch",
                "brand": "Samsung",
                "description": "Health tracking smartwatch with heart rate monitoring, GPS, sleep analysis, and water resistance up to 50m.",
                "price": 8999.00,
                "discount_price": 6999.00,
                "stock": 20,
                "sizes": "40mm, 44mm",
                "colors": "Graphite, Rose Gold, Silver",
                "is_featured": True,
                "bg_color": "#4f46e5"
            },
            {
                "category": "Electronics",
                "name": "Portable Waterproof Bluetooth Speaker",
                "brand": "JBL Sound",
                "description": "Powerful 360-degree deep bass sound, IPX7 waterproof rating, and up to 12 hours of continuous playback.",
                "price": 3499.00,
                "discount_price": 2799.00,
                "stock": 28,
                "sizes": "Compact",
                "colors": "Ocean Blue, Stealth Black, Red",
                "is_featured": False,
                "bg_color": "#0284c7"
            },

            # Shoes
            {
                "category": "Shoes",
                "name": "Air Cushion Running Sneakers",
                "brand": "Nike",
                "description": "Responsive air cushioning system, breathable mesh upper, and high-traction rubber outsole for long distance runs.",
                "price": 4999.00,
                "discount_price": 3799.00,
                "stock": 30,
                "sizes": "7, 8, 9, 10, 11",
                "colors": "White/Red, All Black, Royal Blue",
                "is_featured": True,
                "bg_color": "#d97706"
            },
            {
                "category": "Shoes",
                "name": "Handcrafted Leather Chelsea Boots",
                "brand": "Clarks",
                "description": "Genuine full-grain leather boots with elastic side gussets and durable stacked heel for sophisticated style.",
                "price": 5999.00,
                "discount_price": 4499.00,
                "stock": 14,
                "sizes": "8, 9, 10, 11",
                "colors": "Tan Brown, Dark Chocolate, Black",
                "is_featured": True,
                "bg_color": "#92400e"
            },
            {
                "category": "Shoes",
                "name": "Casual Canvas Skate Sneakers",
                "brand": "Vans",
                "description": "Classic low-top canvas shoes with signature waffle outsole and reinforced toe caps.",
                "price": 2299.00,
                "discount_price": None,
                "stock": 50,
                "sizes": "6, 7, 8, 9, 10",
                "colors": "Black/White, Navy Blue",
                "is_featured": False,
                "bg_color": "#b45309"
            },

            # Beauty
            {
                "category": "Beauty",
                "name": "Hydrating Hyaluronic Acid Serum",
                "brand": "The Ordinary",
                "description": "Intense hydrating facial serum with pure hyaluronic acid and Vitamin B5 for plump, radiant skin.",
                "price": 999.00,
                "discount_price": 799.00,
                "stock": 60,
                "sizes": "30ml, 60ml",
                "colors": "Clear",
                "is_featured": True,
                "bg_color": "#059669"
            },
            {
                "category": "Beauty",
                "name": "Luxury Eau De Parfum (100ml)",
                "brand": "Chanel",
                "description": "Captivating floral woody fragrance with notes of bergamot, jasmine, and sandalwood.",
                "price": 6999.00,
                "discount_price": 5499.00,
                "stock": 15,
                "sizes": "100ml",
                "colors": "Gold Mist",
                "is_featured": False,
                "bg_color": "#047857"
            },

            # Accessories
            {
                "category": "Accessories",
                "name": "Polarized Aviator Sunglasses",
                "brand": "Ray-Ban",
                "description": "Classic metal frame aviators featuring 100% UV400 protection polarized lenses.",
                "price": 4499.00,
                "discount_price": 3499.00,
                "stock": 22,
                "sizes": "Medium",
                "colors": "Gold/Green, Silver/Black",
                "is_featured": True,
                "bg_color": "#7c3aed"
            },
            {
                "category": "Accessories",
                "name": "Genuine Leather Bifold Wallet",
                "brand": "Fossil",
                "description": "RFID-blocking genuine cowhide leather wallet with 8 card slots and dual currency compartments.",
                "price": 1299.00,
                "discount_price": 999.00,
                "stock": 40,
                "sizes": "Standard",
                "colors": "Brown, Black",
                "is_featured": False,
                "bg_color": "#6d28d9"
            },

            # Home & Kitchen
            {
                "category": "Home & Kitchen",
                "name": "Automatic Espresso Coffee Maker",
                "brand": "DeLonghi",
                "description": "15-bar pump pressure espresso machine with integrated milk frother for lattes and cappuccinos.",
                "price": 9999.00,
                "discount_price": 7999.00,
                "stock": 10,
                "sizes": "1.2L Water Tank",
                "colors": "Stainless Steel, Piano Black",
                "is_featured": True,
                "bg_color": "#0891b2"
            },
            {
                "category": "Home & Kitchen",
                "name": "Non-Stick Granite Cookware Set (10 Pcs)",
                "brand": "T-fal",
                "description": "Scratch-resistant non-stick granite cookware including frying pans, saucepans, and tempered glass lids.",
                "price": 5999.00,
                "discount_price": 4499.00,
                "stock": 15,
                "sizes": "10 Piece Set",
                "colors": "Granite Gray",
                "is_featured": False,
                "bg_color": "#0e7490"
            },

            # Bags
            {
                "category": "Bags",
                "name": "Water-Resistant Laptop Backpack",
                "brand": "Samsonite",
                "description": "Ergonomic travel backpack fits up to 15.6-inch laptops with USB charging port and anti-theft back pocket.",
                "price": 2499.00,
                "discount_price": 1899.00,
                "stock": 35,
                "sizes": "25L Capacity",
                "colors": "Charcoal Black, Navy Blue",
                "is_featured": True,
                "bg_color": "#475569"
            },
            {
                "category": "Bags",
                "name": "Genuine Leather Shoulder Tote Bag",
                "brand": "Coach",
                "description": "Spacious soft pebbled leather tote bag with top zip closure and interior organizational pockets.",
                "price": 7999.00,
                "discount_price": 5999.00,
                "stock": 8,
                "sizes": "Large Tote",
                "colors": "Cognac Brown, Black",
                "is_featured": True,
                "bg_color": "#334155"
            },
        ]

        for pdata in products_data:
            cat_obj = category_objs[pdata["category"]]
            product, created = Product.objects.get_or_create(
                name=pdata["name"],
                category=cat_obj,
                defaults={
                    'brand': pdata["brand"],
                    'description': pdata["description"],
                    'price': pdata["price"],
                    'discount_price': pdata["discount_price"],
                    'stock': pdata["stock"],
                    'sizes': pdata["sizes"],
                    'colors': pdata["colors"],
                    'is_featured': pdata["is_featured"],
                }
            )
            # Update price/discount_price if already exists
            product.price = pdata["price"]
            product.discount_price = pdata["discount_price"]
            product.save()

            if not product.main_image:
                img_file = self.create_placeholder_image(product.name, pdata["bg_color"], (600, 600))
                product.main_image.save(f"prod_{product.slug}.jpg", img_file, save=True)

                # Add 2 additional gallery images
                for i in range(1, 3):
                    gallery_file = self.create_placeholder_image(f"{product.name} View {i}", pdata["bg_color"], (600, 600))
                    ProductImage.objects.create(product=product, image=gallery_file)

            self.stdout.write(f"Product updated/created: {product.name} (Rs.{product.price})")

        # 5. Create Sample Product Reviews
        sample_reviews = [
            (5, "Exceptional Quality!", "Absolutely love this item! The build quality and finish exceeded my expectations. Highly recommended!"),
            (4, "Great Value for Money", "Very good product. Performs as advertised and shipping was very fast. Will purchase again."),
            (5, "Must-have Item!", "Super impressed with the design and quality. 5 stars all the way!"),
        ]

        products_all = list(Product.objects.all()[:10])
        for i, prod in enumerate(products_all):
            rating, title, comment = sample_reviews[i % len(sample_reviews)]
            Review.objects.get_or_create(
                product=prod,
                user=customer,
                defaults={
                    'rating': rating,
                    'title': title,
                    'comment': comment
                }
            )

        # 6. Create Sample Orders for Customer
        first_product = products_all[0]
        second_product = products_all[1]

        order, created = Order.objects.get_or_create(
            order_number="ORD-20260811-TEST1",
            defaults={
                'user': customer,
                'full_name': 'John Doe',
                'mobile': '+1234567890',
                'email': 'customer@example.com',
                'address_line': '742 Evergreen Terrace',
                'city': 'Springfield',
                'state': 'New York',
                'pincode': '10001',
                'subtotal': first_product.get_effective_price + second_product.get_effective_price,
                'discount_amount': 0.00,
                'shipping_fee': 0.00,
                'total_amount': first_product.get_effective_price + second_product.get_effective_price,
                'payment_method': 'COD',
                'payment_status': 'Pending',
                'order_status': Order.STATUS_SHIPPED
            }
        )
        if created:
            OrderItem.objects.create(
                order=order,
                product=first_product,
                product_name=first_product.name,
                price=first_product.get_effective_price,
                quantity=1,
                size='M',
                color='Blue'
            )
            OrderItem.objects.create(
                order=order,
                product=second_product,
                product_name=second_product.name,
                price=second_product.get_effective_price,
                quantity=1,
                size='L',
                color='Black'
            )
            Payment.objects.create(
                order=order,
                payment_method='COD',
                transaction_id='TXN-COD-TEST1',
                amount=order.total_amount,
                status='Pending'
            )

        self.stdout.write(self.style.SUCCESS("Successfully seeded database with sample categories, products, reviews, and orders!"))
