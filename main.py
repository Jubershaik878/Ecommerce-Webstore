import os
import jwt
from datetime import datetime, timedelta, timezone
import bcrypt
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import Float, ForeignKey, Integer, String, create_engine, inspect, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///shop.db")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg2://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)

if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
else:
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)


class Base(DeclarativeBase):    
    pass


class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(String(300), default="")
    price: Mapped[float] = mapped_column(Float)
    stock: Mapped[int] = mapped_column(Integer, default=0)
    category: Mapped[str] = mapped_column(String(50), default="General")
    image_url: Mapped[str] = mapped_column(String(300), default="")


class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(120))
    total: Mapped[float] = mapped_column(Float)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    items: Mapped[list["OrderItem"]] = relationship(back_populates="order")


class OrderItem(Base):
    __tablename__ = "order_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    quantity: Mapped[int] = mapped_column(Integer)
    order: Mapped[Order] = relationship(back_populates="items")

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(120), unique=True)
    password_hash: Mapped[str] = mapped_column(String(100))
   
Base.metadata.create_all(engine)



def add_missing_columns():
    existing = [c["name"] for c in inspect(engine).get_columns("products")]
    with engine.begin() as conn:
        if "category" not in existing:
            conn.execute(text("ALTER TABLE products ADD COLUMN category VARCHAR(50) DEFAULT 'General'"))
        if "image_url" not in existing:
            conn.execute(text("ALTER TABLE products ADD COLUMN image_url VARCHAR(300) DEFAULT ''"))


add_missing_columns()

def get_db():
    with Session(engine) as db:
        yield db


def seed():
    with Session(engine) as db:
        if db.scalar(select(Product).limit(1)):
            return
        db.add_all([
            Product(name="Mechanical Keyboard", description="Hot-swappable, 75% layout", price=89.0, stock=25),
            Product(name="Wireless Mouse", description="Ergonomic, 6 buttons", price=29.5, stock=60),
            Product(name="USB-C Hub", description="7 ports, 4K HDMI", price=45.0, stock=40),
            Product(name="Laptop Stand", description="Aluminium, foldable", price=32.0, stock=30),
            Product(name="Desk Lamp", description="Dimmable LED", price=24.99, stock=15),
            Product(name="Webcam 1080p", description="Built-in microphone", price=39.0, stock=20),
        ])
        db.commit()


seed()

SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-key-change-in-production")
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "sam@gmail.com")
app = FastAPI(title="Shop API")
def get_current_user(authorization: str = Header(default=""), db: Session = Depends(get_db)):
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "Please log in")
    try:
        payload = jwt.decode(authorization[7:], SECRET_KEY, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(401, "Login expired, please log in again")
    user = db.get(User, int(payload["sub"]))
    if not user:
        raise HTTPException(401, "Please log in")
    return user

def get_admin_user(user: User = Depends(get_current_user)):
    if user.email != ADMIN_EMAIL:
        raise HTTPException(403, "Admins only")
    return user

class ProductIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = ""
    price: float = Field(gt=0)
    stock: int = Field(ge=0)
    category: str = Field(default="General", max_length=50)
    image_url: str = Field(default="", max_length=300)


class CartLine(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)


class OrderIn(BaseModel):
    customer_name: str = Field(min_length=1)
    email: str = Field(min_length=3)
    items: list[CartLine] = Field(min_length=1)


def product_dict(p: Product):
    return {"id": p.id, "name": p.name, "description": p.description, "price": p.price, "stock": p.stock, "category": p.category, "image_url": p.image_url}


@app.get("/api/products")
def list_products(db: Session = Depends(get_db)):
    return [product_dict(p) for p in db.scalars(select(Product))]


@app.get("/api/products/{product_id}")
def get_product(product_id: int, db: Session = Depends(get_db)):
    p = db.get(Product, product_id)
    if not p:
        raise HTTPException(404, "Product not found")
    return product_dict(p)


@app.post("/api/products", status_code=201)
def create_product(data: ProductIn, db: Session = Depends(get_db), F: User = Depends(get_admin_user)):
    p = Product(**data.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    return product_dict(p)


@app.post("/api/orders", status_code=201)
def create_order(data: OrderIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    total = 0.0
    lines = []
    for line in data.items:
        p = db.get(Product, line.product_id)
        if not p:
            raise HTTPException(404, f"Product {line.product_id} not found")
        if p.stock < line.quantity:
            raise HTTPException(400, f"Not enough stock for {p.name}")
        p.stock -= line.quantity
        total += p.price * line.quantity
        lines.append(OrderItem(product_id=p.id, quantity=line.quantity))
        order = Order(customer_name=data.customer_name, email=data.email, total=round(total, 2), items=lines, user_id=user.id)
    db.add(order)
    db.commit()
    return {"order_id": order.id, "total": order.total}

class SignupIn(BaseModel):
    name: str = Field(min_length=1)
    email: str = Field(min_length=3)
    password: str = Field(min_length=6)


@app.post("/api/signup", status_code=201)
def signup(data: SignupIn, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.email == data.email)):
        raise HTTPException(400, "Email already registered")
    hashed = bcrypt.hashpw(data.password.encode(), bcrypt.gensalt()).decode()
    user = User(name=data.name, email=data.email, password_hash=hashed)
    db.add(user)
    db.commit()
    return {"id": user.id, "name": user.name, "email": user.email}

class LoginIn(BaseModel):
    email: str
    password: str


@app.post("/api/login")
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email))
    if not user or not bcrypt.checkpw(data.password.encode(), user.password_hash.encode()):
        raise HTTPException(401, "Wrong email or password")
    expires = datetime.now(timezone.utc) + timedelta(hours=2)
    token = jwt.encode({"sub": str(user.id), "exp": expires}, SECRET_KEY, algorithm="HS256")
    return {"token": token, "name": user.name, "is_admin": user.email == ADMIN_EMAIL}
@app.get("/api/my-orders")
def my_orders(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    orders = db.scalars(select(Order).where(Order.user_id == user.id).order_by(Order.id.desc()))
    result = []
    for o in orders:
        items = [{"name": db.get(Product, i.product_id).name, "quantity": i.quantity} for i in o.items]
        result.append({"id": o.id, "total": o.total, "items": items})
    return result
@app.put("/api/products/{product_id}")
def update_product(product_id: int, data: ProductIn, db: Session = Depends(get_db), admin: User = Depends(get_admin_user)):
    p = db.get(Product, product_id)
    if not p:
        raise HTTPException(404, "Product not found")
    p.name = data.name
    p.description = data.description
    p.price = data.price
    p.stock = data.stock
    p.category = data.category
    p.image_url = data.image_url
    db.commit()
    return product_dict(p)


@app.get("/api/admin/orders")
def all_orders(db: Session = Depends(get_db), admin: User = Depends(get_admin_user)):
    orders = db.scalars(select(Order).order_by(Order.id.desc()))
    return [{
        "id": o.id, "customer": o.customer_name, "email": o.email, "total": o.total,
        "items": [{"name": db.get(Product, i.product_id).name, "quantity": i.quantity} for i in o.items],
    } for o in orders]
# Serve the frontend (keep this last so /api routes win)
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
