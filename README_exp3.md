# exp3 MoveIt2 规划避障

这个目录已经整理成可以直接给 `UR3 + MoveIt2` 上课使用的版本，重点是把 `pymoveit2` 里的两个示例脚本改成了本次实验需要的样子：

- `pymoveit2-master/examples/ex_pose_goal.py`
  - 任务二：给定目标位姿完成规划
  - 任务四：打开障碍物后完成避障规划
- `pymoveit2-master/examples/ex_collision_primitive.py`
  - 任务三：发布障碍物到规划场景，并额外发布 `Marker` 做可视化
- `GUIDE.md`
  - 中文上课操作说明

## 默认设计

- 机械臂模型已经从 `panda` 切到 `ur`
- 默认目标位姿换成了适合 `UR3` 的参数
- 障碍物 ID 统一为 `exp3_obstacle`
- Marker 话题统一为 `/exp3/obstacle_marker`
- 开启障碍物时，脚本会尝试根据“当前末端位置”和“目标位置”的中点自动放置障碍物

## 典型命令

先启动机器人驱动和 MoveIt2，然后再执行下面命令。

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

说明：

- 任务二默认保留了笛卡尔规划入口，方便和老师 PPT 对齐。
- 任务四在打开障碍物时，会自动切换到常规规划器而不是直线笛卡尔规划，这样更容易明显看到避障动作。

## Ubuntu 使用

建议直接把整个 `exp3` 目录拷到 Ubuntu，然后按 `GUIDE.md` 里的步骤把 `pymoveit2-master` 放进 ROS2 工作空间并重新 `colcon build`。
