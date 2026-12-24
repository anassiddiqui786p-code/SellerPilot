from sqlalchemy.orm import Session
from backend.models.category import (
    ProductCategory,
    ProductAttributeDefinition,
    CategoryKeywordProfile,
    CategoryResearchProfile,
)
from backend.core.logging import logger

def seed_categories_and_attributes(db: Session):
    """
    Bootstraps the hierarchical multi-category catalog, dynamic attribute definitions,
    keyword profiles, and opportunity research benchmarks.
    """
    # 1. Main Categories (Level 1)
    main_cats = [
        {"code": "womens_innerwear", "name": "Women's Innerwear", "desc": "Women's intimate apparel and innerwear"},
        {"code": "mens_innerwear", "name": "Men's Innerwear", "desc": "Men's innerwear, trunks, and briefs"},
        {"code": "apparel_nightwear", "name": "Apparel & Nightwear", "desc": "Loungewear, sleepwear, and apparel"},
    ]

    cat_map = {}
    for idx, c in enumerate(main_cats):
        existing = db.query(ProductCategory).filter_by(code=c["code"]).first()
        if not existing:
            new_cat = ProductCategory(
                code=c["code"],
                name=c["name"],
                level=1,
                description=c["desc"],
                display_order=idx + 1,
            )
            db.add(new_cat)
            db.flush()
            cat_map[c["code"]] = new_cat
        else:
            cat_map[c["code"]] = existing

    # 2. Subcategories (Level 2)
    sub_cats = [
        # Women's Innerwear
        {"code": "womens_panties", "name": "Women's Briefs & Panties", "parent": "womens_innerwear", "desc": "Briefs, hipsters, bikinis, seamless, boyshorts"},
        {"code": "womens_bras", "name": "Women's Bras", "parent": "womens_innerwear", "desc": "Everyday, padded, non-wired, sports, t-shirt bras"},
        {"code": "camisoles_slips", "name": "Camisoles & Slips", "parent": "womens_innerwear", "desc": "Basic camisoles, slips, spaghetti tops"},
        {"code": "womens_shapewear", "name": "Women's Shapewear", "parent": "womens_innerwear", "desc": "Tummy shapers, saree shapewear, bodysuits"},
        # Men's Innerwear
        {"code": "mens_briefs_trunks", "name": "Men's Briefs & Trunks", "parent": "mens_innerwear", "desc": "Men's cotton briefs, trunks, boxers"},
    ]

    for idx, s in enumerate(sub_cats):
        parent = cat_map.get(s["parent"])
        if not parent:
            continue
        existing = db.query(ProductCategory).filter_by(code=s["code"]).first()
        if not existing:
            new_sub = ProductCategory(
                code=s["code"],
                name=s["name"],
                parent_id=parent.id,
                level=2,
                description=s["desc"],
                display_order=idx + 1,
            )
            db.add(new_sub)
            db.flush()
            cat_map[s["code"]] = new_sub
        else:
            cat_map[s["code"]] = existing

    # 3. Product Types for Women's Briefs & Panties (Level 3)
    panty_types = [
        {"code": "bikini_panty", "name": "Bikini Panty"},
        {"code": "hipster_panty", "name": "Hipster Panty"},
        {"code": "high_waist_panty", "name": "High Waist Panty"},
        {"code": "boyshort_panty", "name": "Boyshort Panty"},
        {"code": "seamless_panty", "name": "Seamless Panty"},
        {"code": "daily_cotton_panty", "name": "Daily Wear Cotton Panty"},
    ]

    panties_sub = cat_map.get("womens_panties")
    if panties_sub:
        for idx, pt in enumerate(panty_types):
            existing = db.query(ProductCategory).filter_by(code=pt["code"]).first()
            if not existing:
                new_pt = ProductCategory(
                    code=pt["code"],
                    name=pt["name"],
                    parent_id=panties_sub.id,
                    level=3,
                    display_order=idx + 1,
                )
                db.add(new_pt)
                db.flush()
                cat_map[pt["code"]] = new_pt
            else:
                cat_map[pt["code"]] = existing

    # 4. Attribute Definitions for Women's Briefs & Panties (`womens_panties`)
    if panties_sub:
        panty_attrs = [
            {"key": "brief_style", "label": "Brief Style", "type": "select", "options": ["Hipster", "Bikini", "High Waist", "Boyshort", "Thong", "Seamless / Laser Cut", "Mid-Rise Brief"], "order": 1, "req": True},
            {"key": "waist_rise", "label": "Waist Rise", "type": "select", "options": ["Low Rise", "Mid Rise", "High Waist"], "order": 2, "req": True},
            {"key": "coverage", "label": "Rear Coverage", "type": "select", "options": ["Full Coverage", "Medium Coverage", "Cheeky / Low Coverage"], "order": 3, "req": True},
            {"key": "leg_opening_style", "label": "Leg Opening", "type": "select", "options": ["Standard Leg", "Low Cut Leg", "High Cut Leg", "Boyshort Leg"], "order": 4, "req": False},
            {"key": "waistband_type", "label": "Waistband Construction", "type": "select", "options": ["Fabric-Covered Elastic", "Visible Elastic Band", "Lace Waistband", "Seamless Bonded", "Ultra-Soft Microfiber"], "order": 5, "req": True},
            {"key": "seamless_or_stitched", "label": "Seam Type", "type": "select", "options": ["Stitched Seams", "Seamless / Bonded", "Laser Cut No-VPL"], "order": 6, "req": True},
            {"key": "elastic_type", "label": "Elastic Material", "type": "select", "options": ["Spandex Blend Elastic", "Nylon Elastic", "Cotton-Wrapped Elastic", "Elastic-Free"], "order": 7, "req": False},
            {"key": "fabric_composition", "label": "Fabric Blend", "type": "text", "options": None, "order": 8, "req": True, "help": "e.g. 95% Combed Cotton, 5% Spandex"},
            {"key": "cotton_percentage", "label": "Cotton %", "type": "number", "unit": "%", "options": None, "order": 9, "req": False, "epistemic": "SELLER_CONFIRMED"},
            {"key": "spandex_percentage", "label": "Spandex %", "type": "number", "unit": "%", "options": None, "order": 10, "req": False, "epistemic": "SELLER_CONFIRMED"},
            {"key": "fabric_gsm", "label": "Fabric GSM", "type": "number", "unit": "GSM", "options": None, "order": 11, "req": False, "epistemic": "SELLER_CONFIRMED", "help": "Never infer from photos; enter only if verified by fabric supplier"},
            {"key": "inner_crotch_lining", "label": "Crotch Gusset Lining", "type": "select", "options": ["100% Pure Cotton Gusset", "Double-Layer Cotton", "Synthetic Lining", "Unlined"], "order": 12, "req": True, "epistemic": "SELLER_CONFIRMED"},
            {"key": "pack_quantity", "label": "Pack Quantity", "type": "number", "options": None, "order": 13, "req": True},
            {"key": "waist_measurement_range", "label": "Waist Measurement Range", "type": "text", "options": None, "order": 14, "req": False, "help": "e.g. 28-32 in / 71-81 cm"},
            {"key": "size_range_available", "label": "Sizes Offered", "type": "text", "options": None, "order": 15, "req": False, "help": "e.g. S, M, L, XL, 2XL"},
            {"key": "multipack_colors", "label": "Color Assortment", "type": "text", "options": None, "order": 16, "req": False, "help": "e.g. Assorted Pastels, Black/Nude/White Combo"},
        ]

        for pa in panty_attrs:
            existing = db.query(ProductAttributeDefinition).filter_by(
                category_id=panties_sub.id,
                attribute_key=pa["key"]
            ).first()
            if not existing:
                db.add(ProductAttributeDefinition(
                    category_id=panties_sub.id,
                    attribute_key=pa["key"],
                    label=pa["label"],
                    data_type=pa["type"],
                    options=pa.get("options"),
                    unit=pa.get("unit"),
                    is_required=pa.get("req", False),
                    epistemic_level=pa.get("epistemic", "SELLER_CONFIRMED"),
                    help_text=pa.get("help"),
                    display_order=pa["order"]
                ))

    # 5. Attribute Definitions for Women's Bras (`womens_bras`)
    bras_sub = cat_map.get("womens_bras")
    if bras_sub:
        bra_attrs = [
            {"key": "cup_size", "label": "Cup Size", "type": "select", "options": ["A", "B", "C", "D", "DD", "E"], "order": 1, "req": False},
            {"key": "band_size", "label": "Band Size", "type": "select", "options": ["30", "32", "34", "36", "38", "40", "42"], "order": 2, "req": False},
            {"key": "padding_type", "label": "Padding", "type": "select", "options": ["Non-Padded", "Lightly Padded", "Removable Pads", "Heavy Padded / Push-up"], "order": 3, "req": True},
            {"key": "wire_type", "label": "Underwire", "type": "select", "options": ["Non-Wired", "Underwired"], "order": 4, "req": True},
            {"key": "closure_type", "label": "Closure", "type": "select", "options": ["Back Hook & Eye", "Front Clasp", "Slip-on / Overhead"], "order": 5, "req": True},
            {"key": "coverage", "label": "Cup Coverage", "type": "select", "options": ["Full Coverage", "Demi / 3/4 Coverage", "Plunge", "Balconette"], "order": 6, "req": True},
            {"key": "strap_style", "label": "Strap Style", "type": "select", "options": ["Regular Adjustable", "Multi-way / Convertible", "Racerback", "Strapless", "Wide Comfort Straps"], "order": 7, "req": True},
        ]
        for ba in bra_attrs:
            existing = db.query(ProductAttributeDefinition).filter_by(
                category_id=bras_sub.id,
                attribute_key=ba["key"]
            ).first()
            if not existing:
                db.add(ProductAttributeDefinition(
                    category_id=bras_sub.id,
                    attribute_key=ba["key"],
                    label=ba["label"],
                    data_type=ba["type"],
                    options=ba["options"],
                    is_required=ba.get("req", False),
                    display_order=ba["order"]
                ))

    # 6. Keyword Profiles for Women's Briefs
    if panties_sub:
        existing_kw_en = db.query(CategoryKeywordProfile).filter_by(category_id=panties_sub.id, language="EN").first()
        if not existing_kw_en:
            db.add(CategoryKeywordProfile(
                category_id=panties_sub.id,
                language="EN",
                seed_terms=[
                    "women's cotton panties", "cotton briefs for women", "high waist panties",
                    "women's underwear pack of 3", "daily wear panties", "seamless panties for women",
                    "plus size cotton panties", "women's briefs combo", "hipster panties for women",
                    "pure cotton panties pack of 6", "breathable antibacterial briefs", "mid rise cotton panty"
                ],
                intent_modifiers={
                    "commercial": ["best", "combo pack", "combo offer", "under 299", "under 399", "pack of 3", "pack of 6"],
                    "style": ["high waist", "hipster", "bikini", "seamless", "boyshort", "laser cut"],
                    "fabric": ["pure cotton", "combed cotton", "breathable", "antibacterial", "cotton lycra", "spandex stretch"],
                    "size": ["plus size", "XXL", "3XL", "free size", "tummy control"]
                }
            ))

        existing_kw_hi = db.query(CategoryKeywordProfile).filter_by(category_id=panties_sub.id, language="HI").first()
        if not existing_kw_hi:
            db.add(CategoryKeywordProfile(
                category_id=panties_sub.id,
                language="HI",
                seed_terms=[
                    "महिलाओं की कॉटन पैंटी", "महिलाओं की अंडरवियर", "हाई वेस्ट पैंटी",
                    "कॉटन पैंटी कॉम्बो", "लेडीज डेली वियर पैंटी", "कॉटन पैंटी 3 का पैक"
                ],
                intent_modifiers={
                    "commercial": ["कॉम्बो", "सस्ता", "ऑफर", "3 का पैक"],
                    "style": ["हाई वेस्ट", "हिपस्टर", "डेली वियर"]
                }
            ))

        existing_kw_hing = db.query(CategoryKeywordProfile).filter_by(category_id=panties_sub.id, language="HINGLISH").first()
        if not existing_kw_hing:
            db.add(CategoryKeywordProfile(
                category_id=panties_sub.id,
                language="HINGLISH",
                seed_terms=[
                    "ladies cotton panty", "daily wear ladies underwear", "cotton panty pack of 3",
                    "ladies panty combo offer", "pure cotton panty set", "high waist panty for tummy",
                    "ladies underwear combo pack", "stretchable cotton panty ladies"
                ],
                intent_modifiers={
                    "commercial": ["combo offer", "pack of 3", "pack of 6", "sasta panty", "accha panty"],
                    "style": ["high waist", "hipster", "daily wear", "seamless"]
                }
            ))

    # 7. Research Profile for Women's Briefs
    if panties_sub:
        existing_rp = db.query(CategoryResearchProfile).filter_by(category_id=panties_sub.id).first()
        if not existing_rp:
            db.add(CategoryResearchProfile(
                category_id=panties_sub.id,
                target_price_min=149.0,
                target_price_max=499.0,
                preferred_pack_sizes=[2, 3, 4, 5, 6],
                demand_weight=0.35,
                competition_weight=0.20,
                margin_weight=0.25,
                return_risk_weight=0.20,
                differentiation_keys=["brief_style", "waist_rise", "fabric_composition", "inner_crotch_lining", "pack_quantity"]
            ))

    db.commit()
    logger.info("Category catalog, attribute definitions, and keyword profiles successfully seeded.")
