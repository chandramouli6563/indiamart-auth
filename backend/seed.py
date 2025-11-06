import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import os
from pathlib import Path
from models import User, Category, Product, UserRole, Banner
from auth import get_password_hash
import uuid

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

async def seed_data():
    print("Starting data seeding...")
    
    # Clear existing data
    print("Clearing existing data...")
    await db.users.delete_many({})
    await db.categories.delete_many({})
    await db.products.delete_many({})
    await db.carts.delete_many({})
    await db.wishlists.delete_many({})
    await db.orders.delete_many({})
    await db.reviews.delete_many({})
    await db.chats.delete_many({})
    await db.banners.delete_many({})
    
    # Create test users
    print("Creating users...")
    buyer_user = User(
        name="John Buyer",
        email="buyer@test.com",
        password_hash=get_password_hash("password123"),
        role=UserRole.BUYER,
        phone="9876543210"
    )
    
    seller_user = User(
        name="Ramesh Electronics",
        email="seller@test.com",
        password_hash=get_password_hash("password123"),
        role=UserRole.SELLER,
        phone="+91 9876543210"
    )
    
    seller_user2 = User(
        name="Kumar Fashion Hub",
        email="seller2@test.com",
        password_hash=get_password_hash("password123"),
        role=UserRole.SELLER,
        phone="+91 9876543220"
    )
    
    await db.users.insert_one(buyer_user.dict())
    await db.users.insert_one(seller_user.dict())
    await db.users.insert_one(seller_user2.dict())
    print(f"Created users: {buyer_user.email}, {seller_user.email}, {seller_user2.email}")
    
    # Create categories
    print("Creating categories...")
    categories = [
        Category(name="Electronics", slug="electronics"),
        Category(name="Fashion", slug="fashion"),
        Category(name="Home & Kitchen", slug="home-kitchen"),
        Category(name="Automotive", slug="automotive"),
        Category(name="Industrial", slug="industrial"),
    ]
    
    for cat in categories:
        await db.categories.insert_one(cat.dict())
    print(f"Created {len(categories)} categories")
    
    # Create sample products
    print("Creating products...")
    products = [
        Product(
            title="Premium Wireless Headphones",
            slug="premium-wireless-headphones",
            description="High-quality wireless headphones with noise cancellation. Perfect for music lovers and professionals.",
            images=[],  # Add base64 images if needed
            price=2999.00,
            moq=1,
            unit="piece",
            category_id=categories[0].id,
            seller_id=seller_user.id,
            seller_name="Ramesh Electronics",
            seller_phone="+91 9876543210",
            seller_email="seller@test.com",
            specs={"Brand": "TechAudio", "Color": "Black", "Battery Life": "30 hours"},
            tags=["headphones", "wireless", "audio", "electronics"],
            stock=50,
            rating=4.5,
            review_count=25
        ),
        Product(
            title="Samsung Smart TV 43 Inch",
            slug="samsung-smart-tv-43-inch",
            description="Full HD Smart LED TV with built-in streaming apps and voice control.",
            images=[],
            price=34999.00,
            moq=1,
            unit="piece",
            category_id=categories[0].id,
            seller_id=seller_user.id,
            seller_name="Ramesh Electronics",
            seller_phone="+91 9876543210",
            seller_email="seller@test.com",
            specs={"Screen Size": "43 inches", "Resolution": "1920x1080", "Smart": "Yes"},
            tags=["tv", "smart tv", "led", "electronics"],
            stock=20,
            rating=4.2,
            review_count=15
        ),
        Product(
            title="Men's Casual T-Shirt",
            slug="mens-casual-t-shirt",
            description="Comfortable cotton t-shirt for everyday wear. Available in multiple colors.",
            images=[],
            price=499.00,
            moq=5,
            unit="piece",
            category_id=categories[1].id,
            seller_id=seller_user2.id,
            seller_name="Kumar Fashion Hub",
            seller_phone="+91 9876543220",
            seller_email="seller2@test.com",
            specs={"Material": "100% Cotton", "Fit": "Regular", "Care": "Machine Wash"},
            tags=["tshirt", "clothing", "men", "fashion"],
            stock=200,
            rating=4.0,
            review_count=50
        ),
        Product(
            title="Stainless Steel Cookware Set",
            slug="stainless-steel-cookware-set",
            description="Premium 5-piece stainless steel cookware set. Includes pans, pots, and lids.",
            images=[],
            price=3999.00,
            moq=1,
            unit="set",
            category_id=categories[2].id,
            seller_id=seller_user.id,
            seller_name="Ramesh Electronics",
            seller_phone="+91 9876543210",
            seller_email="seller@test.com",
            specs={"Material": "Stainless Steel", "Pieces": "5", "Dishwasher Safe": "Yes"},
            tags=["cookware", "kitchen", "steel", "cooking"],
            stock=30,
            rating=4.7,
            review_count=40
        ),
        Product(
            title="Car Floor Mats Set",
            slug="car-floor-mats-set",
            description="Universal fit car floor mats. Waterproof and easy to clean.",
            images=[],
            price=799.00,
            moq=1,
            unit="set",
            category_id=categories[3].id,
            seller_id=seller_user2.id,
            seller_name="Kumar Fashion Hub",
            seller_phone="+91 9876543220",
            seller_email="seller2@test.com",
            specs={"Material": "Rubber", "Color": "Black", "Universal": "Yes"},
            tags=["car", "mats", "automotive", "accessories"],
            stock=100,
            rating=4.3,
            review_count=30
        ),
        Product(
            title="Industrial Safety Helmet",
            slug="industrial-safety-helmet",
            description="Heavy-duty safety helmet for industrial use. Meets all safety standards.",
            images=[],
            price=599.00,
            moq=10,
            unit="piece",
            category_id=categories[4].id,
            seller_id=seller_user.id,
            seller_name="Ramesh Electronics",
            seller_phone="+91 9876543210",
            seller_email="seller@test.com",
            specs={"Material": "ABS Plastic", "Adjustable": "Yes", "Standard": "IS 2925"},
            tags=["safety", "helmet", "industrial", "ppe"],
            stock=500,
            rating=4.6,
            review_count=100
        ),
    ]
    
    for product in products:
        await db.products.insert_one(product.dict())
    print(f"Created {len(products)} products")
    
    # Create banners
    print("Creating banners...")
    banners = [
        Banner(
            title="Premium Electronics",
            subtitle="Wholesale Tech Components & Devices",
            image="https://images.unsplash.com/photo-1603732551681-2e91159b9dc2?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NTY2NzF8MHwxfHNlYXJjaHwxfHxlbGVjdHJvbmljc3xlbnwwfHx8Ymx1ZXwxNzYwNjgzMzE1fDA&ixlib=rb-4.1.0&q=85",
            link_type="category",
            link_id=categories[0].id,
            is_active=True,
            order=0
        ),
        Banner(
            title="Trusted B2B Marketplace",
            subtitle="Connect with Verified Suppliers Nationwide",
            image="https://images.unsplash.com/photo-1462556791646-c201b8241a94?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NTY2NzZ8MHwxfHNlYXJjaHwyfHxidXNpbmVzc3xlbnwwfHx8Ymx1ZXwxNzYwNjgzMzExfDA&ixlib=rb-4.1.0&q=85",
            link_type="none",
            is_active=True,
            order=1
        ),
        Banner(
            title="Industrial Equipment",
            subtitle="Heavy-Duty Manufacturing Solutions",
            image="https://images.pexels.com/photos/615670/pexels-photo-615670.jpeg",
            link_type="category",
            link_id=categories[4].id,
            is_active=True,
            order=2
        ),
    ]
    
    for banner in banners:
        await db.banners.insert_one(banner.dict())
    print(f"Created {len(banners)} banners")
    
    print("\n=== Seed Data Summary ===")
    print(f"Users: {await db.users.count_documents({})}")
    print(f"Categories: {await db.categories.count_documents({})}")
    print(f"Products: {await db.products.count_documents({})}")
    print(f"Banners: {await db.banners.count_documents({})}")
    print("\nTest Credentials:")
    print("Buyer - Email: buyer@test.com, Password: password123")
    print("Seller - Email: seller@test.com, Password: password123")
    print("\nSeeding completed successfully!")

if __name__ == "__main__":
    asyncio.run(seed_data())
    client.close()
