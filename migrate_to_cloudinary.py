import json
import os
import requests

CLOUD_NAME = "q5w77ozk"
UPLOAD_PRESET = "kgadgets_preset"
UPLOAD_URL = f"https://api.cloudinary.com/v1_1/{CLOUD_NAME}/image/upload"

INPUT_JSON = "database_current.json"
OUTPUT_JSON = "database_cloudinary.json"
CACHE_FILE = "upload_cache.json"

# Load previous upload progress (allows safe resume if internet drops)
if os.path.exists(CACHE_FILE):
    with open(CACHE_FILE, "r", encoding="utf-8") as f:
        upload_cache = json.load(f)
else:
    upload_cache = {}

with open(INPUT_JSON, "r", encoding="utf-8") as f:
    data = json.load(f)

products = data.get("products", {})
items = list(products.items()) if isinstance(products, dict) else list(enumerate(products))

uploaded_count = 0
skipped_cloud = 0
failed_count = 0

for key, product in items:
    if not product or "images" not in product:
        continue

    new_images = []
    for img_path in product["images"]:
        # Already a web/Cloudinary URL -> keep as-is
        if isinstance(img_path, str) and (img_path.startswith("http://") or img_path.startswith("https://")):
            new_images.append(img_path)
            skipped_cloud += 1
            continue

        # Already uploaded in a previous run -> reuse URL from cache
        if img_path in upload_cache:
            new_images.append(upload_cache[img_path])
            continue

        # Local file path (e.g., product_images/prod_...webp)
        local_file = os.path.normpath(img_path)
        if not os.path.exists(local_file):
            print(f"[MISSING] File not found: {local_file}")
            new_images.append(img_path)
            failed_count += 1
            continue

        try:
            with open(local_file, "rb") as img_file:
                res = requests.post(
                    UPLOAD_URL,
                    data={"upload_preset": UPLOAD_PRESET},
                    files={"file": img_file},
                    timeout=60
                )

            result = res.json()
            if res.status_code == 200 and "secure_url" in result:
                optimized_url = result["secure_url"].replace("/upload/", "/upload/f_auto,q_auto,w_800/")
                upload_cache[img_path] = optimized_url
                new_images.append(optimized_url)
                uploaded_count += 1
                print(f"[OK #{uploaded_count}] {img_path} -> Cloudinary")

                # Save cache after every upload so progress is never lost
                with open(CACHE_FILE, "w", encoding="utf-8") as cf:
                    json.dump(upload_cache, cf, indent=2)
            else:
                print(f"[ERROR] {img_path}: {result.get('error', {}).get('message', 'Upload failed')}")
                new_images.append(img_path)
                failed_count += 1

        except Exception as e:
            print(f"[ERROR] {img_path}: {e}")
            new_images.append(img_path)
            failed_count += 1

    product["images"] = new_images

with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)

print("\n--- Migration Complete ---")
print(f"Newly uploaded to Cloudinary: {uploaded_count}")
print(f"Already on Cloudinary (skipped): {skipped_cloud}")
print(f"Failed / Missing: {failed_count}")
print(f"Saved updated database to: {OUTPUT_JSON}")