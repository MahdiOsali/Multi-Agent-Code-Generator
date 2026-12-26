from ultralytics import YOLO

def detect(image_path):
    model = YOLO("yolov8n.pt")
    results = model(image_path, device="cpu", verbose=False)
    
    detections = []
    for result in results:
        boxes = result.boxes.xyxy.cpu().tolist()
        cls_ids = result.boxes.cls.cpu().tolist()
        confs = result.boxes.conf.cpu().tolist()
        names = result.names
        
        for i, box in enumerate(boxes):
            x1, y1, x2, y2 = box
            class_id = cls_ids[i]
            confidence = float(confs[i])
            label = names[class_id]
            
            detections.append({
                "label": label,
                "confidence": confidence,
                "box": [float(x1), float(y1), float(x2), float(y2)]
            })
    
    return detections