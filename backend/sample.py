from ultralytics import YOLO
m = YOLO("best.pt")
print(m.names)