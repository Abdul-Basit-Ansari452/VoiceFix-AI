from sqlalchemy import JSON, Float, ForeignKey, Integer, String
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import mapped_column as col


class Base(DeclarativeBase):
    pass


class Customer(Base):
    __tablename__ = "customers"
    customer_id = col(String, primary_key=True)
    name = col(String)


class Order(Base):
    __tablename__ = "orders"
    order_id = col(String, primary_key=True)
    customer_id = col(ForeignKey("customers.customer_id"))
    placed_on = col(String)
    status = col(String)


class Product(Base):
    __tablename__ = "products"
    product_id = col(String, primary_key=True)
    name = col(String)
    price = col(Integer)
    aliases = col(JSON)
    available_sizes = col(JSON)
    available_modifications = col(JSON)


class OrderItem(Base):
    __tablename__ = "items"
    id = col(Integer, primary_key=True)
    order_id = col(ForeignKey("orders.order_id"))
    product_id = col(ForeignKey("products.product_id"))
    quantity = col(Integer)
    size = col(String)
    modifications = col(JSON)


class Policy(Base):
    __tablename__ = "policies"
    intent = col(String, primary_key=True)
    statuses = col(JSON)


class Comparison(Base):
    __tablename__ = "comparisons"
    run_id = col(String, primary_key=True)
    session_id = col(String)
    baseline_result = col(JSON)
    enhanced_result = col(JSON)
    baseline_latency = col(Float)
    enhanced_latency = col(Float)
    baseline_estimated_cost = col(Float)
    enhanced_estimated_cost = col(Float)


class EvaluationResult(Base):
    __tablename__ = "evaluations"
    run_id = col(ForeignKey("comparisons.run_id"), primary_key=True)
    expected_result = col(JSON)
    evaluation_status = col(JSON)
