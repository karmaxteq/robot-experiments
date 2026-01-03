#!/usr/bin/env python3
"""
Generate chessboard images for camera calibration testing.
"""

import cv2
import numpy as np
import os

def generate_chessboard_image(width=640, height=480, board_size=(9, 6), square_size=40):
    """
    Generate a chessboard pattern image that OpenCV can reliably detect.

    Args:
        width: Image width
        height: Image height
        board_size: Chessboard size (width, height) in squares (inner corners)
        square_size: Size of each square in pixels

    Returns:
        Generated chessboard image
    """
    # 创建白色背景
    img = np.ones((height, width, 3), dtype=np.uint8) * 255

    # 计算棋盘尺寸（board_size是内部角点，所以我们需要board_size+1个方块）
    squares_width = board_size[0] + 1  # 角点 = 方块 - 1
    squares_height = board_size[1] + 1

    board_width = squares_width * square_size
    board_height = squares_height * square_size

    # 将棋盘居中在图像中
    offset_x = (width - board_width) // 2
    offset_y = (height - board_height) // 2

    # 绘制棋盘图案 - 从左上角开始为黑色
    for i in range(squares_height):  # 方块行
        for j in range(squares_width):  # 方块列
            # 棋盘图案：交替颜色
            color = (0, 0, 0) if (i + j) % 2 == 0 else (255, 255, 255)

            # 计算方块位置
            x1 = offset_x + j * square_size
            y1 = offset_y + i * square_size
            x2 = x1 + square_size
            y2 = y1 + square_size

            # 确保我们不会超出图像边界
            x1 = max(0, min(x1, width))
            x2 = max(0, min(x2, width))
            y1 = max(0, min(y1, height))
            y2 = max(0, min(y2, height))

            # 绘制方块
            cv2.rectangle(img, (x1, y1), (x2, y2), color, -1)

    return img

def add_noise_and_distortion(img, noise_level=5):
    """
    Add some realistic noise and slight distortion to make images more realistic.
    """
    # 添加高斯噪声
    noise = np.random.normal(0, noise_level, img.shape).astype(np.uint8)
    noisy_img = cv2.add(img, noise)

    # 添加轻微模糊来模拟相机镜头效果
    blurred = cv2.GaussianBlur(noisy_img, (3, 3), 0)

    return blurred

def generate_multiple_views(output_dir, num_images=5):
    """
    Generate multiple chessboard images from different simulated viewpoints.
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    board_size = (9, 6)  # 标准棋盘大小

    for i in range(num_images):
        # 生成基础棋盘
        img = generate_chessboard_image(board_size=board_size)

        # 应用不同的变换以增加多样性
        if i == 0:
            # 原始
            transformed = img
        elif i == 1:
            # 轻微旋转
            center = (img.shape[1] // 2, img.shape[0] // 2)
            rotation_matrix = cv2.getRotationMatrix2D(center, 5, 1.0)
            transformed = cv2.warpAffine(img, rotation_matrix, (img.shape[1], img.shape[0]),
                                       borderValue=(255, 255, 255))
        elif i == 2:
            # 轻微透视变换
            pts1 = np.float32([[0, 0], [639, 0], [0, 479], [639, 479]])
            pts2 = np.float32([[10, 10], [629, 5], [5, 474], [634, 479]])
            matrix = cv2.getPerspectiveTransform(pts1, pts2)
            transformed = cv2.warpPerspective(img, matrix, (640, 480),
                                            borderValue=(255, 255, 255))
        elif i == 3:
            # 轻微缩小
            scaled = cv2.resize(img, None, fx=0.9, fy=0.9)
            transformed = np.ones_like(img) * 255
            offset_x = (640 - scaled.shape[1]) // 2
            offset_y = (480 - scaled.shape[0]) // 2
            transformed[offset_y:offset_y+scaled.shape[0],
                       offset_x:offset_x+scaled.shape[1]] = scaled
        else:
            # 不同的光照/对比度
            transformed = cv2.convertScaleAbs(img, alpha=1.2, beta=-20)

        # 添加噪声以增加真实感
        final_img = add_noise_and_distortion(transformed)

        # 保存图像
        filename = f"chessboard_{i+1:02d}.png"
        filepath = os.path.join(output_dir, filename)
        cv2.imwrite(filepath, final_img)
        print(f"Generated {filepath}")

def main():
    """Main function to generate chessboard calibration images."""
    # 获取此脚本的目录
    script_dir = os.path.dirname(os.path.abspath(__file__))

    # 为校准图像创建calib子目录
    calib_dir = os.path.join(script_dir, "calib")

    print(f"Generating chessboard images in {calib_dir}")
    generate_multiple_views(calib_dir, num_images=8)

    print("Chessboard image generation complete!")
    print(f"Images saved to: {calib_dir}")
    print("You can now run camera calibration with these images.")

if __name__ == "__main__":
    main()
