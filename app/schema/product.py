from typing import Annotated, List, Literal, Optional
from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    AnyUrl,
    field_validator,
    model_validator,
    computed_field,
)
from uuid import UUID, uuid4
from datetime import datetime


# Dimensions sub-model
class Dimensions(BaseModel):
    length: Annotated[
        float,
        Field(gt=0, strict=True, description="Length in cm"),
    ]
    width: Annotated[
        float,
        Field(gt=0, strict=True, description="Width in cm"),
    ]
    height: Annotated[
        float,
        Field(gt=0, strict=True, description="Height in cm"),
    ]


# Seller sub-model
class Seller(BaseModel):
    id: UUID
    name: Annotated[
        str,
        Field(
            min_length=2,
            max_length=60,
            title="Seller Name",
            description="Seller name (2–60 chars)",
            examples=["Mi Store", "Apple Store India"],
        ),
    ]
    email: EmailStr
    website: AnyUrl

    @field_validator("email", mode="after")
    @classmethod
    def validate_seller_email_domain(cls, value: EmailStr) -> EmailStr:
        allowed_domains = {
            "mistore.com",
            "realmeofficial.com",
            "samsungindia.in",
            "lenovostore.in",
            "hpworld.in",
            "applestoreindia.in",
            "dellexclusive.in",
            "sonycenter.in",
            "oneplusstore.com",
            "asusexclusive.in",
        }
        domain = str(value).split("@")[-1].lower()
        if domain not in allowed_domains:
            raise ValueError(f"Seller email domain not allowed: {domain}")
        return value


# Product main model
class Product(BaseModel):

    # FIX: id is now auto-generated — client does NOT need to send it
    id: UUID = Field(default_factory=uuid4)

    sku: Annotated[
        str,
        Field(
            min_length=6,
            max_length=30,
            title="SKU",
            description="Stock Keeping Unit",
            examples=["XIAO-359GB-001"],
        ),
    ]
    name: Annotated[
        str,
        Field(
            min_length=3,
            max_length=80,
            title="Product Name",
            description="Readable product name (3–80 chars)",   # FIX: typo "Readale"
            examples=["Xiaomi Model Pro", "Apple Model X"],
        ),
    ]
    description: Annotated[
        str,
        Field(
            max_length=200,
            description="Short product description",
        ),
    ]

    category: Annotated[
        str,
        Field(
            min_length=3,
            max_length=30,
            description="Category e.g. mobiles / laptops / electronics / accessories",  # FIX: "leptops" → "laptops"
            examples=["mobiles", "laptops"],   
        ),
    ]
    brand: Annotated[
        str,
        Field(
            min_length=2,
            max_length=40,
            examples=["Xiaomi", "Apple"],
        ),
    ]
    price: Annotated[
        int,
        Field(
            gt=0,
            strict=True,
            description="Base price (INR)",
        ),
    ]

    currency: Literal["INR"] = "INR"

    discount_percent: Annotated[
        int,
        Field(
            ge=0,       # FIX: was gt=0 which made 0 invalid; default of 0 would fail validation
            le=90,
            description="Discount in percentage (0–90)",
        ),
    ] = 0

    stock: Annotated[
        int,
        Field(
            ge=0,
            description="Available stock (≥ 0)",
        ),
    ]
    is_active: Annotated[
        bool,
        Field(
            description="Is product currently active/visible?",
        ),
    ]
    rating: Annotated[
        float,
        Field(
            ge=0.0,
            le=5.0,
            description="Average rating (0.0–5.0)",  # FIX: description wrongly said "discount in percentage"
        ),
    ]

   
    tags: Annotated[
        Optional[List[str]],
        Field(
            default=None,
            description="Up to 10 tags",
        ),
    ] = None


    image_urls: Annotated[
        List[AnyUrl],
        Field(
            min_length=1,
            description="At least 1 image URL required",
        ),
    ]

    dimensions_cm: Dimensions
    seller: Seller
    created_at: datetime

    # Field validators
    @field_validator("sku", mode="after")
    @classmethod
    def validate_sku(cls, value: str) -> str:
        if "-" not in value:
            raise ValueError('SKU must contain at least one hyphen "-"')
        last = value.split("-")[-1]
        if not (len(last) == 3 and last.isdigit()):
            raise ValueError("SKU must end with a 3-digit sequence, e.g. -001")
        return value

    @field_validator("tags", mode="after")
    @classmethod
    def validate_tags_length(cls, value: Optional[List[str]]) -> Optional[List[str]]:
        # FIX: manually enforce max 10 tags since max_length on List isn't reliable
        if value is not None and len(value) > 10:
            raise ValueError("Maximum 10 tags are allowed")
        return value

    # Cross-field business rule validation
    @model_validator(mode="after")
    def validate_business_rules(self) -> "Product":  # FIX: removed @classmethod (not needed for mode="after")
        if self.stock == 0 and self.is_active is True:
            raise ValueError("If stock is 0, is_active must be False")
        if self.discount_percent > 0 and self.rating == 0:   # FIX: updated field name
            raise ValueError("If a discount is applied, rating must be provided (> 0)")
        return self

    # Computed fields (read-only, derived)
    @computed_field
    @property
    def final_price(self) -> float:
        return round(self.price * (1 - self.discount_percent / 100), 2)  # FIX: updated field name

    @computed_field
    @property
    def volume_cm3(self) -> float:
        d = self.dimensions_cm
        return round(d.length * d.width * d.height, 2)

