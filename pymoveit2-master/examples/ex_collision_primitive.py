#!/usr/bin/env python3
"""
UR3 experiment 3 helper for publishing a collision primitive and its RViz Marker.

Examples:
- ros2 run pymoveit2 ex_collision_primitive.py
- ros2 run pymoveit2 ex_collision_primitive.py --ros-args -p auto_place:=false -p position:="[0.24, -0.10, 0.20]"
- ros2 run pymoveit2 ex_collision_primitive.py --ros-args -p action:="remove"
"""

import time
from threading import Thread

import numpy as np
import rclpy
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.duration import Duration
from rclpy.node import Node
from rclpy.qos import (
    QoSDurabilityPolicy,
    QoSHistoryPolicy,
    QoSProfile,
    QoSReliabilityPolicy,
)
from rclpy.time import Time
from tf2_ros import TransformException
from tf2_ros.buffer import Buffer
from tf2_ros.transform_listener import TransformListener
from visualization_msgs.msg import Marker

from pymoveit2 import MoveIt2
from pymoveit2.robots import ur as robot


MARKER_TOPIC = "/exp3/obstacle_marker"
DEFAULT_GOAL_POSITION = [0.30, -0.18, 0.22]
DEFAULT_OBJECT_POSITION = [0.24, -0.10, 0.20]
DEFAULT_OBJECT_QUAT = [0.0, 0.0, 0.0, 1.0]
DEFAULT_BOX_DIMENSIONS = [0.12, 0.10, 0.24]
DEFAULT_MARKER_RGBA = [1.0, 0.45, 0.10, 0.75]


def marker_qos() -> QoSProfile:
    return QoSProfile(
        history=QoSHistoryPolicy.KEEP_LAST,
        depth=1,
        reliability=QoSReliabilityPolicy.RELIABLE,
        durability=QoSDurabilityPolicy.TRANSIENT_LOCAL,
    )


def array_param(node: Node, name: str):
    return list(node.get_parameter(name).get_parameter_value().double_array_value)


def lookup_current_tool_position(node: Node, tf_buffer: Buffer):
    try:
        transform = tf_buffer.lookup_transform(
            robot.base_link_name(),
            robot.end_effector_name(),
            Time(),
            timeout=Duration(seconds=1.0),
        )
    except TransformException as exc:
        node.get_logger().warn(
            f"Cannot lookup current tool pose for auto obstacle placement: {exc}"
        )
        return None

    translation = transform.transform.translation
    return np.array([translation.x, translation.y, translation.z], dtype=float)


def resolve_obstacle_position(
    node: Node,
    tf_buffer: Buffer,
    auto_place: bool,
    goal_position,
    fallback_position,
    offset,
):
    fallback = np.array(fallback_position, dtype=float)
    if not auto_place:
        return fallback.tolist()

    current_tool_position = lookup_current_tool_position(node, tf_buffer)
    if current_tool_position is None:
        return fallback.tolist()

    goal = np.array(goal_position, dtype=float)
    offset = np.array(offset, dtype=float)
    obstacle = 0.5 * (current_tool_position + goal) + offset
    obstacle[2] = max(obstacle[2], 0.08)
    return obstacle.tolist()


def build_marker(object_id, shape, position, quat_xyzw, dimensions, rgba):
    marker = Marker()
    marker.header.frame_id = robot.base_link_name()
    marker.ns = "exp3_obstacle"
    marker.id = 0
    marker.lifetime = Duration(seconds=0.0).to_msg()
    marker.action = Marker.ADD
    marker.text = object_id

    marker.pose.position.x = float(position[0])
    marker.pose.position.y = float(position[1])
    marker.pose.position.z = float(position[2])
    marker.pose.orientation.x = float(quat_xyzw[0])
    marker.pose.orientation.y = float(quat_xyzw[1])
    marker.pose.orientation.z = float(quat_xyzw[2])
    marker.pose.orientation.w = float(quat_xyzw[3])

    marker.color.r = float(rgba[0])
    marker.color.g = float(rgba[1])
    marker.color.b = float(rgba[2])
    marker.color.a = float(rgba[3])

    if shape == "box":
        if len(dimensions) != 3:
            raise ValueError("Box dimensions must be [x, y, z].")
        marker.type = Marker.CUBE
        marker.scale.x = float(dimensions[0])
        marker.scale.y = float(dimensions[1])
        marker.scale.z = float(dimensions[2])
    elif shape == "sphere":
        if len(dimensions) != 1:
            raise ValueError("Sphere dimensions must be [radius].")
        diameter = 2.0 * float(dimensions[0])
        marker.type = Marker.SPHERE
        marker.scale.x = diameter
        marker.scale.y = diameter
        marker.scale.z = diameter
    elif shape in ("cylinder", "cone"):
        if len(dimensions) != 2:
            raise ValueError("Cylinder and cone dimensions must be [height, radius].")
        diameter = 2.0 * float(dimensions[1])
        marker.type = Marker.CYLINDER
        marker.scale.x = diameter
        marker.scale.y = diameter
        marker.scale.z = float(dimensions[0])
    else:
        raise ValueError(f"Unknown shape '{shape}'")

    return marker


def build_delete_marker():
    marker = Marker()
    marker.header.frame_id = robot.base_link_name()
    marker.ns = "exp3_obstacle"
    marker.id = 0
    marker.action = Marker.DELETE
    return marker


def publish_marker_multiple_times(node: Node, marker_pub, marker: Marker, repeats=3):
    for _ in range(repeats):
        marker.header.stamp = node.get_clock().now().to_msg()
        marker_pub.publish(marker)
        time.sleep(0.15)


def main():
    rclpy.init()

    node = Node("ex_collision_primitive")

    node.declare_parameter("shape", "box")
    node.declare_parameter("action", "add")
    node.declare_parameter("object_id", "exp3_obstacle")
    node.declare_parameter("goal_position", DEFAULT_GOAL_POSITION)
    node.declare_parameter("auto_place", True)
    node.declare_parameter("position", DEFAULT_OBJECT_POSITION)
    node.declare_parameter("offset", [0.0, 0.0, 0.0])
    node.declare_parameter("quat_xyzw", DEFAULT_OBJECT_QUAT)
    node.declare_parameter("dimensions", DEFAULT_BOX_DIMENSIONS)
    node.declare_parameter("marker_rgba", DEFAULT_MARKER_RGBA)

    callback_group = ReentrantCallbackGroup()

    moveit2 = MoveIt2(
        node=node,
        joint_names=robot.joint_names(),
        base_link_name=robot.base_link_name(),
        end_effector_name=robot.end_effector_name(),
        group_name=robot.MOVE_GROUP_ARM,
        callback_group=callback_group,
    )
    tf_buffer = Buffer()
    tf_listener = TransformListener(tf_buffer, node)
    marker_pub = node.create_publisher(Marker, MARKER_TOPIC, marker_qos())

    executor = rclpy.executors.MultiThreadedExecutor(2)
    executor.add_node(node)
    executor_thread = Thread(target=executor.spin, daemon=True)
    executor_thread.start()
    time.sleep(1.0)

    shape = node.get_parameter("shape").get_parameter_value().string_value
    action = node.get_parameter("action").get_parameter_value().string_value
    object_id = node.get_parameter("object_id").get_parameter_value().string_value
    auto_place = node.get_parameter("auto_place").get_parameter_value().bool_value
    goal_position = array_param(node, "goal_position")
    position = array_param(node, "position")
    offset = array_param(node, "offset")
    quat_xyzw = array_param(node, "quat_xyzw")
    dimensions = array_param(node, "dimensions")
    marker_rgba = array_param(node, "marker_rgba")

    if action in ("add", "move"):
        position = resolve_obstacle_position(
            node=node,
            tf_buffer=tf_buffer,
            auto_place=auto_place,
            goal_position=goal_position,
            fallback_position=position,
            offset=offset,
        )

    if action == "add":
        node.get_logger().info(
            f"Adding obstacle '{object_id}' at {position} with shape={shape}, dimensions={dimensions}"
        )
        moveit2.remove_collision_object(id=object_id)
        time.sleep(0.2)

        if shape == "box":
            moveit2.add_collision_box(
                id=object_id,
                position=position,
                quat_xyzw=quat_xyzw,
                size=dimensions,
            )
        elif shape == "sphere":
            moveit2.add_collision_sphere(
                id=object_id,
                position=position,
                radius=dimensions[0],
            )
        elif shape == "cylinder":
            moveit2.add_collision_cylinder(
                id=object_id,
                position=position,
                quat_xyzw=quat_xyzw,
                height=dimensions[0],
                radius=dimensions[1],
            )
        elif shape == "cone":
            moveit2.add_collision_cone(
                id=object_id,
                position=position,
                quat_xyzw=quat_xyzw,
                height=dimensions[0],
                radius=dimensions[1],
            )
        else:
            raise ValueError(f"Unknown shape '{shape}'")

        publish_marker_multiple_times(
            node,
            marker_pub,
            build_marker(object_id, shape, position, quat_xyzw, dimensions, marker_rgba),
        )
    elif action == "remove":
        node.get_logger().info(f"Removing obstacle '{object_id}'")
        moveit2.remove_collision_object(id=object_id)
        publish_marker_multiple_times(node, marker_pub, build_delete_marker())
    elif action == "move":
        node.get_logger().info(f"Moving obstacle '{object_id}' to {position}")
        moveit2.move_collision(id=object_id, position=position, quat_xyzw=quat_xyzw)
        publish_marker_multiple_times(
            node,
            marker_pub,
            build_marker(object_id, shape, position, quat_xyzw, dimensions, marker_rgba),
        )
    else:
        raise ValueError(
            f"Unknown action '{action}'. Valid values are 'add', 'remove', 'move'."
        )

    time.sleep(0.5)
    del tf_listener
    rclpy.shutdown()
    executor_thread.join()
    exit(0)


if __name__ == "__main__":
    main()
