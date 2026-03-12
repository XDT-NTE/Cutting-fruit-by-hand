import cv2
import numpy as np
import random
import time
import os
from PIL import Image
import simpleaudio as sa  # 导入 simpleaudio 库用于播放音效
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
import numpy as np

# 粒子系统数据结构
particles = []


def update_particles(frame):
    """
    更新粒子状态并绘制粒子效果。
    """
    global particles
    new_particles = []
    for particle in particles:
        # 获取粒子属性
        x, y, color, size, alpha = particle

        # 绘制粒子
        if alpha > 0:  # 如果粒子透明度大于0，则绘制
            cv2.circle(frame, (x, y), size, color, -1)

        # 更新粒子透明度和大小（逐渐消失）
        alpha -= 0.05  # 每次减少透明度
        size -= 0.1  # 每次减少粒子大小
        if alpha > 0 and size > 0:  # 如果粒子仍然可见，则保留
            new_particles.append((x, y, color, int(size), alpha))
    # 更新粒子列表
    particles = new_particles


def draw_blade(frame, points):
    """
    在绘制刀锋的同时添加粒子效果。
    """
    if len(points) < 2:
        return

    # 使用颜色渐变和模糊效果模拟火焰拖尾
    for i in range(1, len(points)):
        alpha = (len(points) - i) / len(points)  # 计算透明度因子
        color = (int(255 * (1 - alpha)), int(200 * alpha), int(50 * alpha))  # 火焰颜色渐变
        thickness = int(10 * alpha) + 2  # 刀锋宽度随距离逐渐减小

        # 绘制线段
        cv2.line(frame, points[i - 1], points[i], color, thickness)

        # 添加粒子效果
        if random.random() < 0.5:  # 随机决定是否生成粒子
            # 在当前点附近生成粒子
            offset_x = random.randint(-10, 10)
            offset_y = random.randint(-10, 10)
            particle_color = tuple(map(int, color))  # 粒子继承刀锋的颜色
            particle_size = random.randint(3, 8)  # 随机粒子大小
            particle_alpha = 1.0  # 粒子初始透明度
            particles.append(
                (points[i][0] + offset_x, points[i][1] + offset_y, particle_color, particle_size, particle_alpha))

    # 添加模糊效果以模拟火焰的柔和感
    overlay = frame.copy()
    cv2.GaussianBlur(overlay, (15, 15), 0, dst=overlay)
    cv2.addWeighted(overlay, 0.5, frame, 0.5, 0, frame)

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

max_fruit_size = 100  # 设置最大水果尺寸（宽高不超过100像素）

for path in fruit_paths:
    if os.path.exists(path):
        img = load_image_with_pil(path)
        if img is not None:
            height, width = img.shape[:2]
            scale = max_fruit_size / max(height, width)
            new_height = int(height * scale)
            new_width = int(width * scale)
            resized_img = cv2.resize(img, (new_width, new_height), interpolation=cv2.INTER_AREA)
            fruit_images.append(resized_img)

if not fruit_images:
    print("Error: No valid fruit images found. Please check the file paths and integrity.")
    exit()

# 用于存储刀锋划过的点
blade_points = []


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
        if x1 < 0 or y1 < 0 or x2 > self.frame_width or y2 > self.frame_height:
            return

        # 提取水果图片的透明通道
        alpha = self.fruit_image[:, :, 3] / 255.0
        alpha = np.dstack([alpha, alpha, alpha])  # 将透明通道扩展为3通道

        # 提取背景区域
        overlay = frame[y1:y2, x1:x2]

        # 使用 alpha 融合将水果图片叠加到背景上
        frame[y1:y2, x1:x2] = (overlay * (1 - alpha) + self.fruit_image[:, :, :3] * alpha).astype(np.uint8)


# 全局变量
frame_height, frame_width = 1080, 1920  # 设置窗口分辨率为 1920x1080
fruits = []
last_spawn_time = time.time()

# 加载背景图片
background_path = 'img/background.jpg'  # 替换为你的背景图片路径
background = load_background_image(background_path)
if background is None:
    print("Using black background instead.")
    background = np.zeros((frame_height, frame_width, 3), dtype=np.uint8)  # 如果加载失败，使用黑色背景

# 加载挥刀音效
sword_sound_path = 'music/dao2.wav'  # 替换为你的音效文件路径
sword_sound_wave_obj = None
if os.path.exists(sword_sound_path):
    sword_sound_wave_obj = sa.WaveObject.from_wave_file(sword_sound_path)
else:
    print("Warning: Sword sound file not found.")

# 上一次挥刀时间
last_sword_time = time.time()
current_sword_playback = None  # 存储当前挥刀音效的 Playback 对象

# 定义刀锋轨迹长度的最小阈值
MIN_BLADE_LENGTH = 500  # 刀锋轨迹长度必须大于这个值才会触发音效


# 定义一个函数用于异步播放音效
def play_sword_sound():
    global sword_sound_path
    if os.path.exists(sword_sound_path):
        try:
            # 加载音效文件
            sound = pygame.mixer.Sound(sword_sound_path)
            # 异步播放音效
            sound.play()
        except Exception as e:
            print(f"Error playing sound: {e}")


# 在主循环中调用此函数以检查是否需要播放音效
def check_and_play_sword_sound(blade_length):
    global last_sword_time
    current_time = time.time()
    if blade_length > MIN_BLADE_LENGTH and current_time - last_sword_time > 0.5:
        # 创建一个新的线程来播放音效
        sound_thread = threading.Thread(target=play_sword_sound, daemon=True)
        sound_thread.start()
        last_sword_time = current_time


# 播放背景音乐
music_file = "music/start.wav"  # 替换为你的背景音乐文件路径
play_background_music(music_file)


# 手部检测优化函数
def detect_hand(frame):
    """
    检测手部区域并返回最大轮廓的中心点。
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

    # 如果找到最大轮廓，计算其中心点
    if max_contour is not None:
        moments = cv2.moments(max_contour)
        if moments['m00'] != 0:
            cx = int(moments['m10'] / moments['m00']) * 2  # 恢复原始分辨率
            cy = int(moments['m01'] / moments['m00']) * 2  # 恢复原始分辨率
            return cx, cy
    return None


# 主循环
while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)  # 水平翻转
    frame = cv2.resize(frame, (frame_width, frame_height))

    # 使用背景图片作为初始帧
    final_frame = background.copy()

    # 更新水果状态
    current_time = time.time()
    if current_time - last_spawn_time > 0.5:  # 每0.5秒生成一个水果
        fruits.append(Fruit(frame_height, frame_width))
        last_spawn_time = current_time

    # 绘制水果
    for fruit in fruits[:]:  # 使用副本避免在迭代过程中修改原列表
        fruit.update()
        fruit.draw(final_frame)
        if not fruit.active:  # 删除不再活跃的水果
            fruits.remove(fruit)

    # 手部检测
    hand_position = detect_hand(frame)
    if hand_position:
        blade_points.append(hand_position)
        if len(blade_points) > 10:
            blade_points.pop(0)

        # 计算刀锋轨迹长度并检查是否播放音效
        blade_length = calculate_blade_length(blade_points)
        check_and_play_sword_sound(blade_length)

    # 绘制刀锋划过的效果
    draw_blade(final_frame, blade_points)

    # 显示图像
    cv2.imshow('CS', final_frame)

    # 按下 'q' 键退出
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break
# 释放摄像头并关闭窗口
cap.release()
cv2.destroyAllWindows()
