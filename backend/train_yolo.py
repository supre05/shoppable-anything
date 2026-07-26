"""
Fine-tunes YOLOv8n on the remapped garment dataset (top/bottom/dress populated,
bag/shoes/accessory reserved for a later fine-tuning pass).

Usage (quick test run):
    python train_yolo.py --data yolo_dataset_remapped/data.yaml --epochs 5 --batch 4

Usage (full run later):
    python train_yolo.py --data yolo_dataset_remapped/data.yaml --epochs 60 --batch 8

Requires:
    pip install ultralytics
"""
import argparse
from ultralytics import YOLO


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True, help="Path to data.yaml")
    parser.add_argument("--epochs", type=int, default=60)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=8, help="Lower this (e.g. 4 or 2) if CPU RAM is limited")
    parser.add_argument("--model", default="yolov8n.pt", help="yolov8n.pt (nano) or yolov8s.pt (small)")
    args = parser.parse_args()

    model = YOLO(args.model)

    model.train(
        data=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        device="cpu",
        project="runs/garment_detect",
        name="yolov8n_garments",
        exist_ok=True,
        patience=15,       # early-stop if val loss plateaus (only matters on longer runs)
        save=True,
        plots=True,
        workers=0,          # avoids multiprocessing overhead issues on some CPU/Windows-WSL setups
    )

    print("\nTraining done.")
    print("Best weights: runs/garment_detect/yolov8n_garments/weights/best.pt")


if __name__ == "__main__":
    main()