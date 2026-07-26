"""
Remaps DeepFashion2 (Roboflow "deepfashion2-small-32k" export) YOLO labels
from its 13 native classes down to this project's 6-class scheme:
    0 top
    1 bottom
    2 dress
    3 bag       (no DF2 examples - populated later from another source)
    4 shoes     (no DF2 examples - populated later from another source)
    5 accessory (no DF2 examples - populated later from another source)

Usage:
    python remap_classes.py --src "DeepFashion2 Small-32k.v1i.yolov8" --dst yolo_dataset_remapped

This does NOT modify your original downloaded folder - it copies images and
rewrites label files into --dst, plus writes a new data.yaml.
"""
import argparse
import shutil
from pathlib import Path

# Index in the ORIGINAL data.yaml -> index in the NEW 6-class scheme
DF2_TO_NEW = {
    0: 2,   # long sleeve dress   -> dress
    1: 0,   # long sleeve outwear -> top
    2: 0,   # long sleeve top     -> top
    3: 2,   # short sleeve dress  -> dress
    4: 0,   # short sleeve outwear-> top
    5: 0,   # short sleeve top    -> top
    6: 1,   # shorts              -> bottom
    7: 1,   # skirt               -> bottom
    8: 2,   # sling dress         -> dress
    9: 0,   # sling               -> top
    10: 1,  # trousers            -> bottom
    11: 2,  # vest dress          -> dress
    12: 0,  # vest                -> top
}

NEW_NAMES = ["top", "bottom", "dress", "bag", "shoes", "accessory"]


def remap_split(src_root: Path, dst_root: Path, split: str):
    src_img_dir = src_root / split / "images"
    src_lbl_dir = src_root / split / "labels"
    dst_img_dir = dst_root / split / "images"
    dst_lbl_dir = dst_root / split / "labels"

    if not src_img_dir.exists():
        print(f"[skip] {split}: no images dir found at {src_img_dir}")
        return 0, 0

    dst_img_dir.mkdir(parents=True, exist_ok=True)
    dst_lbl_dir.mkdir(parents=True, exist_ok=True)

    n_images = 0
    n_boxes = 0

    for label_file in src_lbl_dir.glob("*.txt"):
        image_stem = label_file.stem
        # find matching image (jpg/png/jpeg)
        image_path = None
        for ext in (".jpg", ".jpeg", ".png"):
            candidate = src_img_dir / f"{image_stem}{ext}"
            if candidate.exists():
                image_path = candidate
                break
        if image_path is None:
            print(f"[warn] no image found for label {label_file.name}, skipping")
            continue

        new_lines = []
        for line in label_file.read_text().strip().splitlines():
            if not line.strip():
                continue
            parts = line.split()
            old_cls = int(parts[0])
            if old_cls not in DF2_TO_NEW:
                print(f"[warn] unknown class id {old_cls} in {label_file.name}, skipping box")
                continue
            new_cls = DF2_TO_NEW[old_cls]
            new_lines.append(" ".join([str(new_cls)] + parts[1:]))
            n_boxes += 1

        if not new_lines:
            # no valid boxes left in this image, skip it entirely
            continue

        shutil.copy2(image_path, dst_img_dir / image_path.name)
        (dst_lbl_dir / label_file.name).write_text("\n".join(new_lines) + "\n")
        n_images += 1

    return n_images, n_boxes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--src", required=True, help="Path to downloaded DeepFashion2 YOLO folder")
    parser.add_argument("--dst", required=True, help="Output folder for remapped dataset")
    args = parser.parse_args()

    src_root = Path(args.src)
    dst_root = Path(args.dst)

    total_images = 0
    total_boxes = 0
    for split in ("train", "valid", "test"):
        n_img, n_box = remap_split(src_root, dst_root, split)
        print(f"{split}: {n_img} images, {n_box} boxes")
        total_images += n_img
        total_boxes += n_box

    # write new data.yaml
    yaml_content = f"""train: train/images
val: valid/images
test: test/images

nc: {len(NEW_NAMES)}
names: {NEW_NAMES}
"""
    (dst_root / "data.yaml").write_text(yaml_content)

    print(f"\nDone. Total: {total_images} images, {total_boxes} boxes.")
    print(f"Remapped dataset written to: {dst_root.resolve()}")
    print(f"New data.yaml written to: {(dst_root / 'data.yaml').resolve()}")


if __name__ == "__main__":
    main()