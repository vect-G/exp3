# 实验3 上课操作指南

本文档面向课堂演示、上机操作和环境部署，整理了实验 3 的目标、命令和常见问题，便于多人协作和统一执行。

---

## 1. 实验目标

本次 `exp3` 的主题为：

在 `MoveIt2` 中完成 `UR3` 机械臂的运动规划，并进一步加入障碍物，实现可见的避障动作。

按照课件要求，本次实验包含 4 个任务：

1. 任务一：使用 `MoveIt2` 的 UI 拖动机械臂并执行规划
2. 任务二：使用 Python 接口给定目标位姿并执行规划
3. 任务三：发布一个障碍物，同时用 `Marker` 在 RViz 中可视化
4. 任务四：将障碍物整合进任务二的规划流程，使机械臂明显绕开障碍物

---

## 2. 关键文件

- `exp3-planning-2026春.pdf`
  - 本周实验要求原文
- `pymoveit2-master/examples/ex_pose_goal.py`
  - 已调整为 `UR3` 版本，负责任务二和任务四
- `pymoveit2-master/examples/ex_collision_primitive.py`
  - 已补充 `Marker` 发布逻辑，负责任务三
- `pymoveit2-master/package.xml`
  - 已补充 `tf2_ros` 和 `visualization_msgs` 依赖
- `README_exp3.md`
  - 简版说明

---

## 3. 传输到 Ubuntu

建议先将整个 `exp3` 目录传到实验室 Ubuntu 主机，再在 Ubuntu 上建立 ROS 2 工作空间并编译。

### 3.1 在当前电脑上执行

如果当前电脑与 Ubuntu 主机可直接连通，可使用：

```bash
scp -r "/Users/guotong/Documents/third_spring/intelligent operation/experiment/exp3" username@ubuntu_ip:~/
```

如果通过 U 盘、网盘或其他方式传输，也建议保留完整 `exp3` 目录结构。

### 3.2 在 Ubuntu 上整理工作空间

下面假设目录已放置在 `~/exp3`。

```bash
mkdir -p ~/exp3_ws/src
cp -r ~/exp3/pymoveit2-master ~/exp3_ws/src/pymoveit2
cd ~/exp3_ws
source /opt/ros/humble/setup.bash
sudo apt update
sudo apt install -y python3-rosdep
sudo rosdep init
rosdep update
rosdep install -y -r -i --rosdistro humble --from-paths src
colcon build --packages-select pymoveit2
source install/setup.bash
```

说明：

- 如果系统已执行过 `rosdep init`，报出 `already initialized` 可直接忽略。
- 如果 `src` 中已有其他版本的 `pymoveit2`，建议先移除旧版本，避免混用。

---

## 4. 上课前检查项

正式开始实验前，建议确认以下条件：

1. 机器人与控制电脑网络连通
2. 机械臂已上电
3. 示教器已进入 `External Control`
4. Ubuntu 已执行 `source /opt/ros/humble/setup.bash`
5. Ubuntu 已执行 `source ~/exp3_ws/install/setup.bash`

---

## 5. 建议终端分工

建议课堂演示或上机时同时开启 3 个终端。

### 终端 A：机器人驱动

优先尝试课件中的写法：

```bash
source /opt/ros/humble/setup.bash
ros2 launch ur_robot_driver ur3.launch.py robot_ip:=192.168.56.3
```

如果 Ubuntu 环境中没有 `ur3.launch.py`，可改用：

```bash
source /opt/ros/humble/setup.bash
ros2 launch ur_robot_driver ur_control.launch.py ur_type:=ur3 robot_ip:=192.168.56.3
```

### 终端 B：MoveIt2

```bash
source /opt/ros/humble/setup.bash
source ~/exp3_ws/install/setup.bash
ros2 launch ur_moveit_config ur_moveit.launch.py ur_type:=ur3
```

说明：

- 该命令通常会同时打开 RViz。
- 如果机械臂未进入 `External Control`，则可能出现“可以规划但无法执行”的情况。

### 终端 C：运行实验脚本

```bash
source /opt/ros/humble/setup.bash
source ~/exp3_ws/install/setup.bash
ros2 run pymoveit2 ex_pose_goal.py
```

---

## 6. 任务一：UI 规划

任务一为纯 UI 操作，目的是先确认 `MoveIt2` 和 RViz 工作正常。

推荐操作顺序：

1. 打开终端 A 和终端 B
2. 等待 RViz 启动完成
3. 在 RViz 中找到 `MotionPlanning` 面板
4. 拖动末端交互球或调整关节滑条
5. 点击 `Plan`
6. 确认轨迹合理后点击 `Execute`

验收重点：

- 可以看到 `UR3` 模型
- 可以成功规划出轨迹
- 执行后真机能够跟随动作

---

## 7. 任务二：目标位姿规划

任务二要求给定目标位置和四元数姿态，并通过 Python 接口完成运动规划。

当前 `ex_pose_goal.py` 已调整为 `UR3` 版本，并预设了适用于本实验的目标位姿和速度参数。

### 7.1 直接运行默认版本

```bash
source /opt/ros/humble/setup.bash
source ~/exp3_ws/install/setup.bash
ros2 run pymoveit2 ex_pose_goal.py --ros-args -p cartesian:=true
```

### 7.2 自定义目标位姿

```bash
ros2 run pymoveit2 ex_pose_goal.py --ros-args \
  -p position:="[0.30, -0.18, 0.22]" \
  -p quat_xyzw:="[1.0, 0.0, 0.0, 0.0]" \
  -p cartesian:=true
```

参数说明：

- `position`：目标位置 `[x, y, z]`
- `quat_xyzw`：目标四元数 `[x, y, z, w]`
- `cartesian:=true`：任务二建议保留，以便与课件要求保持一致

---

## 8. 任务三：障碍物与 Marker 可视化

任务三要求在起点和终点之间放置障碍物，并使用 `Marker` 在 RViz 中显示。

当前 `ex_collision_primitive.py` 已包含两类功能：

1. 向 `MoveIt2` 规划场景发布障碍物
2. 向 RViz 发布 `/exp3/obstacle_marker`

### 8.1 运行命令

```bash
source /opt/ros/humble/setup.bash
source ~/exp3_ws/install/setup.bash
ros2 run pymoveit2 ex_collision_primitive.py
```

### 8.2 RViz 需要确认的内容

如果 RViz 中尚未显示 Marker，可手动添加：

1. 点击 `Add`
2. 选择 `Marker`
3. 将 topic 设置为 `/exp3/obstacle_marker`

### 8.3 手动修改障碍物尺寸或位置

```bash
ros2 run pymoveit2 ex_collision_primitive.py --ros-args \
  -p position:="[0.24, -0.10, 0.20]" \
  -p dimensions:="[0.12, 0.10, 0.24]"
```

默认情况下，脚本会优先尝试读取当前末端位置，并将障碍物放置在“当前末端位置”和“目标位置”的中间区域。

如果需要关闭自动放置，可使用：

```bash
ros2 run pymoveit2 ex_collision_primitive.py --ros-args \
  -p auto_place:=false \
  -p position:="[0.24, -0.10, 0.20]"
```

如果需要删除障碍物，可使用：

```bash
ros2 run pymoveit2 ex_collision_primitive.py --ros-args -p action:="remove"
```

---

## 9. 任务四：带障碍物的规划避障

任务四是本次实验的核心内容：

将障碍物整合进任务二的规划流程，使机械臂产生明显的绕障动作。

当前这部分逻辑已整合到 `ex_pose_goal.py` 中，只需打开 `obstacle_enabled` 参数即可。

### 9.1 直接运行避障版本

```bash
source /opt/ros/humble/setup.bash
source ~/exp3_ws/install/setup.bash
ros2 run pymoveit2 ex_pose_goal.py --ros-args -p obstacle_enabled:=true
```

### 9.2 避障动作的实现逻辑

脚本执行时会依次完成：

1. 读取当前末端位置
2. 按当前末端与目标点的中点自动放置障碍物
3. 将障碍物同时发布到规划场景和 Marker 话题
4. 调用规划器完成目标位姿规划

为便于在课堂中更明显地看到避障动作，脚本在 `obstacle_enabled:=true` 时会自动关闭直线笛卡尔规划，改为常规采样规划器。

这样设计的原因是：

- 纯笛卡尔直线规划更适合任务二
- 带障碍物时，常规规划器更容易生成明显的绕障轨迹

### 9.3 调整障碍物尺寸

```bash
ros2 run pymoveit2 ex_pose_goal.py --ros-args \
  -p obstacle_enabled:=true \
  -p obstacle_dimensions:="[0.16, 0.12, 0.28]"
```

---

## 10. 建议的课堂演示顺序

建议按以下顺序推进，稳定性较高：

1. 先演示任务一
   - 验证 `MoveIt2` 与 `UR3` 通信正常
2. 再演示任务二
   - 验证 Python 接口可驱动机械臂到达目标位姿
3. 再演示任务三
   - 验证障碍物已进入规划场景，并可在 RViz 中显示
4. 最后演示任务四
   - 验证机械臂会明显绕开障碍物

---

## 11. 常见问题

### 11.1 可以规划，但真机不动

常见原因：

- 未进入 `External Control`
- 驱动终端未正常启动
- 机械臂处于急停或保护停止状态

### 11.2 看不到 Marker

建议依次检查：

1. RViz 中是否已添加 `Marker` 显示项
2. topic 是否设置为 `/exp3/obstacle_marker`
3. `Fixed Frame` 是否与 `MoveIt` 当前使用的基坐标一致

### 11.3 任务四避障不明显

可尝试以下方式增强效果：

1. 将机器人放回更靠后的初始姿态
2. 将目标点设置得更靠前
3. 适当调大 `obstacle_dimensions`
4. 不要强制加 `cartesian:=true`

### 11.4 运行脚本时报包找不到

通常是因为尚未执行：

```bash
source /opt/ros/humble/setup.bash
source ~/exp3_ws/install/setup.bash
```

---

## 12. 演示命令速查

### 驱动

```bash
ros2 launch ur_robot_driver ur3.launch.py robot_ip:=192.168.56.3
```

如果上面不可用：

```bash
ros2 launch ur_robot_driver ur_control.launch.py ur_type:=ur3 robot_ip:=192.168.56.3
```

### MoveIt2

```bash
ros2 launch ur_moveit_config ur_moveit.launch.py ur_type:=ur3
```

### 任务二

```bash
ros2 run pymoveit2 ex_pose_goal.py --ros-args -p cartesian:=true
```

### 任务三

```bash
ros2 run pymoveit2 ex_collision_primitive.py
```

### 任务四

```bash
ros2 run pymoveit2 ex_pose_goal.py --ros-args -p obstacle_enabled:=true
```

---

## 13. 最终提醒

课堂执行时，建议始终遵循以下顺序：

先启动驱动，再启动 `MoveIt2`，最后运行脚本。

其中：

- 任务二重点关注“能否到达目标位姿”
- 任务四重点关注“是否出现明显的避障动作”
