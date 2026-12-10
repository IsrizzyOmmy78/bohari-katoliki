import base64
import json
import re
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils.text import slugify

from shop.models import (
    Bundle,
    BundleItem,
    Category,
    Product,
    ProductImage,
    SubCategory,
    Team,
)

CATEGORY_EN = {
    "Ekaristi": "Eucharist",
    "Msimu": "This season",
    "Mashati ya mapadre": "Clergy shirts",
    "Vifaa vya liturujia": "Liturgical items",
    "Rozali": "Rosaries",
    "Misalaba": "Crucifixes",
    "Mishumaa": "Church candles",
    "Divai ya misa": "Mass wine",
    "Biblia": "Bibles",
    "Sanamu": "Statues",
    "Zilizopo": "In stock",
    "Mavazi ya liturujia": "Priest vestments",
}

SUBCATEGORY_EN = {
    "Tabernakulo": "Tabernacles",
    "Kalisi na siborio": "Chalices & ciboria",
    "Paten": "Patens",
    "Rozari": "Rosaries",
    "Bangili": "Rosary bracelets",
    "Vifaa vya rozari": "Rosary accessories",
}


def decode_data_uri(uri):
    if not uri or not isinstance(uri, str) or not uri.startswith("data:"):
        return None, None
    header, _, b64data = uri.partition(",")
    mime = header[5:].split(";")[0] if header.startswith("data:") else "image/jpeg"
    ext = {
        "image/jpeg": "jpg",
        "image/jpg": "jpg",
        "image/png": "png",
        "image/webp": "webp",
        "image/gif": "gif",
    }.get(mime, "jpg")
    try:
        return base64.b64decode(b64data), ext
    except Exception:
        return None, None


class Command(BaseCommand):
    help = "Import products, teams and bundles extracted from the original website into the database."

    def add_arguments(self, parser):
        parser.add_argument(
            "--force",
            action="store_true",
            help="Re-import images even if files already exist.",
        )

    def handle(self, *args, **options):
        force = options["force"]
        data_dir = Path(settings.BASE_DIR) / "scripts" / "extracted"
        products_path = data_dir / "products.json"
        teams_path = data_dir / "teams.json"
        bundles_path = data_dir / "bundles.json"

        if not products_path.exists():
            self.stderr.write(
                self.style.ERROR(
                    "products.json not found. Run `node scripts/extract.js` first."
                )
            )
            return

        products = json.loads(products_path.read_text(encoding="utf-8"))
        teams_data = (
            json.loads(teams_path.read_text(encoding="utf-8"))
            if teams_path.exists()
            else {"TEAMS": [], "TIMG": []}
        )
        bundles = (
            json.loads(bundles_path.read_text(encoding="utf-8"))
            if bundles_path.exists()
            else []
        )

        categories = {}
        subcategories = {}
        imported_products = 0
        skipped_images = 0

        for index, p in enumerate(products):
            cat_name = p.get("category") or "Bidhaa"
            if cat_name not in categories:
                categories[cat_name] = Category.objects.update_or_create(
                    name=cat_name,
                    defaults={
                        "name_en": CATEGORY_EN.get(cat_name, cat_name),
                        "slug": slugify(CATEGORY_EN.get(cat_name, cat_name))
                        or slugify(cat_name),
                        "sort_order": len(categories),
                    },
                )[0]
            category = categories[cat_name]

            sub_name = (p.get("sub") or "").strip()
            subcategory = None
            if sub_name:
                key = (cat_name, sub_name)
                if key not in subcategories:
                    subcategories[key] = SubCategory.objects.update_or_create(
                        name=sub_name,
                        category=category,
                        defaults={
                            "name_en": SUBCATEGORY_EN.get(sub_name, sub_name),
                            "sort_order": len(subcategories),
                        },
                    )[0]
                subcategory = subcategories[key]

            product, created = Product.objects.update_or_create(
                legacy_id=p["id"],
                defaults={
                    "name": p.get("name", ""),
                    "name_en": p.get("en", ""),
                    "category": category,
                    "subcategory": subcategory,
                    "product_type": p.get("type", ""),
                    "price": p.get("price") or 0,
                    "old_price": p.get("old") or None,
                    "from_price": bool(p.get("from")),
                    "description": p.get("desc", "") or "",
                    "description_en": p.get("descEn", "") or "",
                    "short_description": p.get("short", "") or "",
                    "short_description_en": p.get("shortEn", "") or "",
                    "tag": p.get("tag", "") or "",
                    "tag_en": p.get("tagEn", "") or "",
                    "hidden": bool(p.get("hidden")),
                    "is_statue": bool(p.get("statue")),
                    "in_stock": not bool(p.get("hidden")),
                    "is_active": True,
                },
            )

            image_bytes, ext = decode_data_uri(p.get("image"))
            if image_bytes and (
                force
                or not product.image
                or not product.image.storage.exists(product.image.name)
            ):
                filename = f"p{product.legacy_id}.{ext}"
                product.image.save(filename, ContentFile(image_bytes), save=False)
                product.save(update_fields=["image"])
            elif not image_bytes:
                skipped_images += 1

            gallery = p.get("images") or []
            if len(gallery) > 1 and (force or not product.gallery.exists()):
                product.gallery.all().delete()
                for j, uri in enumerate(gallery[1:], start=1):
                    data, gext = decode_data_uri(uri)
                    if not data:
                        continue
                    gallery_obj = ProductImage(product=product, sort_order=j)
                    gallery_obj.image.save(
                        f"p{product.legacy_id}_{j}.{gext}", ContentFile(data), save=False
                    )
                    gallery_obj.save()

            also_names = p.get("also") or []
            also_objs = []
            for also_name in also_names:
                if not also_name:
                    continue
                if also_name not in categories:
                    categories[also_name] = Category.objects.update_or_create(
                        name=also_name,
                        defaults={
                            "name_en": CATEGORY_EN.get(also_name, also_name),
                            "slug": slugify(CATEGORY_EN.get(also_name, also_name))
                            or slugify(also_name),
                            "sort_order": len(categories),
                        },
                    )[0]
                also_objs.append(categories[also_name])
            product.also_categories.set(also_objs)

            imported_products += 1

        imported_teams = 0
        for i, team in enumerate(teams_data.get("TEAMS", [])):
            team_obj, _ = Team.objects.update_or_create(
                sort_order=i,
                defaults={
                    "cls": team.get("cls", ""),
                    "sw": team.get("sw") or {},
                    "en": team.get("en") or {},
                    "rel": team.get("rel", "") or "",
                },
            )
            images = teams_data.get("TIMG", [])
            if i < len(images):
                data, ext = decode_data_uri(images[i])
                if data and (
                    force
                    or not team_obj.image
                    or not team_obj.image.storage.exists(team_obj.image.name)
                ):
                    team_obj.image.save(
                        f"team_{i}.{ext}", ContentFile(data), save=False
                    )
                    team_obj.save(update_fields=["image"])
            imported_teams += 1

        imported_bundles = 0
        product_map = {p.legacy_id: p for p in Product.objects.all()}
        for i, bundle in enumerate(bundles):
            bundle_obj, _ = Bundle.objects.update_or_create(
                title_sw=bundle.get("sw", f"Bundle {i}"),
                defaults={
                    "title_en": bundle.get("en", "") or "",
                    "description_sw": bundle.get("dsw", "") or "",
                    "description_en": bundle.get("den", "") or "",
                    "sort_order": i,
                    "is_active": True,
                },
            )
            bundle_obj.items.all().delete()
            for row in bundle.get("it", []):
                legacy_id, qty = row[0], row[1]
                label_sw = row[2] if len(row) > 2 else ""
                label_en = row[3] if len(row) > 3 else ""
                product = product_map.get(legacy_id)
                if not product:
                    continue
                BundleItem.objects.create(
                    bundle=bundle_obj,
                    product=product,
                    quantity=qty,
                    label_sw=label_sw,
                    label_en=label_en,
                )
            imported_bundles += 1

        admin_user, admin_created = get_user_model().objects.get_or_create(
            username="admin",
            defaults={
                "email": "admin@bohari.local",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        admin_user.is_staff = True
        admin_user.is_superuser = True
        admin_user.set_password("bohari2026")
        admin_user.save()

        self.stdout.write(
            self.style.SUCCESS(
                f"Import complete: {imported_products} products, "
                f"{len(categories)} categories, {len(subcategories)} subcategories, "
                f"{imported_teams} teams, {imported_bundles} bundles."
            )
        )
        self.stdout.write(
            self.style.SUCCESS(
                "Dashboard admin ready: username 'admin', password 'bohari2026'."
            )
        )
        if skipped_images:
            self.stdout.write(
                self.style.WARNING(f"{skipped_images} products had no decodable image.")
            )
