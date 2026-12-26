import json
import os
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO


def detect(image_path):
    """
    Detect objects in an image using YOLOv8n.

    Args:
        image_path (str): Path to the input image.

    Returns:
        list: A list of dictionaries, each containing:
            - label (str): Object class name
            - confidence (float): Detection confidence (0-1)
            - box (list): [x1, y1, x2, y2] in pixel coordinates
    """
    # Validate image path exists
    if not os.path.exists(image_path):
        raise ValueError(f"Image path does not exist: {image_path}")

    # Initialize YOLO model with CPU backend
    model = YOLO('yolov8n.pt')

    try:
        # Perform inference directly on the image path (OpenCV handles loading internally)
        results = model(image_path, conf=0.25, iou=0.45, device='cpu', verbose=False)

        detections = []

        # Iterate over all images in the result list (handle batched inputs if any)
        for res in results:
            # Check if boxes exist before proceeding
            if len(res.boxes) == 0:
                continue

            # Safely access box attributes only if they contain data
            xyxy_list = res.boxes.xyxy.cpu().numpy()
            cls_list = res.boxes.cls.cpu().numpy()
            conf_list = res.boxes.conf.cpu().numpy()

            # Ensure the lists are not empty before indexing
            if len(xyxy_list) == 0 or len(cls_list) == 0:
                continue

            for i in range(len(xyxy_list)):
                x1, y1, x2, y2 = xyxy_list[i]
                cls_id = int(cls_list[i])
                confidence = float(conf_list[i])

                # Get class name from model's mapping
                label = res.names[cls_id]

                detections.append({
                    'label': label,
                    'confidence': confidence,
                    'box': [float(x1), float(y1), float(x2), float(y2)]
                })

        return detections

    except ValueError as e:
        raise ValueError(f"Invalid input or file error: {e}")
    except Exception as e:
        raise Exception(f"Detection failed: {e}")


if __name__ == '__main__':
    # Test image path
    test_image_path = r"G:\MAS\sandbox\images\test1.jpeg"

    try:
        result_list = detect(test_image_path)
        print(f"Detected {len(result_list)} objects:")
        for item in result_list:
            print(item)
    except Exception as e:
        print(f"Error during detection: {e}")