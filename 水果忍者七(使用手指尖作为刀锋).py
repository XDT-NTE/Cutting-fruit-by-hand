import cv2
import numpy as np
import random
import time
import os
from PIL import Image
# import simpleaudio as sa  # 导入 simpleaudio 库用于播放音效
import threading  # 引入多线程模块
import pygame  # 导入 pygame 用于播放背景音乐

# 初始化 Pygame 模块
pygame.mixer.init()


# 异步播放背景音乐的函数
def play_background_music(file_path, loop=True):
    """
    异步播放背景音乐。

    参数：
    - file_path: 音乐文件路径（例如 "background_music.mp3"）。
    - loop: 是否循环播放，默认为 True。
    """

    def music_thread():
        try:
            # 加载音乐文件
            pygame.mixer.music.load(file_path)
            # 播放音乐（-1 表示循环播放）
            pygame.mixer.music.play(-1 if loop else 0)
            # 保持线程运行直到音乐播放结束
            while pygame.mixer.music.get_busy():
                continue
        except Exception as e:
            print(f"播放音乐时出错: {e}")

    # 在单独的线程中播放音乐，避免阻塞主程序
    music_thread = threading.Thread(target=music_thread, daemon=True)
    music_thread.start()


# 初始化摄像头
cap = cv2.VideoCapture(0)

# 设置窗口大小
cv2.namedWindow('CS', cv2.WINDOW_NORMAL)
cv2.resizeWindow('CS', 1920, 1080)


# 使用 PIL 加载图片并转换为 OpenCV 格式
def load_image_with_pil(path):
    try:
        img = Image.open(path).convert('RGBA')  # 确保图片有透明通道
        img_np = np.array(img)
        return img_np
    except Exception as e:
        print(f"Error loading image {path}: {e}")
        return None


# 定义刀锋划过的效果
# 定义刀锋划过的效果（改进版）
import random

# 粒子系统数据结构
particles = []


def draw_polygon(frame, center, size, color, num_sides=5):
    """
    在指定位置绘制一个多边形（用于模拟火屑）。
    """
    x, y = center
    angle_step = 2 * np.pi / num_sides
    points = []
    for i in range(num_sides):
        angle = i * angle_step + random.uniform(0, 2 * np.pi)  # 随机旋转角度
        dx = int(size * np.cos(angle))
        dy = int(size * np.sin(angle))
        points.append((x + dx, y + dy))
    points = np.array(points, dtype=np.int32)
    cv2.fillPoly(frame, [points], color)


def update_particles(frame):
    """
    更新粒子状态并绘制粒子效果，模拟火焰动态和火屑。
    """
    global particles
    new_particles = []
    for particle in particles:
        # 获取粒子属性
        x, y, color, size, alpha = particle

        # 更新粒子位置（模拟火焰向上漂浮）
        y -= random.randint(2, 5)  # 粒子向上移动更快
        x += random.randint(-3, 3)  # 粒子左右摆动更大

        # 更新粒子颜色（模拟火焰颜色渐变）
        b, g, r = color
        b = max(0, b - 10)  # 蓝色快速减少
        g = max(0, g - 5)  # 绿色逐渐减少
        r = min(255, r + 5)  # 红色逐渐增加
        color = (b, g, r)

        # 绘制火屑（多边形）
        if alpha > 0:  # 如果粒子透明度大于0，则绘制
            draw_polygon(frame, (x, y), size, color, num_sides=random.randint(3, 7))

        # 更新粒子透明度和大小（逐渐消失）
        alpha -= 0.1  # 加快粒子消失速度
        size -= 0.2  # 加快粒子缩小速度
        if alpha > 0 and size > 0:  # 如果粒子仍然可见，则保留
            new_particles.append((x, y, color, int(size), alpha))

    # 更新粒子列表
    particles = new_particles


def draw_blade(frame, points):
    """
    在绘制刀锋的同时添加粒子效果，模拟火焰效果。
    """
    if len(points) < 2:
        return

    # 使用颜色渐变和透明度控制模拟火焰效果
    for i in range(1, len(points)):
        alpha = (len(points) - i) / len(points)  # 计算透明度因子
        # 火焰颜色：从橙色（头部）逐渐过渡到红色（尾部）
        color = (
            int(20 + 200 * (1 - alpha)),  # B通道：逐渐降低
            int(150 * (1 - alpha)),  # G通道：逐渐降低
            int(255 * (1 - alpha) + 50 * alpha)  # R通道：橙色 -> 红色
        )
        thickness = max(2, int(10 * alpha) + 1)  # 火焰宽度随距离逐渐减小，但保持尖锐

        # 绘制线段
        cv2.line(frame, points[i - 1], points[i], color, thickness)

        # 添加粒子效果
        if random.random() < 0.4:  # 增加粒子生成概率以模拟火焰的密集感
            # 在当前点附近生成粒子
            offset_x = random.randint(-10, 10)
            offset_y = random.randint(-10, 10)
            particle_color = tuple(map(int, color))  # 粒子继承火焰的颜色
            particle_size = random.randint(5, 10)  # 粒子大小稍大以模拟火屑
            particle_alpha = 1.0  # 粒子初始透明度
            particles.append(
                (points[i][0] + offset_x, points[i][1] + offset_y, particle_color, particle_size, particle_alpha))

    # 添加模糊效果以模拟火焰的柔和感
    overlay = frame.copy()
    cv2.GaussianBlur(overlay, (25, 25), 0, dst=overlay)  # 增大模糊核以增强柔和感
    cv2.addWeighted(overlay, 0.5, frame, 0.5, 0, frame)  # 调整权重以平衡模糊效果与原图清晰度

    # 更新并绘制粒子
    update_particles(frame)


# 计算刀锋轨迹的总长度
def calculate_blade_length(points):
    if len(points) < 2:
        return 0
    total_length = 0
    for i in range(1, len(points)):
        x1, y1 = points[i - 1]
        x2, y2 = points[i]
        total_length += np.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
    return total_length


# 加载背景图片并调整为 1920x1080 分辨率
def load_background_image(path):
    try:
        background = cv2.imread(path)
        if background is None:
            print(f"Error: Unable to load background image {path}.")
            return None
        background = cv2.resize(background, (1920, 1080), interpolation=cv2.INTER_AREA)
        return background
    except Exception as e:
        print(f"Error loading background image {path}: {e}")
        return None


# 加载多张水果图片，并调整尺寸
fruit_images = []
fruit_paths = ['img/cm.png', 'img/li.png', 'img/ll.png', 'img/pg.png', 'img/pt.png']  # 替换为你的水果图片路径

max_fruit_size = 200  # 设置最大水果尺寸（宽高不超过100像素）

for path in fruit_paths:
    if not os.path.exists(path):
        print(f"Error: File not found - {path}. Please check the file path.")
        continue

    # 使用 OpenCV 加载图片，包括透明通道
    img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if img is None:
        print(f"Error: Failed to load image - {path}. Please ensure it's a valid image file.")
        continue

    # 获取图片的原始尺寸
    height, width = img.shape[:2]

    # 计算缩放比例，确保宽高不超过 max_fruit_size
    scale = max_fruit_size / max(height, width)
    new_height = int(height * scale)
    new_width = int(width * scale)

    # 调整图片尺寸
    resized_img = cv2.resize(img, (new_width, new_height), interpolation=cv2.INTER_AREA)

    # 添加到水果图片列表
    fruit_images.append(resized_img)

# 检查是否成功加载任何水果图片
if not fruit_images:
    print("Error: No valid fruit images found. Please check the file paths and integrity.")
    exit()

print(f"Successfully loaded {len(fruit_images)} fruit images.")

# 用于存储刀锋划过的点
blade_points = []

# 全局变量
frame_height, frame_width = 1080, 1920  # 设置窗口分辨率为 1920x1080
fruits = []
last_spawn_time = time.time()

# 加载背景图片
# background_path = 'img/background.jpg'  # 替换为你的背景图片路径
# background = load_background_image(background_path)
# if background is None:
#     print("Using black background instead.")
#     background = np.zeros((frame_height, frame_width, 3), dtype=np.uint8)  # 如果加载失败，使用黑色背景

# 加载挥刀音效
sword_sound_path = 'music/dao2.wav'  # 替换为你的音效文件路径
sword_sound_wave_obj = None
if os.path.exists(sword_sound_path):
    # sword_sound_wave_obj = sa.WaveObject.from_wave_file(sword_sound_path)
    pass
else:
    print("Warning: Sword sound file not found.")

# 加载砍中音效
kill_sound_path = 'music/killM.wav'
kill_sound_wave_obj = None
if os.path.exists(kill_sound_path):
    # kill_sound_wave_obj = sa.WaveObject.from_wave_file(kill_sound_path)
    pass
else:
    print("Warning: Kill sound file not found.")

# 加载水果出现音效
pull_sound_path = 'music/killM.wav'
pull_sound_wave_obj = None
if os.path.exists(pull_sound_path):
    # pull_sound_wave_obj = sa.WaveObject.from_wave_file(pull_sound_path)
    pass
else:
    print("Warning: pull sound file not found.")

# 上一次挥刀时间
last_sword_time = time.time()
current_sword_playback = None  # 存储当前挥刀音效的 Playback 对象

# 定义刀锋轨迹长度的最小阈值
MIN_BLADE_LENGTH = 500  # 刀锋轨迹长度必须大于这个值才会触发音效


# 定义一个函数用于异步播放音效
def play_sword_sound(num):
    global sword_sound_path,kill_sound_path
    if num == 0:
        if os.path.exists(kill_sound_path):
            try:
                # 加载音效文件
                sound = pygame.mixer.Sound(kill_sound_path)
                # 异步播放音效
                sound.play()
            except Exception as e:
                print(f"Error playing sound: {e}")
    else:
        if os.path.exists(sword_sound_path):
            try:
                # 加载音效文件
                sound = pygame.mixer.Sound(sword_sound_path)
                # 异步播放音效
                sound.play()
            except Exception as e:
                print(f"Error playing sound: {e}")


# 在主循环中调用此函数以检查是否需要播放音效
def check_and_play_sword_sound(blade_length,num):
    global last_sword_time
    current_time = time.time()
    if num == 0:
        # 创建一个新的线程来播放音效
        sound_thread = threading.Thread(target=play_sword_sound(0), daemon=True)
        sound_thread.start()
        last_sword_time = current_time
    else:
        if blade_length > MIN_BLADE_LENGTH and current_time - last_sword_time > 0.5:
            # 创建一个新的线程来播放音效
            sound_thread = threading.Thread(target=play_sword_sound(1), daemon=True)
            sound_thread.start()
            last_sword_time = current_time


# 播放背景音乐
music_file = "music/start.wav"  # 替换为你的背景音乐文件路径
play_background_music(music_file)


def detect_hand(frame):
    """
    检测手部区域并返回手掌顶部点。
    """
    # 调整图像大小以加快处理速度
    small_frame = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)

    # 转换为HSV颜色空间
    hsv = cv2.cvtColor(small_frame, cv2.COLOR_BGR2HSV)

    # 定义肤色的HSV范围（根据实际环境调整）
    lower_skin = np.array([0, 48, 80], dtype=np.uint8)  # 更宽松的范围
    upper_skin = np.array([20, 255, 255], dtype=np.uint8)

    # 创建肤色掩码
    mask = cv2.inRange(hsv, lower_skin, upper_skin)

    # 形态学操作去除噪声
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)  # 先膨胀后腐蚀
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)  # 先腐蚀后膨胀

    # 查找轮廓
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    # 找到最大的轮廓
    max_contour = None
    if contours:
        filtered_contours = [cnt for cnt in contours if cv2.contourArea(cnt) > 1000]  # 过滤掉小区域
        if filtered_contours:
            max_contour = max(filtered_contours, key=cv2.contourArea)

    # 如果找到最大轮廓，计算手掌顶部点
    if max_contour is not None:
        # 获取凸包
        hull = cv2.convexHull(max_contour)

        # 找到凸包中的最高点（y坐标最小的点）
        top_point = tuple(hull[hull[:, :, 1].argmin()][0])  # 最高点在缩小后的图像上的坐标
        top_point = (top_point[0] * 2, top_point[1] * 2)  # 恢复原始分辨率

        return top_point
    return None


def line_intersects_rect(line_start, line_end, rect_x, rect_y, rect_width, rect_height):
    """
    检查线段是否与矩形相交。
    :param line_start: 线段起点 (x1, y1)
    :param line_end: 线段终点 (x2, y2)
    :param rect_x: 矩形左上角 x 坐标
    :param rect_y: 矩形左上角 y 坐标
    :param rect_width: 矩形宽度
    :param rect_height: 矩形高度
    :return: 如果相交返回 True，否则返回 False
    """

    def ccw(A, B, C):
        """
        计算三点 A、B、C 的向量叉积方向。
        如果结果 > 0，则 C 在 AB 的逆时针方向；
        如果结果 < 0，则 C 在 AB 的顺时针方向；
        如果结果 == 0，则 C 在 AB 上。
        """
        return (C[1] - A[1]) * (B[0] - A[0]) - (B[1] - A[1]) * (C[0] - A[0])

    def segments_intersect(A, B, C, D):
        """
        判断线段 AB 和 CD 是否相交。
        """
        return (ccw(A, C, D) * ccw(B, C, D) <= 0 and
                ccw(A, B, C) * ccw(A, B, D) <= 0)

    # 创建矩形的四个顶点
    rect_points = [
        (rect_x, rect_y),
        (rect_x + rect_width, rect_y),
        (rect_x + rect_width, rect_y + rect_height),
        (rect_x, rect_y + rect_height)
    ]

    # 检查线段是否与矩形的任意一条边相交
    for i in range(4):
        p1 = rect_points[i]
        p2 = rect_points[(i + 1) % 4]
        if segments_intersect(line_start, line_end, p1, p2):
            return True
    return False


# 水果类定义
class Fruit:
    def __init__(self, frame_height, frame_width):
        self.frame_height = frame_height
        self.frame_width = frame_width

        # 随机选择一张水果图片
        self.fruit_image = random.choice(fruit_images)
        self.fruit_height, self.fruit_width = self.fruit_image.shape[:2]

        # 初始化位置
        self.init_position()

        # 根据初始位置调整角度和速度
        angle_range = [-np.pi * 70 / 180, np.pi * 70 / 180]  # 默认角度范围
        speed_range = [15, 30]  # 增加速度范围以延长飞行距离

        if self.side == 'bottom':  # 如果从底部抛出，调整角度范围
            angle_range = [np.pi * 45 / 180, np.pi * 135 / 180]
            speed_range = [20, 35]  # 底部抛出时速度更快

        angle = random.uniform(*angle_range)  # 随机抛射角度
        speed = random.uniform(*speed_range)  # 随机初始速度
        self.velocity_x = speed * np.cos(angle)  # 水平速度
        self.velocity_y = -speed * np.sin(angle)  # 垂直速度（向上为负）
        self.gravity = 0.5  # 重力加速度
        self.active = True
        self.cut = False  # 添加一个标志，表示水果是否已被切开
        self.alpha = 1.0  # 初始透明度为完全可见
        self.fade_speed = 0.01  # 每帧减少的透明度

    def init_position(self):
        self.side = random.choice(['left', 'right', 'bottom'])  # 水果从左右或底部抛出
        if self.side == 'left':
            self.x = -self.fruit_width  # 初始x坐标在屏幕左侧
            self.y = random.randint(0, self.frame_height - self.fruit_height)  # 随机y坐标
        elif self.side == 'right':
            self.x = self.frame_width  # 初始x坐标在屏幕右侧
            self.y = random.randint(0, self.frame_height - self.fruit_height)  # 随机y坐标
        elif self.side == 'bottom':
            self.x = random.randint(0, self.frame_width - self.fruit_width)  # 随机x坐标
            self.y = self.frame_height  # 初始y坐标在屏幕底部

    def update(self):
        if not self.active:
            return

        self.x += self.velocity_x  # 更新x坐标
        self.y += self.velocity_y  # 更新y坐标
        self.velocity_y += self.gravity  # 应用重力

        # 如果水果被切开，逐渐减少透明度
        if self.cut:
            self.alpha = max(0, self.alpha - self.fade_speed)  # 透明度逐渐减小
            if self.alpha <= 0:  # 如果透明度为0，则标记为非活跃
                self.active = False

        # 检查是否超出边界
        if (self.y > self.frame_height or
                self.x > self.frame_width or
                self.x < -self.fruit_width):
            self.active = False

    def draw(self, frame):
        if not self.active:
            return

        x1, y1 = int(self.x), int(self.y)
        x2, y2 = x1 + self.fruit_width, y1 + self.fruit_height

        # 检查是否超出边界
        if x1 < 0 or y1 < 0 or x2 > frame.shape[1] or y2 > frame.shape[0]:
            return

        # 提取背景区域
        overlay = frame[y1:y2, x1:x2]

        # 确保目标区域的尺寸为正数
        target_width = overlay.shape[1]
        target_height = overlay.shape[0]
        if target_width <= 0 or target_height <= 0:
            return

        # 提取水果图片的透明通道
        alpha_channel = self.fruit_image[:, :, 3] / 255.0
        alpha_channel = np.dstack([alpha_channel, alpha_channel, alpha_channel])  # 将透明通道扩展为3通道

        # 调整水果图片尺寸以适应目标区域
        resized_fruit = cv2.resize(self.fruit_image[:, :, :3], (target_width, target_height))
        resized_alpha = cv2.resize(alpha_channel, (target_width, target_height))

        # 结合当前透明度
        combined_alpha = resized_alpha * self.alpha

        # 使用 alpha 融合将水果图片叠加到背景上
        frame[y1:y2, x1:x2] = (overlay * (1 - combined_alpha) + resized_fruit * combined_alpha).astype(np.uint8)

    def cut_fruit(self):
        """
        将水果切开并生成两半。
        """
        if not self.active or self.cut:  # 如果水果已不活跃或已被切开，则直接返回
            return

        # 标记水果已被切开
        self.cut = True

        # 切开后的水果分为两半
        half_width = self.fruit_width // 2
        left_half = Fruit(self.frame_height, self.frame_width)
        right_half = Fruit(self.frame_height, self.frame_width)

        # 设置左半边水果的属性
        left_half.fruit_image = self.fruit_image[:, :half_width]  # 左半图片
        left_half.fruit_width = half_width
        left_half.x = self.x
        left_half.y = self.y
        left_half.velocity_x = -random.uniform(5, 10)  # 向左飞溅
        left_half.velocity_y = random.uniform(-10, -5)  # 向上飞溅
        left_half.gravity = self.gravity
        left_half.cut = True  # 确保新生成的水果片段不会再次被切开
        left_half.alpha = 1.0  # 初始透明度为完全可见

        # 设置右半边水果的属性
        right_half.fruit_image = self.fruit_image[:, half_width:]  # 右半图片
        right_half.fruit_width = half_width
        right_half.x = self.x + half_width
        right_half.y = self.y
        right_half.velocity_x = random.uniform(5, 10)  # 向右飞溅
        right_half.velocity_y = random.uniform(-10, -5)  # 向上飞溅
        right_half.gravity = self.gravity
        right_half.cut = True  # 确保新生成的水果片段不会再次被切开
        right_half.alpha = 1.0  # 初始透明度为完全可见

        # 将两半水果加入到列表中
        fruits.append(left_half)
        fruits.append(right_half)

        # 标记原水果为非活跃状态
        self.active = False


# 定义全局变量
combo_count = 0  # 当前连击次数
last_combo_time = time.time()  # 最后一次切水果的时间
combo_alpha = 1.0  # 连击文字的透明度，初始为完全可见
fade_speed = 0.05  # 每帧减少的透明度

from PIL import Image, ImageDraw, ImageFont  # 导入 PIL 库用于处理中文


def update_combo_and_display(final_frame, frame_width, frame_height):
    """
    更新连击计数并在屏幕上显示连击信息。
    :param final_frame: 最终绘制的帧
    :param frame_width: 帧宽度
    :param frame_height: 帧高度
    """
    global combo_count, last_combo_time, combo_alpha, fade_speed

    current_time = time.time()

    # 如果超过一定时间没有切水果，开始减少透明度
    if current_time - last_combo_time > 1.0:
        combo_alpha = max(0, combo_alpha - fade_speed)  # 透明度逐渐减小
    else:
        combo_alpha = 1.0  # 如果在 1 秒内有新的连击，恢复完全可见

    # 如果透明度为 0 或没有连击，直接返回
    if combo_count == 0 or combo_alpha == 0:
        return

    # 动态计算字体大小和位置偏移
    base_font_size = 88  # 基础字体大小
    font_size = base_font_size + int(combo_count * 2)  # 根据连击次数动态调整字体大小
    position_x = frame_width - 500  # 初始 X 位置
    position_y = 200 - int(combo_count * 2)  # 根据连击次数动态调整 Y 位置
    position = (position_x, position_y)

    # 设置文字颜色
    font_color = (0, 255, 0)  # 绿色文字

    # 绘制连击信息
    text = f"连击: X{combo_count}"  # 中文文本

    # 使用 PIL 绘制中文文本
    pil_image = Image.fromarray(cv2.cvtColor(final_frame, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(pil_image)

    try:
        # 加载中文字体文件
        font = ImageFont.truetype("simhei.ttf", font_size)
    except IOError:
        print("警告：未找到字体文件 simhei.ttf，请确保字体文件存在！")
        return

    # 绘制中文文本
    draw.text(position, text, font=font, fill=font_color)

    # 将 PIL 图像转换回 OpenCV 格式
    final_frame[:, :, :] = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)

    # 创建一个临时图像用于绘制文字
    overlay = final_frame.copy()

    # 使用透明度混合文字和原图像
    cv2.addWeighted(overlay, combo_alpha, final_frame, 1 - combo_alpha, 0, final_frame)
import mediapipe as mp
# 初始化MediaPipe手部检测模块
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(static_image_mode=False, max_num_hands=1, min_detection_confidence=0.5)  # 限制为1只手
mp_drawing = mp.solutions.drawing_utils

# 全局变量
blade_points = []  # 刀锋轨迹点
combo_count = 0    # 连击计数
last_combo_time = time.time()  # 上一次切水果的时间
last_spawn_time = time.time()  # 上一次生成水果的时间
fruits = []        # 水果列表


def draw_index_finger_tip(image, hand_landmarks):
    """绘制食指指尖"""
    index_finger_tip = hand_landmarks.landmark[8]  # 食指指尖
    point_pos = (int(index_finger_tip.x * image.shape[1]), int(index_finger_tip.y * image.shape[0]))
    cv2.circle(image, point_pos, 5, (0, 255, 0), -1)  # 绿色圆圈
    return point_pos


def spawn_fruits(frame_height, frame_width):
    global last_spawn_time

    """生成水果"""
    current_time = time.time()
    if current_time - last_spawn_time > 0.8:  # 每0.8秒生成一个水果
        fruits.append(Fruit(frame_height, frame_width))
        last_spawn_time = current_time


def update_fruits(final_frame):
    """更新水果状态并绘制"""
    for fruit in fruits[:]:  # 使用副本避免在迭代过程中修改原列表
        fruit.update()
        fruit.draw(final_frame)

        # 检测刀锋轨迹是否与水果相交
        if blade_points and len(blade_points) >= 2 and not fruit.cut:  # 确保水果未被切开
            line_start = blade_points[0]
            line_end = blade_points[-1]
            if line_intersects_rect(
                    line_start, line_end,
                    fruit.x, fruit.y,
                    fruit.fruit_width, fruit.fruit_height
            ):
                check_and_play_sword_sound(10, 0)
                fruit.cut_fruit()  # 切开水果

                # 更新连击逻辑
                global combo_count, last_combo_time
                current_time = time.time()
                if current_time - last_combo_time < 2.0:  # 如果在2秒内连续切水果，连击有效
                    combo_count += 1
                else:
                    combo_count = 1  # 重新开始计数
                last_combo_time = current_time

        if not fruit.active:  # 删除不再活跃的水果
            fruits.remove(fruit)


def process_hand_detection(frame):
    """处理手部检测并更新刀锋轨迹"""
    image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(image)
    image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            hand_position = draw_index_finger_tip(image, hand_landmarks)
            if hand_position:
                blade_points.append(hand_position)
                if len(blade_points) > 4:
                    blade_points.pop(0)

        # 计算刀锋轨迹长度并检查是否播放音效
        blade_length = calculate_blade_length(blade_points)
        check_and_play_sword_sound(blade_length, 1)

    return image


def main_loop(cap, frame_width, frame_height):
    """主循环"""
    while True:
        ret, frame = cap.read()
        if not ret:
            print("无法获取摄像头画面")
            break

        frame = cv2.flip(frame, 1)  # 水平翻转
        frame = cv2.resize(frame, (frame_width, frame_height))

        # 使用背景图片作为初始帧
        final_frame = frame.copy()

        # 生成水果
        spawn_fruits(frame_height, frame_width)

        # 更新水果状态
        update_fruits(final_frame)

        # 手部检测
        process_hand_detection(frame)

        # 绘制刀锋划过的效果
        draw_blade(final_frame, blade_points)

        # 更新并显示连击信息
        update_combo_and_display(final_frame, frame_width, frame_height)

        # 显示图像
        cv2.imshow('CS', final_frame)

        # 按下 'q' 键退出
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break


if __name__ == "__main__":
    # 初始化摄像头
    cap = cv2.VideoCapture(0)
    frame_width, frame_height = 1920, 1080  # 设置帧宽高

    try:
        main_loop(cap, frame_width, frame_height)
    finally:
        # 释放摄像头并关闭窗口
        cap.release()
        cv2.destroyAllWindows()