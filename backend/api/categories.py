from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import select

from backend.database import get_db
from backend.models.category import (
    ProductCategory,
    ProductAttributeDefinition,
    CategoryResearchProfile,
    CategoryKeywordProfile,
)
from backend.schemas.category import (
    CategoryResponse,
    CategoryCreate,
    CategoryTreeResponse,
    AttributeDefinitionBase,
    AttributeDefinitionResponse,
    AttributeDefinitionCreate,
    CategoryResearchProfileResponse,
    CategoryKeywordProfileResponse,
)
from backend.core.logging import logger

router = APIRouter(prefix="/categories", tags=["Categories & Attributes"])

@router.get("", response_model=List[CategoryResponse])
def list_categories(
    level: Optional[int] = Query(None, description="Filter by category level (1=Main, 2=Sub, 3=Type)"),
    parent_id: Optional[str] = Query(None, description="Filter by parent category ID"),
    db: Session = Depends(get_db)
):
    """List product categories with optional filtering."""
    query = select(ProductCategory).filter_by(is_active=True).order_by(ProductCategory.level, ProductCategory.display_order)
    if level is not None:
        query = query.filter_by(level=level)
    if parent_id is not None:
        query = query.filter_by(parent_id=parent_id)
        
    categories = db.execute(query).scalars().all()
    return categories

@router.get("/tree", response_model=List[CategoryTreeResponse])
def get_category_tree(db: Session = Depends(get_db)):
    """Retrieve full hierarchical category tree with level 1, 2, and 3 entries."""
    all_cats = db.execute(
        select(ProductCategory)
        .filter_by(is_active=True)
        .order_by(ProductCategory.level, ProductCategory.display_order)
    ).scalars().all()

    # Build tree
    cat_dict = {}
    root_cats = []

    for cat in all_cats:
        c_tree = CategoryTreeResponse.model_validate(cat)
        c_tree.children = []
        c_tree.attributes = [AttributeDefinitionResponse.model_validate(a) for a in cat.attribute_definitions]
        cat_dict[cat.id] = c_tree

    for cat in all_cats:
        c_tree = cat_dict[cat.id]
        if cat.parent_id and cat.parent_id in cat_dict:
            cat_dict[cat.parent_id].children.append(c_tree)
        elif cat.level == 1:
            root_cats.append(c_tree)

    return root_cats

@router.get("/{category_id}", response_model=CategoryResponse)
def get_category(category_id: str, db: Session = Depends(get_db)):
    cat = db.get(ProductCategory, category_id)
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")
    return cat

@router.get("/{category_id}/attributes", response_model=List[AttributeDefinitionResponse])
def get_category_attributes(
    category_id: str,
    include_inherited: bool = Query(True, description="Include attributes from parent subcategory"),
    db: Session = Depends(get_db)
):
    """
    Get dynamic attribute definitions configured for this category.
    If include_inherited is True, traverses up to parent to aggregate inherited attributes.
    """
    cat = db.get(ProductCategory, category_id)
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")

    target_ids = [cat.id]
    if include_inherited and cat.parent_id:
        target_ids.append(cat.parent_id)
        # Check grandparent
        parent = db.get(ProductCategory, cat.parent_id)
        if parent and parent.parent_id:
            target_ids.append(parent.parent_id)

    attrs = db.execute(
        select(ProductAttributeDefinition)
        .filter(ProductAttributeDefinition.category_id.in_(target_ids))
        .order_by(ProductAttributeDefinition.display_order)
    ).scalars().all()

    # Deduplicate by attribute_key (child overrides parent)
    seen_keys = set()
    result = []
    for a in attrs:
        if a.attribute_key not in seen_keys:
            seen_keys.add(a.attribute_key)
            result.append(a)

    return result

@router.post("", response_model=CategoryResponse, status_code=201)
def create_category(payload: CategoryCreate, db: Session = Depends(get_db)):
    """Dynamically register a new category, subcategory, or product type."""
    existing = db.execute(select(ProductCategory).filter_by(code=payload.code)).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=400, detail=f"Category with code '{payload.code}' already exists")

    new_cat = ProductCategory(
        code=payload.code,
        name=payload.name,
        parent_id=payload.parent_id,
        level=payload.level,
        description=payload.description,
        is_active=payload.is_active,
        display_order=payload.display_order,
    )
    db.add(new_cat)
    db.commit()
    db.refresh(new_cat)
    logger.info(f"Registered new product category: {new_cat.name} ({new_cat.code})")
    return new_cat

@router.post("/{category_id}/attributes", response_model=AttributeDefinitionResponse, status_code=201)
def add_attribute_definition(
    category_id: str,
    payload: AttributeDefinitionBase,
    db: Session = Depends(get_db)
):
    """Add a new custom attribute definition to a category."""
    cat = db.get(ProductCategory, category_id)
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")

    existing = db.execute(
        select(ProductAttributeDefinition).filter_by(category_id=category_id, attribute_key=payload.attribute_key)
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=400, detail=f"Attribute '{payload.attribute_key}' already exists in this category")

    new_attr = ProductAttributeDefinition(
        category_id=category_id,
        attribute_key=payload.attribute_key,
        label=payload.label,
        data_type=payload.data_type,
        options=payload.options,
        unit=payload.unit,
        is_required=payload.is_required,
        epistemic_level=payload.epistemic_level,
        help_text=payload.help_text,
        display_order=payload.display_order,
    )
    db.add(new_attr)
    db.commit()
    db.refresh(new_attr)
    return new_attr

@router.get("/{category_id}/research-profile", response_model=Optional[CategoryResearchProfileResponse])
def get_category_research_profile(category_id: str, db: Session = Depends(get_db)):
    """Retrieve scoring weights and price benchmarks for this category."""
    cat = db.get(ProductCategory, category_id)
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")

    rp = db.execute(
        select(CategoryResearchProfile).filter_by(category_id=category_id)
    ).scalar_one_or_none()
    
    # Fallback to parent research profile if not defined on type
    if not rp and cat.parent_id:
        rp = db.execute(
            select(CategoryResearchProfile).filter_by(category_id=cat.parent_id)
        ).scalar_one_or_none()

    return rp

@router.get("/{category_id}/keyword-profile", response_model=List[CategoryKeywordProfileResponse])
def get_category_keyword_profiles(category_id: str, db: Session = Depends(get_db)):
    """Retrieve seed keywords and intent modifiers for this category."""
    cat = db.get(ProductCategory, category_id)
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")

    target_id = cat.id
    profiles = db.execute(
        select(CategoryKeywordProfile).filter_by(category_id=target_id)
    ).scalars().all()

    if not profiles and cat.parent_id:
        profiles = db.execute(
            select(CategoryKeywordProfile).filter_by(category_id=cat.parent_id)
        ).scalars().all()

    return profiles
