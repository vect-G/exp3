# Install Dependencies

1. install ur\_robot\_driver (Has been done in previous experiments)

```
sudo apt install ros-humble-ur
```

1. install moveit2

```
sudo apt install ros-humble-moveit*
```

1. install [pymoveit2](https://github.com/AndrejOrsula/pymoveit2) （git clone or extract from given files）

```
cd ~/exp1_ws/src
git clone https://github.com/AndrejOrsula/pymoveit2.git
# install rosdep
sudo apt install python3-rosdep
sudo rosdep init
rosdep update
sudo apt update
sudo apt dist-upgrade
# Install dependencies
rosdep install -y -r -i --rosdistro ${ROS_DISTRO} --from-paths .
# Build
colcon build 
```

1. source

```
source install/setup.bash
```

# Task1: Use MoveIt UI for motion planning

1. launch the robot

```
ros2 launch ur_robot_driver ur3.launch.py robot_ip:=192.168.56.3
```

1. launch moveit server (you need to start external control)

```
ros2 launch ur_moveit_config ur_moveit.launch.py ur_type:=ur3
```

1. drag the robot -- plan -- execute

# Task2: Use code for motion planning

1. you need to modify `examples/ex_pose_goal.py`

* change robot from `panda` to `ur`

* change the position and quat of goal pose

* change the `cartesian` param to True

1. repeat the step1 and step2 above, then launch your client code

```
ros2 run pymoveit2 ex_pose_goal.py
```

# Task3: Publish an obstacle in Rviz

1. you need to modify `examples/ex_collision_primitive.py`

* create a publisher for objects (type: Marker)

* change the position/quat\_xyzw/dimensions of the object

* define the Marker Msg and publish it

1. launch your client code

```
ros2 run pymoveit2 ex_collision_primitive.py
```

# Task4: Motion Planning with obstacles

1. you need to modify `examples/ex_pose_goal.py`, put something you have written in `examples/ex_collision_primitive.py` into it.

2. launch your client code

```
ros2 run pymoveit2 ex_pose_goal.py
```

​
