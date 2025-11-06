from fastapi import FastAPI, APIRouter, HTTPException, Depends, Query
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from typing import List, Optional
from datetime import datetime
import re
import socketio

from models import (
    User, UserCreate, UserLogin, UserResponse, Token,
    Category, CategoryCreate, Product, ProductCreate,
    Wishlist, Cart, CartItemAdd, CartItem,
    Order, OrderCreate, Review, ReviewCreate,
    Chat, ChatCreate, Message, MessageSend, UserRole,
    Banner, BannerCreate, UserAddress, AddressCreate, AddressUpdate
)
from auth import (
    get_password_hash, verify_password, create_access_token, get_current_user
)

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Socket.IO setup
sio = socketio.AsyncServer(
    async_mode='asgi',
    cors_allowed_origins='*',
    logger=True,
    engineio_logger=True
)

# Create the main app without a prefix
app = FastAPI(title="IndiaMART Marketplace API")

# Wrap with Socket.IO
socket_app = socketio.ASGIApp(sio, app)

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Helper function to create slug
def create_slug(text: str) -> str:
    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')

# ==================== AUTH ROUTES ====================
@api_router.post("/auth/signup", response_model=Token)
async def signup(user_data: UserCreate):
    # Check if user exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user_dict = user_data.dict()
    user_dict['password_hash'] = get_password_hash(user_dict.pop('password'))
    user = User(**user_dict)
    
    await db.users.insert_one(user.dict())
    
    # Create token
    access_token = create_access_token(data={"sub": user.id, "email": user.email, "role": user.role})
    
    return Token(
        access_token=access_token,
        user=UserResponse(**user.dict())
    )

@api_router.post("/auth/login", response_model=Token)
async def login(credentials: UserLogin):
    # Find user
    user_data = await db.users.find_one({"email": credentials.email})
    if not user_data:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Verify password
    if not verify_password(credentials.password, user_data['password_hash']):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    user = User(**user_data)
    
    # Create token
    access_token = create_access_token(data={"sub": user.id, "email": user.email, "role": user.role})
    
    return Token(
        access_token=access_token,
        user=UserResponse(**user.dict())
    )

@api_router.get("/auth/me", response_model=UserResponse)
async def get_current_user_info(user_id: str = Depends(get_current_user)):
    user_data = await db.users.find_one({"id": user_id})
    if not user_data:
        raise HTTPException(status_code=404, detail="User not found")
    return UserResponse(**user_data)

# ==================== USER ROUTES ====================
@api_router.put("/users/update", response_model=UserResponse)
async def update_user(
    name: Optional[str] = None,
    phone: Optional[str] = None,
    user_id: str = Depends(get_current_user)
):
    user_data = await db.users.find_one({"id": user_id})
    if not user_data:
        raise HTTPException(status_code=404, detail="User not found")
    
    update_fields = {}
    if name:
        update_fields['name'] = name
    if phone:
        update_fields['phone'] = phone
    
    if update_fields:
        update_fields['updated_at'] = datetime.utcnow()
        await db.users.update_one(
            {"id": user_id},
            {"$set": update_fields}
        )
    
    updated_user = await db.users.find_one({"id": user_id})
    return UserResponse(**updated_user)

# ==================== CATEGORY ROUTES ====================
@api_router.get("/categories", response_model=List[Category])
async def get_categories(parent_id: Optional[str] = None):
    query = {"parent_id": parent_id} if parent_id else {"parent_id": None}
    categories = await db.categories.find(query).to_list(1000)
    return [Category(**cat) for cat in categories]

@api_router.post("/categories", response_model=Category)
async def create_category(
    category_data: CategoryCreate,
    user_id: str = Depends(get_current_user)
):
    # Check if user is admin/seller
    user_data = await db.users.find_one({"id": user_id})
    if user_data['role'] not in [UserRole.ADMIN, UserRole.SELLER]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    category = Category(
        **category_data.dict(),
        slug=create_slug(category_data.name)
    )
    await db.categories.insert_one(category.dict())
    return category

# ==================== PRODUCT ROUTES ====================
@api_router.get("/products", response_model=List[Product])
async def get_products(
    search: Optional[str] = None,
    category: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    sort: Optional[str] = "created_at",
    skip: int = 0,
    limit: int = 20
):
    query = {}
    
    if search:
        query["$or"] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}},
            {"tags": {"$in": [re.compile(search, re.IGNORECASE)]}}
        ]
    
    if category:
        query["category_id"] = category
    
    if min_price is not None or max_price is not None:
        query["price"] = {}
        if min_price is not None:
            query["price"]["$gte"] = min_price
        if max_price is not None:
            query["price"]["$lte"] = max_price
    
    sort_field = sort if sort in ["price", "created_at", "rating"] else "created_at"
    products = await db.products.find(query).sort(sort_field, -1).skip(skip).limit(limit).to_list(limit)
    
    return [Product(**prod) for prod in products]

@api_router.get("/products/{product_id}", response_model=Product)
async def get_product(product_id: str):
    product_data = await db.products.find_one({"id": product_id})
    if not product_data:
        raise HTTPException(status_code=404, detail="Product not found")
    return Product(**product_data)

@api_router.post("/products", response_model=Product)
async def create_product(
    product_data: ProductCreate,
    user_id: str = Depends(get_current_user)
):
    # Check if user is seller
    user_data = await db.users.find_one({"id": user_id})
    if user_data['role'] not in [UserRole.SELLER, UserRole.ADMIN]:
        raise HTTPException(status_code=403, detail="Only sellers can create products")
    
    product = Product(
        **product_data.dict(),
        seller_id=user_id,
        seller_name=user_data.get('name'),
        seller_phone=user_data.get('phone'),
        seller_email=user_data.get('email'),
        slug=create_slug(product_data.title)
    )
    await db.products.insert_one(product.dict())
    return product

@api_router.put("/products/{product_id}", response_model=Product)
async def update_product(
    product_id: str,
    product_data: ProductCreate,
    user_id: str = Depends(get_current_user)
):
    # Check if product exists and user is owner
    existing_product = await db.products.find_one({"id": product_id})
    if not existing_product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    if existing_product['seller_id'] != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    updated_data = product_data.dict()
    updated_data['updated_at'] = datetime.utcnow()
    updated_data['slug'] = create_slug(product_data.title)
    
    await db.products.update_one(
        {"id": product_id},
        {"$set": updated_data}
    )
    
    updated_product = await db.products.find_one({"id": product_id})
    return Product(**updated_product)

@api_router.delete("/products/{product_id}")
async def delete_product(
    product_id: str,
    user_id: str = Depends(get_current_user)
):
    # Check if product exists and user is owner
    existing_product = await db.products.find_one({"id": product_id})
    if not existing_product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    if existing_product['seller_id'] != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    await db.products.delete_one({"id": product_id})
    return {"message": "Product deleted successfully"}

@api_router.get("/products/seller/{seller_id}", response_model=List[Product])
async def get_seller_products(
    seller_id: str,
    skip: int = 0,
    limit: int = 20
):
    products = await db.products.find({"seller_id": seller_id}).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    return [Product(**prod) for prod in products]

# ==================== WISHLIST ROUTES ====================
@api_router.get("/wishlist")
async def get_wishlist(user_id: str = Depends(get_current_user)):
    wishlist = await db.wishlists.find_one({"user_id": user_id})
    if not wishlist:
        wishlist = Wishlist(user_id=user_id).dict()
        await db.wishlists.insert_one(wishlist)
    
    # Get product details
    product_ids = wishlist.get('product_ids', [])
    products = []
    for pid in product_ids:
        product = await db.products.find_one({"id": pid})
        if product:
            products.append(Product(**product))
    
    return {"products": products}

@api_router.post("/wishlist/{product_id}")
async def add_to_wishlist(product_id: str, user_id: str = Depends(get_current_user)):
    wishlist = await db.wishlists.find_one({"user_id": user_id})
    
    if not wishlist:
        wishlist = Wishlist(user_id=user_id, product_ids=[product_id])
        await db.wishlists.insert_one(wishlist.dict())
    else:
        if product_id not in wishlist.get('product_ids', []):
            await db.wishlists.update_one(
                {"user_id": user_id},
                {"$push": {"product_ids": product_id}, "$set": {"updated_at": datetime.utcnow()}}
            )
    
    return {"message": "Added to wishlist"}

@api_router.delete("/wishlist/{product_id}")
async def remove_from_wishlist(product_id: str, user_id: str = Depends(get_current_user)):
    await db.wishlists.update_one(
        {"user_id": user_id},
        {"$pull": {"product_ids": product_id}, "$set": {"updated_at": datetime.utcnow()}}
    )
    return {"message": "Removed from wishlist"}

# ==================== CART ROUTES ====================
@api_router.get("/cart")
async def get_cart(user_id: str = Depends(get_current_user)):
    cart = await db.carts.find_one({"user_id": user_id})
    if not cart:
        cart = Cart(user_id=user_id).dict()
        await db.carts.insert_one(cart)
        return {"items": [], "total": 0}
    
    # Get product details for each item
    items_with_details = []
    total = 0
    for item in cart.get('items', []):
        product = await db.products.find_one({"id": item['product_id']})
        if product:
            items_with_details.append({
                **item,
                "product": Product(**product).dict()
            })
            total += item['price_snapshot'] * item['quantity']
    
    return {"items": items_with_details, "total": total}

@api_router.post("/cart/add")
async def add_to_cart(item: CartItemAdd, user_id: str = Depends(get_current_user)):
    # Get product
    product = await db.products.find_one({"id": item.product_id})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    cart = await db.carts.find_one({"user_id": user_id})
    
    cart_item = CartItem(
        product_id=item.product_id,
        quantity=item.quantity,
        price_snapshot=product['price']
    )
    
    if not cart:
        cart = Cart(user_id=user_id, items=[cart_item.dict()])
        await db.carts.insert_one(cart.dict())
    else:
        # Check if item exists
        existing_items = cart.get('items', [])
        found = False
        for i, existing_item in enumerate(existing_items):
            if existing_item['product_id'] == item.product_id:
                existing_items[i]['quantity'] += item.quantity
                found = True
                break
        
        if not found:
            existing_items.append(cart_item.dict())
        
        await db.carts.update_one(
            {"user_id": user_id},
            {"$set": {"items": existing_items, "updated_at": datetime.utcnow()}}
        )
    
    return {"message": "Added to cart"}

@api_router.post("/cart/update")
async def update_cart_item(
    product_id: str = Query(...),
    quantity: int = Query(...),
    user_id: str = Depends(get_current_user)
):
    cart = await db.carts.find_one({"user_id": user_id})
    if not cart:
        raise HTTPException(status_code=404, detail="Cart not found")
    
    items = cart.get('items', [])
    for item in items:
        if item['product_id'] == product_id:
            item['quantity'] = quantity
            break
    
    await db.carts.update_one(
        {"user_id": user_id},
        {"$set": {"items": items, "updated_at": datetime.utcnow()}}
    )
    
    return {"message": "Cart updated"}

@api_router.delete("/cart/remove/{product_id}")
async def remove_from_cart(product_id: str, user_id: str = Depends(get_current_user)):
    await db.carts.update_one(
        {"user_id": user_id},
        {"$pull": {"items": {"product_id": product_id}}, "$set": {"updated_at": datetime.utcnow()}}
    )
    return {"message": "Removed from cart"}

# ==================== ORDER ROUTES ====================
@api_router.post("/orders/create", response_model=Order)
async def create_order(order_data: OrderCreate, user_id: str = Depends(get_current_user)):
    # Calculate total
    total = sum(item.price * item.quantity for item in order_data.items)
    
    order = Order(
        user_id=user_id,
        items=[item.dict() for item in order_data.items],
        shipping_address=order_data.shipping_address.dict(),
        total=total,
        status_history=[{
            "status": "pending",
            "timestamp": datetime.utcnow().isoformat()
        }]
    )
    
    await db.orders.insert_one(order.dict())
    
    # Clear cart
    await db.carts.update_one(
        {"user_id": user_id},
        {"$set": {"items": [], "updated_at": datetime.utcnow()}}
    )
    
    return order

@api_router.get("/orders", response_model=List[Order])
async def get_orders(user_id: str = Depends(get_current_user)):
    orders = await db.orders.find({"user_id": user_id}).sort("created_at", -1).to_list(100)
    return [Order(**order) for order in orders]

@api_router.get("/orders/{order_id}", response_model=Order)
async def get_order(order_id: str, user_id: str = Depends(get_current_user)):
    order_data = await db.orders.find_one({"id": order_id, "user_id": user_id})
    if not order_data:
        raise HTTPException(status_code=404, detail="Order not found")
    return Order(**order_data)

# ==================== RAZORPAY PAYMENT ROUTES ====================
@api_router.post("/orders/razorpay/create")
async def create_razorpay_order(order_data: OrderCreate, user_id: str = Depends(get_current_user)):
    """Create a Razorpay order and return order_id for payment"""
    import razorpay
    import hmac
    import hashlib
    
    # Calculate total
    total = sum(item.price * item.quantity for item in order_data.items)
    
    # Initialize Razorpay client
    razorpay_key_id = os.getenv('RAZORPAY_KEY_ID')
    razorpay_key_secret = os.getenv('RAZORPAY_KEY_SECRET')
    
    if not razorpay_key_id or not razorpay_key_secret:
        raise HTTPException(status_code=500, detail="Razorpay credentials not configured")
    
    client = razorpay.Client(auth=(razorpay_key_id, razorpay_key_secret))
    
    # Create Razorpay order
    razorpay_order = client.order.create({
        'amount': int(total * 100),  # Amount in paise
        'currency': 'INR',
        'payment_capture': 1
    })
    
    # Create order in database with pending status
    order = Order(
        user_id=user_id,
        items=[item.dict() for item in order_data.items],
        shipping_address=order_data.shipping_address.dict(),
        total=total,
        payment_id=razorpay_order['id'],
        status="pending",
        status_history=[{
            "status": "pending",
            "timestamp": datetime.utcnow().isoformat()
        }]
    )
    
    await db.orders.insert_one(order.dict())
    
    return {
        "order_id": razorpay_order['id'],
        "amount": total,
        "currency": "INR",
        "key": razorpay_key_id,
        "db_order_id": order.id
    }

@api_router.post("/orders/razorpay/verify")
async def verify_razorpay_payment(
    razorpay_payment_id: str,
    razorpay_order_id: str,
    razorpay_signature: str,
    user_id: str = Depends(get_current_user)
):
    """Verify Razorpay payment signature"""
    import hmac
    import hashlib
    
    razorpay_key_secret = os.getenv('RAZORPAY_KEY_SECRET')
    
    if not razorpay_key_secret:
        raise HTTPException(status_code=500, detail="Razorpay credentials not configured")
    
    # Verify signature
    generated_signature = hmac.new(
        razorpay_key_secret.encode(),
        f"{razorpay_order_id}|{razorpay_payment_id}".encode(),
        hashlib.sha256
    ).hexdigest()
    
    if generated_signature != razorpay_signature:
        raise HTTPException(status_code=400, detail="Invalid payment signature")
    
    # Update order status
    order = await db.orders.find_one({"payment_id": razorpay_order_id, "user_id": user_id})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    await db.orders.update_one(
        {"id": order['id']},
        {
            "$set": {
                "status": "confirmed",
                "payment_status": "paid",
                "razorpay_payment_id": razorpay_payment_id,
                "updated_at": datetime.utcnow()
            },
            "$push": {
                "status_history": {
                    "status": "confirmed",
                    "timestamp": datetime.utcnow().isoformat()
                }
            }
        }
    )
    
    # Clear user's cart
    await db.carts.update_one(
        {"user_id": user_id},
        {"$set": {"items": [], "updated_at": datetime.utcnow()}}
    )
    
    return {
        "success": True,
        "message": "Payment verified successfully",
        "order_id": order['id']
    }

# ==================== REVIEW ROUTES ====================
@api_router.post("/reviews", response_model=Review)
async def create_review(review_data: ReviewCreate, user_id: str = Depends(get_current_user)):
    # Get user info
    user_data = await db.users.find_one({"id": user_id})
    
    review = Review(
        **review_data.dict(),
        user_id=user_id,
        user_name=user_data['name']
    )
    
    await db.reviews.insert_one(review.dict())
    
    # Update product rating
    reviews = await db.reviews.find({"product_id": review_data.product_id}).to_list(1000)
    avg_rating = sum(r['rating'] for r in reviews) / len(reviews)
    
    await db.products.update_one(
        {"id": review_data.product_id},
        {"$set": {"rating": avg_rating, "review_count": len(reviews)}}
    )
    
    return review

@api_router.get("/reviews/{product_id}", response_model=List[Review])
async def get_product_reviews(product_id: str):
    reviews = await db.reviews.find({"product_id": product_id}).sort("created_at", -1).to_list(100)
    return [Review(**review) for review in reviews]

# ==================== CHAT ROUTES ====================
@api_router.post("/chat/create", response_model=Chat)
async def create_chat(chat_data: ChatCreate, user_id: str = Depends(get_current_user)):
    # Check if chat already exists
    existing_chat = await db.chats.find_one({
        "participants": {"$all": [user_id, chat_data.recipient_id]},
        "product_id": chat_data.product_id
    })
    
    if existing_chat:
        return Chat(**existing_chat)
    
    messages = []
    if chat_data.initial_message:
        messages = [Message(
            sender_id=user_id,
            text=chat_data.initial_message
        ).dict()]
    
    chat = Chat(
        participants=[user_id, chat_data.recipient_id],
        product_id=chat_data.product_id,
        messages=messages
    )
    
    await db.chats.insert_one(chat.dict())
    return chat

@api_router.get("/chat", response_model=List[Chat])
async def get_chats(user_id: str = Depends(get_current_user)):
    chats = await db.chats.find({"participants": user_id}).sort("updated_at", -1).to_list(100)
    return [Chat(**chat) for chat in chats]

@api_router.get("/chat/{chat_id}", response_model=Chat)
async def get_chat(chat_id: str, user_id: str = Depends(get_current_user)):
    chat_data = await db.chats.find_one({"id": chat_id, "participants": user_id})
    if not chat_data:
        raise HTTPException(status_code=404, detail="Chat not found")
    return Chat(**chat_data)

@api_router.post("/chat/{chat_id}/message")
async def send_message(
    chat_id: str,
    text: str = Query(...),
    user_id: str = Depends(get_current_user)
):
    chat = await db.chats.find_one({"id": chat_id, "participants": user_id})
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    
    message = Message(sender_id=user_id, text=text)
    
    await db.chats.update_one(
        {"id": chat_id},
        {
            "$push": {"messages": message.dict()},
            "$set": {"updated_at": datetime.utcnow()}
        }
    )
    
    return {"message": "Message sent"}

# ==================== BANNER ROUTES ====================
@api_router.get("/banners", response_model=List[Banner])
async def get_banners():
    banners = await db.banners.find({"is_active": True}).sort("order", 1).to_list(100)
    return [Banner(**banner) for banner in banners]

@api_router.post("/banners", response_model=Banner)
async def create_banner(
    banner_data: BannerCreate,
    user_id: str = Depends(get_current_user)
):
    # Check if user is admin
    user_data = await db.users.find_one({"id": user_id})
    if user_data['role'] != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Only admins can create banners")
    
    banner = Banner(**banner_data.dict())
    await db.banners.insert_one(banner.dict())
    return banner

# ==================== ADDRESS ROUTES ====================
@api_router.get("/address", response_model=List[UserAddress])
async def get_user_addresses(user_id: str = Depends(get_current_user)):
    addresses = await db.addresses.find({"user_id": user_id}).to_list(100)
    return [UserAddress(**addr) for addr in addresses]

@api_router.post("/address", response_model=UserAddress)
async def create_address(
    address_data: AddressCreate,
    user_id: str = Depends(get_current_user)
):
    # If this is marked as default, unset other default addresses
    if address_data.is_default:
        await db.addresses.update_many(
            {"user_id": user_id},
            {"$set": {"is_default": False}}
        )
    
    address = UserAddress(
        user_id=user_id,
        **address_data.dict()
    )
    await db.addresses.insert_one(address.dict())
    return address

@api_router.put("/address/{address_id}", response_model=UserAddress)
async def update_address(
    address_id: str,
    address_data: AddressUpdate,
    user_id: str = Depends(get_current_user)
):
    # Check if address exists and belongs to user
    existing_address = await db.addresses.find_one({"id": address_id, "user_id": user_id})
    if not existing_address:
        raise HTTPException(status_code=404, detail="Address not found")
    
    # If this is being set as default, unset other default addresses
    if address_data.is_default:
        await db.addresses.update_many(
            {"user_id": user_id, "id": {"$ne": address_id}},
            {"$set": {"is_default": False}}
        )
    
    updated_data = {k: v for k, v in address_data.dict().items() if v is not None}
    updated_data['updated_at'] = datetime.utcnow()
    
    await db.addresses.update_one(
        {"id": address_id},
        {"$set": updated_data}
    )
    
    updated_address = await db.addresses.find_one({"id": address_id})
    return UserAddress(**updated_address)

@api_router.delete("/address/{address_id}")
async def delete_address(address_id: str, user_id: str = Depends(get_current_user)):
    result = await db.addresses.delete_one({"id": address_id, "user_id": user_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Address not found")
    return {"message": "Address deleted successfully"}

# ==================== SOCKET.IO EVENTS ====================
@sio.event
async def connect(sid, environ):
    logger.info(f"Client connected: {sid}")
    await sio.emit('connection_established', {'sid': sid}, room=sid)

@sio.event
async def disconnect(sid):
    logger.info(f"Client disconnected: {sid}")

@sio.event
async def join_chat(sid, data):
    """Join a chat room"""
    chat_id = data.get('chat_id')
    if chat_id:
        await sio.enter_room(sid, chat_id)
        logger.info(f"Client {sid} joined chat room {chat_id}")
        await sio.emit('joined_chat', {'chat_id': chat_id}, room=sid)

@sio.event
async def leave_chat(sid, data):
    """Leave a chat room"""
    chat_id = data.get('chat_id')
    if chat_id:
        await sio.leave_room(sid, chat_id)
        logger.info(f"Client {sid} left chat room {chat_id}")

@sio.event
async def send_message(sid, data):
    """Handle incoming chat messages"""
    try:
        chat_id = data.get('chat_id')
        text = data.get('text')
        sender_id = data.get('sender_id')
        
        if not all([chat_id, text, sender_id]):
            await sio.emit('error', {'message': 'Missing required fields'}, room=sid)
            return
        
        # Verify chat exists and user is participant
        chat = await db.chats.find_one({"id": chat_id, "participants": sender_id})
        if not chat:
            await sio.emit('error', {'message': 'Chat not found or unauthorized'}, room=sid)
            return
        
        # Create message
        message = Message(
            sender_id=sender_id,
            text=text,
            attachments=data.get('attachments', [])
        )
        
        # Save to database
        await db.chats.update_one(
            {"id": chat_id},
            {
                "$push": {"messages": message.dict()},
                "$set": {"updated_at": datetime.utcnow()}
            }
        )
        
        # Broadcast to chat room
        await sio.emit('new_message', {
            'chat_id': chat_id,
            'message': message.dict()
        }, room=chat_id)
        
        logger.info(f"Message sent in chat {chat_id} by user {sender_id}")
        
    except Exception as e:
        logger.error(f"Error sending message: {str(e)}")
        await sio.emit('error', {'message': str(e)}, room=sid)

# Root route
@api_router.get("/")
async def root():
    return {"message": "IndiaMART Marketplace API", "version": "1.0.0"}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
