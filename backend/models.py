from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum
import uuid

class UserRole(str, Enum):
    BUYER = "buyer"
    SELLER = "seller"
    ADMIN = "admin"

class OrderStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"

# User Models
class Address(BaseModel):
    street: str
    city: str
    state: str
    pincode: str
    country: str = "India"
    is_default: bool = False

class BusinessInfo(BaseModel):
    business_name: str
    gst_number: Optional[str] = None
    pan_number: Optional[str] = None
    business_address: Optional[Address] = None

class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str
    phone: Optional[str] = None
    role: UserRole = UserRole.BUYER

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    email: EmailStr
    password_hash: str
    role: UserRole
    phone: Optional[str] = None
    is_phone_verified: bool = False
    google_id: Optional[str] = None
    business_info: Optional[BusinessInfo] = None
    addresses: List[Address] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    role: UserRole
    phone: Optional[str] = None
    is_phone_verified: bool = False
    business_info: Optional[BusinessInfo] = None
    addresses: List[Address] = []

# Category Models
class CategoryCreate(BaseModel):
    name: str
    parent_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = {}

class Category(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    slug: str
    parent_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = {}
    created_at: datetime = Field(default_factory=datetime.utcnow)

# Product Models
class ProductCreate(BaseModel):
    title: str
    description: str
    images: List[str] = []  # base64 encoded
    price: float
    moq: int = 1  # Minimum Order Quantity
    unit: str = "piece"
    category_id: str
    specs: Optional[Dict[str, str]] = {}
    tags: List[str] = []
    stock: int = 0

class Product(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    slug: str
    description: str
    images: List[str] = []
    price: float
    moq: int
    unit: str
    category_id: str
    seller_id: str
    seller_name: Optional[str] = None
    seller_phone: Optional[str] = None
    seller_email: Optional[str] = None
    specs: Optional[Dict[str, str]] = {}
    tags: List[str] = []
    stock: int
    rating: float = 0.0
    review_count: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

# Wishlist Models
class Wishlist(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    product_ids: List[str] = []
    updated_at: datetime = Field(default_factory=datetime.utcnow)

# Cart Models
class CartItem(BaseModel):
    product_id: str
    quantity: int
    price_snapshot: float

class Cart(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    items: List[CartItem] = []
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class CartItemAdd(BaseModel):
    product_id: str
    quantity: int = 1

# Order Models
class OrderItem(BaseModel):
    product_id: str
    title: str
    quantity: int
    price: float
    image: Optional[str] = None

class OrderCreate(BaseModel):
    shipping_address: Address
    items: List[OrderItem]

class Order(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    items: List[OrderItem]
    shipping_address: Address
    total: float
    payment_status: str = "pending"
    status: OrderStatus = OrderStatus.PENDING
    status_history: List[Dict[str, Any]] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

# Review Models
class ReviewCreate(BaseModel):
    product_id: str
    rating: int = Field(ge=1, le=5)
    text: Optional[str] = None

class Review(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    product_id: str
    user_id: str
    user_name: str
    rating: int
    text: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

# Chat Models
class Message(BaseModel):
    sender_id: str
    text: str
    attachments: List[str] = []
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    read: bool = False

class Chat(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    participants: List[str]  # user IDs
    product_id: Optional[str] = None
    messages: List[Message] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class ChatCreate(BaseModel):
    recipient_id: str
    product_id: Optional[str] = None
    initial_message: Optional[str] = None

class MessageSend(BaseModel):
    chat_id: str
    text: str
    attachments: List[str] = []

# Address Models for User Addresses
class AddressCreate(BaseModel):
    name: str
    phone: str
    street: str
    city: str
    state: str
    pincode: str
    country: str = "India"
    is_default: bool = False

class AddressUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    street: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    country: Optional[str] = None
    is_default: Optional[bool] = None

class UserAddress(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    name: str
    phone: str
    street: str
    city: str
    state: str
    pincode: str
    country: str = "India"
    is_default: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

# Banner Models
class BannerCreate(BaseModel):
    title: str
    subtitle: Optional[str] = None
    image: str  # base64 encoded
    link_type: str = "none"  # none, category, product, external
    link_id: Optional[str] = None
    link_url: Optional[str] = None
    is_active: bool = True
    order: int = 0

class Banner(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    subtitle: Optional[str] = None
    image: str
    link_type: str
    link_id: Optional[str] = None
    link_url: Optional[str] = None
    is_active: bool
    order: int
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

# Token Response
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
