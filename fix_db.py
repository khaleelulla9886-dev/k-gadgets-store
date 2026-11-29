import json
import base64
import os
from io import BytesIO
from PIL import Image

INPUT_JSON = "database.json"
OUTPUT_JSON = "database_fixed.json"
IMAGE_FOLDER = "product_images"

os.makedirs(IMAGE_FOLDER, exist_ok=True)

with open(INPUT_JSON, "r", encoding="utf-8") as f:
    data = json.load(f)

products = data.get("products", {})
count = 0

# Handle both dict (Firebase default) and list formats
items = products.items() if isinstance(products, dict) else enumerate(products)

for key, product in items:
    if not product or "images" not in product:
        continue

    new_images = []
    for idx, img_str in enumerate(product["images"]):
        if isinstance(img_str, str) and img_str.startswith("data:image/"):
            try:
                # Strip the Base64 header
                header, encoded = img_str.split(",", 1)
                img_bytes = base64.b64decode(encoded)
                img = Image.open(BytesIO(img_bytes)).convert("RGB")

                # Resize to max 800px width (keeps crisp quality, tiny file size)
                if img.width > 800:
                    ratio = 800 / float(img.width)
                    new_height = int(float(img.height) * ratio)
                    img = img.resize((800, new_height), Image.Resampling.LANCZOS)

                filename = f"prod_{key}_{idx}.webp"
                filepath = os.path.join(IMAGE_FOLDER, filename)
                img.save(filepath, "WEBP", quality=75)

                # Store only the lightweight path in Firebase
                new_images.append(f"{IMAGE_FOLDER}/{filename}")
                count += 1
            except Exception as e:
                print(f"Skipped image {idx} on product {key}: {e}")
                new_images.append(img_str)
        else:
            new_images.append(img_str)

    product["images"] = new_images

with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)

print(f"Done! Compressed {count} images into '{IMAGE_FOLDER}/'.")
print(f"Upload '{OUTPUT_JSON}' to Firebase and deploy the folder to Netlify.")