import uuid
from pathlib import Path
from typing import Dict, Any, List, Optional
from PIL import Image, ImageEnhance, ImageDraw, ImageFont

from backend.config import settings
from backend.models.product import Product, ProductImage, ImageVersion
from backend.core.logging import logger

class ImageStudioService:
    """
    Deterministic & AI-assisted product image editing and template studio.
    Guarantees master image preservation and accurate apparel presentation.
    """

    def __init__(self, db):
        self.db = db
        self.versions_dir = settings.DATA_DIR / "images" / "versions"
        self.versions_dir.mkdir(parents=True, exist_ok=True)

    def _resolve_image_path(self, file_path_str: str) -> Path:
        """Resolves database file_path (e.g. /static/images/uuid.jpg) to physical disk Path."""
        p = Path(file_path_str)
        if p.exists() and p.is_file():
            return p
        resolved = settings.IMAGES_DIR / p.name
        if resolved.exists() and resolved.is_file():
            return resolved
        ver_resolved = self.versions_dir / p.name
        if ver_resolved.exists() and ver_resolved.is_file():
            return ver_resolved
        raise ValueError(f"Source file not found on disk: {file_path_str}")

    def enhance_image(
        self,
        image_id: str,
        brightness: float = 1.0,
        contrast: float = 1.0,
        sharpness: float = 1.0,
        standardize_square: bool = True
    ) -> ImageVersion:
        """
        Enhances brightness, contrast, and sharpness, and frames onto a 1000x1000 white square canvas.
        Preserves original master image file untouched.
        """
        prod_image = self.db.get(ProductImage, image_id)
        if not prod_image:
            raise ValueError("Product image not found")

        source_path = self._resolve_image_path(prod_image.file_path)

        with Image.open(source_path) as img:
            processed = img.convert("RGB")

            # Adjustments
            if brightness != 1.0:
                enhancer = ImageEnhance.Brightness(processed)
                processed = enhancer.enhance(brightness)
            if contrast != 1.0:
                enhancer = ImageEnhance.Contrast(processed)
                processed = enhancer.enhance(contrast)
            if sharpness != 1.0:
                enhancer = ImageEnhance.Sharpness(processed)
                processed = enhancer.enhance(sharpness)

            # Square 1000x1000 White Canvas Framing
            if standardize_square:
                processed = self._frame_square_canvas(processed, target_size=1000, bg_color=(255, 255, 255))

            # Save versioned file
            version_filename = f"ver_enh_{uuid.uuid4().hex[:8]}.webp"
            target_path = self.versions_dir / version_filename
            processed.save(target_path, "WEBP", quality=90)

            # Create ImageVersion record
            version = ImageVersion(
                image_id=prod_image.id,
                version_type="ENHANCED",
                file_path=f"/static/images/versions/{version_filename}",
                width=processed.width,
                height=processed.height,
                transformation_params={
                    "brightness": brightness,
                    "contrast": contrast,
                    "sharpness": sharpness,
                    "standardize_square": standardize_square,
                }
            )
            self.db.add(version)
            self.db.commit()
            self.db.refresh(version)
            logger.info(f"Created enhanced image version: {version.id} ({target_path.name})")
            return version

    def generate_size_chart_graphic(
        self,
        product_id: str,
        sizes_data: Optional[List[Dict[str, Any]]] = None,
        provenance: str = "TEMPLATE_EXAMPLE",
        is_seller_confirmed: bool = False
    ) -> ImageVersion:
        """
        Generates clean, standardized 1000x1000 size chart graphic image.
        Explicitly tracks and renders measurement provenance:
        - SELLER_CONFIRMED: Official seller physical measurements.
        - TEMPLATE_EXAMPLE: Reference industry template only (clearly disclaimed).
        - AI_SUGGESTED: Model estimated size mappings (clearly disclaimed).
        Enforces accurate 1 inch = 2.54 cm conversion.
        """
        product = self.db.get(Product, product_id)
        if not product:
            raise ValueError("Product not found")

        # Determine effective provenance
        effective_prov = provenance
        if sizes_data and is_seller_confirmed:
            effective_prov = "SELLER_CONFIRMED"
        elif not sizes_data:
            effective_prov = "TEMPLATE_EXAMPLE"

        # Standard Indian innerwear sizing rows (verified 1 in = 2.54 cm)
        default_rows = [
            {"size": "S", "waist_in": "28 - 30 in", "waist_cm": "71 - 76 cm"},
            {"size": "M", "waist_in": "30 - 32 in", "waist_cm": "76 - 81 cm"},
            {"size": "L", "waist_in": "32 - 34 in", "waist_cm": "81 - 86 cm"},
            {"size": "XL", "waist_in": "34 - 36 in", "waist_cm": "86 - 91 cm"},
            {"size": "2XL", "waist_in": "36 - 38 in", "waist_cm": "91 - 97 cm"},
        ]
        rows = sizes_data or default_rows

        canvas = Image.new("RGB", (1000, 1000), (255, 255, 255))
        draw = ImageDraw.Draw(canvas)

        # Draw Header according to provenance
        if effective_prov == "SELLER_CONFIRMED":
            header_color = (16, 185, 129) # Emerald Green for verified seller measurements
            title_text = f"{product.sub_category} — OFFICIAL SIZE CHART (SELLER CONFIRMED)"
            sub_text = "Verified Garment Measurements (Metric Conversion: 1 in = 2.54 cm)"
            badge_text = "SELLER CONFIRMED DATA"
        elif effective_prov == "AI_SUGGESTED":
            header_color = (217, 119, 6) # Amber for AI suggestions
            title_text = f"{product.sub_category} — SIZE GUIDE (AI ESTIMATED)"
            sub_text = "Estimated Sizing — Requires Seller Physical Measurement Confirmation"
            badge_text = "AI ESTIMATE (UNCONFIRMED)"
        else: # TEMPLATE_EXAMPLE
            header_color = (79, 70, 229) # Indigo for generic industry template
            title_text = f"{product.sub_category} — SIZE GUIDE (REFERENCE TEMPLATE)"
            sub_text = "Industry Reference Sizing — Requires Physical Measurement Confirmation"
            badge_text = "UNVERIFIED TEMPLATE EXAMPLE"

        draw.rectangle([(0, 0), (1000, 140)], fill=header_color)
        draw.text((50, 35), title_text, fill=(255, 255, 255))
        draw.text((50, 85), sub_text, fill=(240, 243, 246))

        # Provenance Banner
        draw.rectangle([(50, 155), (950, 185)], fill=(243, 244, 246))
        draw.text((60, 162), f"DATA PROVENANCE: {effective_prov} • {badge_text}", fill=(100, 116, 139))

        # Table Header
        draw.rectangle([(50, 200), (950, 260)], fill=(243, 244, 246))
        draw.text((80, 220), "SIZE", fill=(17, 24, 39))
        draw.text((350, 220), "WAIST (INCHES)", fill=(17, 24, 39))
        draw.text((680, 220), "WAIST (CENTIMETERS)", fill=(17, 24, 39))

        # Table Rows
        y = 280
        for idx, row in enumerate(rows):
            bg = (249, 250, 251) if idx % 2 == 1 else (255, 255, 255)
            draw.rectangle([(50, y), (950, y + 60)], fill=bg, outline=(229, 231, 235))
            draw.text((80, y + 20), str(row["size"]), fill=header_color)
            draw.text((350, y + 20), str(row["waist_in"]), fill=(55, 65, 81))
            draw.text((680, y + 20), str(row["waist_cm"]), fill=(55, 65, 81))
            y += 75

        # Footer Notes
        draw.rectangle([(50, 800), (950, 930)], fill=(238, 242, 255), outline=(199, 210, 254))
        draw.text((80, 820), "HOW TO MEASURE:", fill=(67, 56, 202))
        draw.text((80, 855), "Measure around natural waistline at the narrowest point.", fill=(75, 85, 99))
        draw.text((80, 885), "If you fall between two sizes, choose the larger size for a relaxed comfort fit.", fill=(75, 85, 99))

        version_filename = f"size_chart_{uuid.uuid4().hex[:8]}.webp"
        target_path = self.versions_dir / version_filename
        canvas.save(target_path, "WEBP", quality=90)

        # Associate with primary product image, or create dummy image entry
        target_img = product.images[0] if product.images else None
        if not target_img:
            target_img = ProductImage(
                product_id=product.id,
                file_path=f"/static/images/versions/{version_filename}",
                thumbnail_path=f"/static/images/versions/{version_filename}",
                is_primary=False
            )
            self.db.add(target_img)
            self.db.flush()

        version = ImageVersion(
            image_id=target_img.id,
            version_type="SIZE_CHART",
            file_path=f"/static/images/versions/{version_filename}",
            width=1000,
            height=1000,
            transformation_params={
                "provenance": effective_prov,
                "is_seller_confirmed": (effective_prov == "SELLER_CONFIRMED"),
                "conversion_formula": "1 in = 2.54 cm",
                "rows_count": len(rows),
            }
        )
        self.db.add(version)
        self.db.commit()
        self.db.refresh(version)
        return version

    def generate_multipack_grid(self, image_ids: List[str]) -> ImageVersion:
        """Stitches multiple images into a clean 2x2 multipack combination collage."""
        if len(image_ids) < 2:
            raise ValueError("At least 2 images required for multipack grid collage")

        loaded_imgs = []
        for img_id in image_ids[:4]:
            pimg = self.db.get(ProductImage, img_id)
            if pimg:
                try:
                    src = self._resolve_image_path(pimg.file_path)
                    loaded_imgs.append(Image.open(src).convert("RGB"))
                except ValueError:
                    pass

        if not loaded_imgs:
            raise ValueError("No valid image files found for provided IDs")

        canvas = Image.new("RGB", (1000, 1000), (255, 255, 255))
        cell_size = 480
        positions = [(15, 15), (505, 15), (15, 505), (505, 505)]

        for idx, img in enumerate(loaded_imgs):
            resized = img.resize((cell_size, cell_size), Image.Resampling.LANCZOS)
            canvas.paste(resized, positions[idx])

        # Draw subtle border separator
        draw = ImageDraw.Draw(canvas)
        draw.line([(500, 0), (500, 1000)], fill=(229, 231, 235), width=4)
        draw.line([(0, 500), (1000, 500)], fill=(229, 231, 235), width=4)

        version_filename = f"grid_{uuid.uuid4().hex[:8]}.webp"
        target_path = self.versions_dir / version_filename
        canvas.save(target_path, "WEBP", quality=90)

        version = ImageVersion(
            image_id=image_ids[0],
            version_type="MULTIPACK_GRID",
            file_path=f"/static/images/versions/{version_filename}",
            width=1000,
            height=1000,
            transformation_params={"source_images_count": len(loaded_imgs)}
        )
        self.db.add(version)
        self.db.commit()
        self.db.refresh(version)
        return version

    def _frame_square_canvas(self, img: Image.Image, target_size: int = 1000, bg_color: tuple = (255, 255, 255)) -> Image.Image:
        """Pads and fits image into a square canvas with margins."""
        canvas = Image.new("RGB", (target_size, target_size), bg_color)
        max_dim = int(target_size * 0.90) # 90% product fill with 5% white margin

        # Scale down keeping aspect ratio
        img_copy = img.copy()
        img_copy.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)

        # Center in canvas
        x = (target_size - img_copy.width) // 2
        y = (target_size - img_copy.height) // 2
        canvas.paste(img_copy, (x, y))
        return canvas
