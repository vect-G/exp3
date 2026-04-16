# 实验3 上课操作指南

这份文档是给你上课和上机时直接照着走的版本，尽量写成“少想一步、少踩一个坑”。

---

## 1. 这次实验到底要完成什么

本次 `exp3` 的主题是：

让 `UR3` 机械臂在 `MoveIt2` 中完成运动规划，并进一步加入障碍物，实现可见的避障动作。

按照老师 PDF，本次实验有 4 个任务：

1. 任务一：用 MoveIt2 的 UI 拖动机械臂并执行规划
2. 任务二：用 Python 接口给定目标位姿并执行规划
3. 任务三：发布一个障碍物，同时用 `Marker` 在 RViz 中可视化
4. 任务四：把障碍物整合进任务二的代码，让机械臂明显绕开障碍物

---

## 2. 你现在手里有哪些关键文件

- `exp3-planning-2026春.pdf`
  - 老师这周的实验要求
- `pymoveit2-master/examples/ex_pose_goal.py`
  - 我已经改成了 `UR3` 版本，负责任务二和任务四
- `pymoveit2-master/examples/ex_collision_primitive.py`
  - 我已经补上了 `Marker` 发布，负责任务三
- `pymoveit2-master/package.xml`
  - 已补 `tf2_ros` 和 `visualization_msgs` 依赖
- `README_exp3.md`
  - 简版说明

---

## 3. 先把代码发到 Ubuntu

最省事的方法是直接把整个 `exp3` 目录传过去。

### 3.1 在你现在这台机器上

如果你和 Ubuntu 能互相连通，可以直接：

```bash
scp -r "/Users/guotong/Documents/third_spring/intelligent operation/experiment/exp3" username@ubuntu_ip:~/
```

如果你更习惯 U 盘或网盘，也可以手动拷贝整个 `exp3` 目录。

### 3.2 在 Ubuntu 上整理工作空间

下面假设你把目录放到了 `~/exp3`。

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

如果你的机器以前已经做过 `rosdep init`，那一行报“already initialized”可以直接忽略。

如果你之前已经在 `src` 里放过别的 `pymoveit2`，建议先删掉旧版本，避免混用。

---

## 4. 上课前的最小检查

正式做实验前，先确认下面几件事：

1. 机器人和电脑网络能通
2. 机械臂已经上电
3. 示教器里可以进入 `External Control`
4. Ubuntu 里已经 `source /opt/ros/humble/setup.bash`
5. Ubuntu 里已经 `source ~/exp3_ws/install/setup.bash`

---

## 5. 建议你上课时开 3 个终端

### 终端 A：机器人驱动

先试老师原始写法：

```bash
source /opt/ros/humble/setup.bash
ros2 launch ur_robot_driver ur3.launch.py robot_ip:=192.168.56.3
```

如果你的 Ubuntu 里没有 `ur3.launch.py`，那就用实验2更常见的写法：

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

注意：

- 这一步通常会把 RViz 一起打开
- 如果机械臂没有进入 `External Control`，后面规划能出但执行可能不动

### 终端 C：运行实验脚本

```bash
source /opt/ros/humble/setup.bash
source ~/exp3_ws/install/setup.bash
ros2 run pymoveit2 ex_pose_goal.py
```

---

## 6. 任务一怎么做

任务一是纯 UI 操作，目标是先确认 MoveIt2 正常。

操作顺序：

1. 打开终端 A 和终端 B
2. 等 RViz 出来
3. 在 RViz 中找到 MotionPlanning 面板
4. 拖动末端交互球或者关节滑条
5. 点击 `Plan`
6. 确认轨迹正常后点击 `Execute`

验收重点：

- 能看到 UR3 模型
- 能成功规划出轨迹
- 执行后真机确实跟着动

---

## 7. 任务二怎么做

任务二对应的是：

给定目标位置和四元数姿态，用 Python 接口做运动规划。

我已经把 `ex_pose_goal.py` 改成了 `UR3` 版本，默认目标位姿和速度参数都已经准备好了。

### 7.1 直接跑默认版本

```bash
source /opt/ros/humble/setup.bash
source ~/exp3_ws/install/setup.bash
ros2 run pymoveit2 ex_pose_goal.py --ros-args -p cartesian:=true
```

### 7.2 想自己换目标位姿

```bash
ros2 run pymoveit2 ex_pose_goal.py --ros-args \
  -p position:="[0.30, -0.18, 0.22]" \
  -p quat_xyzw:="[1.0, 0.0, 0.0, 0.0]" \
  -p cartesian:=true
```

说明：

- `position` 是目标位置 `[x, y, z]`
- `quat_xyzw` 是目标四元数 `[x, y, z, w]`
- 任务二默认建议保留 `cartesian:=true`，这样和老师要求一致

---

## 8. 任务三怎么做

任务三要求：

在起点和终点之间放一个障碍物，并发布 `Marker` 让 RViz 能看见。

我已经把 `ex_collision_primitive.py` 改好了，它现在会做两件事：

1. 向 MoveIt2 的规划场景发布障碍物
2. 向 RViz 额外发布 `/exp3/obstacle_marker`

### 8.1 运行命令

```bash
source /opt/ros/humble/setup.bash
source ~/exp3_ws/install/setup.bash
ros2 run pymoveit2 ex_collision_primitive.py
```

### 8.2 RViz 里要做的事

如果 RViz 里还没看到 Marker，就手动添加一个显示项：

1. `Add`
2. 选择 `Marker`
3. 把 topic 设成 `/exp3/obstacle_marker`

### 8.3 如果想手动改障碍物尺寸或位置

```bash
ros2 run pymoveit2 ex_collision_primitive.py --ros-args \
  -p position:="[0.24, -0.10, 0.20]" \
  -p dimensions:="[0.12, 0.10, 0.24]"
```

默认情况下，脚本会优先尝试自动读取当前末端位置，并把障碍物放到“当前末端位置”和“目标位置”的中间。

如果你不想自动放置，可以关掉：

```bash
ros2 run pymoveit2 ex_collision_primitive.py --ros-args \
  -p auto_place:=false \
  -p position:="[0.24, -0.10, 0.20]"
```

如果要删除障碍物：

```bash
ros2 run pymoveit2 ex_collision_primitive.py --ros-args -p action:="remove"
```

---

## 9. 任务四怎么做

任务四是本次实验最重要的一步：

把障碍物整合到任务二的规划里，让机械臂出现明显绕障动作。

我已经把这部分逻辑并进 `ex_pose_goal.py` 了，所以你只要打开 `obstacle_enabled` 即可。

### 9.1 直接跑避障版本

```bash
source /opt/ros/humble/setup.bash
source ~/exp3_ws/install/setup.bash
ros2 run pymoveit2 ex_pose_goal.py --ros-args -p obstacle_enabled:=true
```

### 9.2 这一步为什么能看到绕障

脚本会先：

1. 读取当前末端位置
2. 按当前末端和目标点的中点自动放一个障碍物
3. 把障碍物同时发布到规划场景和 Marker 话题
4. 再调用规划器去做目标位姿规划

为了让“绕开障碍”更明显，脚本在 `obstacle_enabled:=true` 时会自动不用直线笛卡尔规划，而改用常规采样规划器。

这是故意设计的：

- 纯笛卡尔直线规划更适合任务二
- 带障碍物时，常规规划器更容易绕开障碍并明显展示避障动作

### 9.3 如果你想把障碍改大一点

```bash
ros2 run pymoveit2 ex_pose_goal.py --ros-args \
  -p obstacle_enabled:=true \
  -p obstacle_dimensions:="[0.16, 0.12, 0.28]"
```

---

## 10. 我建议你课堂演示的顺序

按这个顺序最稳：

1. 先演示任务一
   - 证明 MoveIt2 和 UR3 通了
2. 再演示任务二
   - 证明 Python 接口能控制机械臂到目标位姿
3. 再演示任务三
   - 证明障碍物不仅进了规划场景，还能在 RViz 被看见
4. 最后演示任务四
   - 证明机械臂不是直冲过去，而是会绕开障碍

---

## 11. 上课时最容易卡住的地方

### 11.1 MoveIt 能规划，但真机不动

常见原因：

- 没进 `External Control`
- 驱动终端没正常启动
- 控制程序被急停或保护停止挡住了

### 11.2 看不到 Marker

先检查：

1. RViz 里有没有添加 `Marker` 显示
2. topic 是否设成 `/exp3/obstacle_marker`
3. Fixed Frame 是否和 MoveIt 当前使用的基坐标一致

### 11.3 任务四没有明显避障

可以这样处理：

1. 先让机器人回到一个更靠后的初始姿态
2. 把目标点放得更靠前一点
3. 把 `obstacle_dimensions` 调大一点
4. 不要强行加 `cartesian:=true`

### 11.4 运行脚本报找不到包

通常就是忘了：

```bash
source /opt/ros/humble/setup.bash
source ~/exp3_ws/install/setup.bash
```

---

## 12. 给你一个最省心的演示命令清单

### 驱动

```bash
ros2 launch ur_robot_driver ur3.launch.py robot_ip:=192.168.56.3
```

如果上面不行：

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

## 13. 最后一句

如果你上课前只来得及记一件事，就记这个顺序：

先开驱动，再开 MoveIt，再跑脚本；任务二看“能不能到目标位姿”，任务四看“是不是绕开了障碍物”。
