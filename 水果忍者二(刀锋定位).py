import cv2
import numpy as np

# 初始化摄像头
cap = cv2.VideoCapture(0)

# 设置窗口大小
cv2.namedWindow('Fruit Ninja', cv2.WINDOW_NORMAL)

# 定义刀锋划过的效果
def draw_blade(frame, points):
    if len(points) >= 2:
        # 使用渐变颜色绘制拖尾
        for i in range(1, len(points)):
            alpha = (len(points) - i) / len(points)  # 控制透明度
            color = (0, int(255 * alpha), int(255 * (1 - alpha)))  # 渐变绿色
            thickness = int(5 * alpha) + 1  # 拖尾逐渐变细
            cv2.line(frame, points[i - 1], points[i], color, thickness)

# 用于存储刀锋划过的点
blade_points = []

while True:
    ret, frame = cap.read()
    if not ret:
        break

    # 翻转图像，使其看起来像镜子
    frame = cv2.flip(frame, 1)

    # 转换为HSV颜色空间，便于肤色检测
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # 定义肤色的HSV范围
    lower_skin = np.array([0, 48, 80], dtype=np.uint8)  # 调整后的范围
    upper_skin = np.array([20, 255, 255], dtype=np.uint8)

    # 创建肤色掩码
    mask = cv2.inRange(hsv, lower_skin, upper_skin)

    # 对掩码进行形态学操作，去除噪声
    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.erode(mask, kernel, iterations=2)
    mask = cv2.dilate(mask, kernel, iterations=2)

    # 查找轮廓
    contours, _ = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)

    # 找到最大的轮廓（假设是手掌）
    max_contour = None
    if contours:
        # 过滤掉面积过大的轮廓（比如脸部）
        filtered_contours = [cnt for cnt in contours if cv2.contourArea(cnt) < 10000]
        if filtered_contours:
            max_contour = max(filtered_contours, key=cv2.contourArea)

    if max_contour is not None:
        # 计算轮廓的凸包
        hull = cv2.convexHull(max_contour)
        # 绘制凸包（可选）
        # cv2.drawContours(frame, [hull], -1, (0, 255, 0), 2)

        # 获取凸包的中心点
        moments = cv2.moments(max_contour)
        if moments['m00'] != 0:
            cx = int(moments['m10'] / moments['m00'])
            cy = int(moments['m01'] / moments['m00'])

            # 更新刀锋路径
            blade_points.append((cx, cy))

            # 限制拖尾长度
            if len(blade_points) > 10:  # 只保留最近的10个点
                blade_points.pop(0)

    # 绘制刀锋划过的效果
    draw_blade(frame, blade_points)

    # 显示图像
    cv2.imshow('Fruit Ninja', frame)

    # 按下 'q' 键退出
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# 释放摄像头并关闭窗口
cap.release()
cv2.destroyAllWindows()