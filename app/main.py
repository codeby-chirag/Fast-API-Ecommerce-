from fastapi import FastAPI, HTTPException, Path, Query
from app.Service.product import add_product, get_all_products
from app.schema.product import Product
from uuid import uuid4
from datetime import datetime

app = FastAPI()


# GET /
@app.get("/")
def root():
    return {"message": "Welcome to FastAPI!"}


# GET /products  (with filtering, sorting, pagination)
@app.get("/products")
def list_products(
    name: str = Query(
        default=None,
        min_length=1,
        max_length=50,
        description="Search by product name (case-insensitive)",
    ),
    sort_by_price: bool = Query(
        default=False,
        description="Sort products by price",
    ),
    order: str = Query(
        default="asc",
        description="Sort order when sort_by_price=true  ('asc' or 'desc')",
    ),
    limit: int = Query(
        default=10,   # FIX: was 0 → caused empty results every time
        ge=1,         # FIX: was 'gre' (typo) → silently ignored before
        le=100,
        description="Number of products to return (1-100)",
    ),
    offset: int = Query(
        default=0,
        ge=0,         # FIX: was 'gre' (typo)
        description="Pagination offset",
    ),
):
    
    # 1. Fetch all products
    products = get_all_products()

    # 2. Filter by name if provided
    if name:
        needle = name.strip().lower()
        products = [p for p in products if needle in p.get("name", "").lower()]

    # 3. Raise 404 if nothing matched the filter
    if not products:
        raise HTTPException(
            status_code=404,
            detail=f"No products found" + (f" matching '{name}'" if name else ""),
        )

    # 4. Sort by price if requested
    if sort_by_price:
        reverse = order == "desc"   # FIX: was  reverse = order = "desc"  (set both to string "desc")
        products = sorted(products, key=lambda p: p.get("price", 0), reverse=reverse)

    # 5. Pagination
    total = len(products)
    products = products[offset: offset + limit]

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "items": products,
    }


# GET /products/{product_id}
@app.get("/products/{product_id}")
def get_product_by_id(
    product_id: str = Path(
        ...,
        min_length=36,
        max_length=36,
        description="The UUID of the product to retrieve",
        example="123e4567-e89b-12d3-a456-426614174000",
    ),
):
    products = get_all_products()
    for product in products:
        if product.get("id") == product_id:
            return product
    raise HTTPException(status_code=404, detail="Product not found")


#POST /products
@app.post("/products", status_code=201)
def create_product(product: Product):
    product_dict = product.model_dump(mode="json")
    product_dict["id"] = str(uuid4())
    product_dict["created_at"] = datetime.utcnow().isoformat() + "Z"

    try:
        add_product(product_dict)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return product_dict   # FIX: was product.model_dump() → missing 'id' and 'created_at'

