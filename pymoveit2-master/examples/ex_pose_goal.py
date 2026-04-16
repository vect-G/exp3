#!/usr/bin/env python3
"""
UR3 experiment 3 helper for pose planning and obstacle-avoidance planning.

Examples:
- ros2 run pymoveit2 ex_pose_goal.py --ros-args -p cartesian:=true
- ros2 run pymoveit2 ex_pose_goal.py --ros-args -p obstacle_enabled:=true
- ros2 run pymoveit2 ex_pose_goal.py --ros-args -p position:="[0.30, -0.18, 0.22]" -p quat_xyzw:="[1.0, 0.0, 0.0, 0.0]"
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

from pymoveit2 import MoveIt2, MoveIt2State
from pymoveit2.robots import ur as robot


MARKER_TOPIC = "/exp3/obstacle_marker"
DEFAULT_GOAL_POSITION = [0.30, -0.18, 0.22]
DEFAULT_GOAL_QUAT = [1.0, 0.0, 0.0, 0.0]
DEFAULT_OBSTACLE_POSITION = [0.24, -0.10, 0.20]
DEFAULT_OBSTACLE_QUAT = [0.0, 0.0, 0.0, 1.0]
DEFAULT_OBSTACLE_DIMENSIONS = [0.12, 0.10, 0.24]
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


def build_marker(shape, position, quat_xyzw, dimensions, rgba):
    marker = Marker()
    marker.header.frame_id = robot.base_link_name()
    marker.ns = "exp3_obstacle"
    marker.id = 0
    marker.lifetime = Duration(seconds=0.0).to_msg()
    marker.action = Marker.ADD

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
        raise ValueError(f"Unknown obstacle shape '{shape}'")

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


def add_or_refresh_obstacle(
    node: Node,
    moveit2: MoveIt2,
    tf_buffer: Buffer,
    marker_pub,
    object_id,
    shape,
    goal_position,
    auto_place,
    fallback_position,
    obstacle_quat_xyzw,
    obstacle_dimensions,
    obstacle_offset,
    marker_rgba,
):
    obstacle_position = resolve_obstacle_position(
        node=node,
        tf_buffer=tf_buffer,
        auto_place=auto_place,
        goal_position=goal_position,
        fallback_position=fallback_position,
        offset=obstacle_offset,
    )

    moveit2.remove_collision_object(id=object_id)
    publish_marker_multiple_times(node, marker_pub, build_delete_marker(), repeats=1)
    time.sleep(0.2)

    if shape == "box":
        moveit2.add_collision_box(
            id=object_id,
            position=obstacle_position,
            quat_xyzw=obstacle_quat_xyzw,
            size=obstacle_dimensions,
        )
    elif shape == "sphere":
        moveit2.add_collision_sphere(
            id=object_id,
            position=obstacle_position,
            radius=obstacle_dimensions[0],
        )
    elif shape == "cylinder":
        moveit2.add_collision_cylinder(
            id=object_id,
            position=obstacle_position,
            quat_xyzw=obstacle_quat_xyzw,
            height=obstacle_dimensions[0],
            radius=obstacle_dimensions[1],
        )
    elif shape == "cone":
        moveit2.add_collision_cone(
            id=object_id,
            position=obstacle_position,
            quat_xyzw=obstacle_quat_xyzw,
            height=obstacle_dimensions[0],
            radius=obstacle_dimensions[1],
        )
    else:
        raise ValueError(f"Unknown obstacle shape '{shape}'")

    publish_marker_multiple_times(
        node,
        marker_pub,
        build_marker(
            shape=shape,
            position=obstacle_position,
            quat_xyzw=obstacle_quat_xyzw,
            dimensions=obstacle_dimensions,
            rgba=marker_rgba,
        ),
    )
    time.sleep(0.5)

    return obstacle_position


def main():
    rclpy.init()

    node = Node("ex_pose_goal")

    node.declare_parameter("position", DEFAULT_GOAL_POSITION)
    node.declare_parameter("quat_xyzw", DEFAULT_GOAL_QUAT)
    node.declare_parameter("synchronous", True)
    node.declare_parameter("cancel_after_secs", 0.0)
    node.declare_parameter("planner_id", "RRTConnectkConfigDefault")
    node.declare_parameter("cartesian", True)
    node.declare_parameter("cartesian_max_step", 0.0025)
    node.declare_parameter("cartesian_fraction_threshold", 0.0)
    node.declare_parameter("cartesian_jump_threshold", 0.0)
    node.declare_parameter("cartesian_avoid_collisions", True)
    node.declare_parameter("obstacle_enabled", False)
    node.declare_parameter("cleanup_known_obstacle", True)
    node.declare_parameter("obstacle_shape", "box")
    node.declare_parameter("obstacle_id", "exp3_obstacle")
    node.declare_parameter("obstacle_auto_place", True)
    node.declare_parameter("obstacle_position", DEFAULT_OBSTACLE_POSITION)
    node.declare_parameter("obstacle_offset", [0.0, 0.0, 0.0])
    node.declare_parameter("obstacle_quat_xyzw", DEFAULT_OBSTACLE_QUAT)
    node.declare_parameter("obstacle_dimensions", DEFAULT_OBSTACLE_DIMENSIONS)
    node.declare_parameter("obstacle_marker_rgba", DEFAULT_MARKER_RGBA)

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

    moveit2.planner_id = (
        node.get_parameter("planner_id").get_parameter_value().string_value
    )

    executor = rclpy.executors.MultiThreadedExecutor(2)
    executor.add_node(node)
    executor_thread = Thread(target=executor.spin, daemon=True)
    executor_thread.start()
    time.sleep(1.0)

    moveit2.max_velocity = 0.35
    moveit2.max_acceleration = 0.35

    position = array_param(node, "position")
    quat_xyzw = array_param(node, "quat_xyzw")
    synchronous = node.get_parameter("synchronous").get_parameter_value().bool_value
    cancel_after_secs = (
        node.get_parameter("cancel_after_secs").get_parameter_value().double_value
    )
    cartesian = node.get_parameter("cartesian").get_parameter_value().bool_value
    cartesian_max_step = (
        node.get_parameter("cartesian_max_step").get_parameter_value().double_value
    )
    cartesian_fraction_threshold = (
        node.get_parameter("cartesian_fraction_threshold")
        .get_parameter_value()
        .double_value
    )
    cartesian_jump_threshold = (
        node.get_parameter("cartesian_jump_threshold")
        .get_parameter_value()
        .double_value
    )
    cartesian_avoid_collisions = (
        node.get_parameter("cartesian_avoid_collisions")
        .get_parameter_value()
        .bool_value
    )
    obstacle_enabled = (
        node.get_parameter("obstacle_enabled").get_parameter_value().bool_value
    )
    cleanup_known_obstacle = (
        node.get_parameter("cleanup_known_obstacle")
        .get_parameter_value()
        .bool_value
    )
    obstacle_shape = (
        node.get_parameter("obstacle_shape").get_parameter_value().string_value
    )
    obstacle_id = node.get_parameter("obstacle_id").get_parameter_value().string_value
    obstacle_auto_place = (
        node.get_parameter("obstacle_auto_place").get_parameter_value().bool_value
    )
    obstacle_position = array_param(node, "obstacle_position")
    obstacle_offset = array_param(node, "obstacle_offset")
    obstacle_quat_xyzw = array_param(node, "obstacle_quat_xyzw")
    obstacle_dimensions = array_param(node, "obstacle_dimensions")
    obstacle_marker_rgba = array_param(node, "obstacle_marker_rgba")

    moveit2.cartesian_avoid_collisions = cartesian_avoid_collisions
    moveit2.cartesian_jump_threshold = cartesian_jump_threshold

    if cleanup_known_obstacle:
        moveit2.remove_collision_object(id=obstacle_id)
        publish_marker_multiple_times(node, marker_pub, build_delete_marker(), repeats=1)
        time.sleep(0.2)

    effective_cartesian = cartesian
    if obstacle_enabled:
        obstacle_position = add_or_refresh_obstacle(
            node=node,
            moveit2=moveit2,
            tf_buffer=tf_buffer,
            marker_pub=marker_pub,
            object_id=obstacle_id,
            shape=obstacle_shape,
            goal_position=position,
            auto_place=obstacle_auto_place,
            fallback_position=obstacle_position,
            obstacle_quat_xyzw=obstacle_quat_xyzw,
            obstacle_dimensions=obstacle_dimensions,
            obstacle_offset=obstacle_offset,
            marker_rgba=obstacle_marker_rgba,
        )
        if cartesian:
            node.get_logger().warn(
                "Obstacle avoidance demo overrides cartesian planning to False so the planner can route around the obstacle."
            )
            effective_cartesian = False
        node.get_logger().info(
            f"Obstacle '{obstacle_id}' is active at {obstacle_position} with shape={obstacle_shape}, dimensions={obstacle_dimensions}"
        )

    node.get_logger().info(
        "Planning to pose "
        f"position={position}, quat_xyzw={quat_xyzw}, cartesian={effective_cartesian}"
    )
    moveit2.move_to_pose(
        position=position,
        quat_xyzw=quat_xyzw,
        cartesian=effective_cartesian,
        cartesian_max_step=cartesian_max_step,
        cartesian_fraction_threshold=cartesian_fraction_threshold,
    )

    if synchronous:
        moveit2.wait_until_executed()
    else:
        rate = node.create_rate(10)
        while moveit2.query_state() != MoveIt2State.EXECUTING:
            rate.sleep()

        future = moveit2.get_execution_future()
        if cancel_after_secs > 0.0:
            time.sleep(cancel_after_secs)
            node.get_logger().info("Cancelling active goal.")
            moveit2.cancel_execution()

        while not future.done():
            rate.sleep()

        node.get_logger().info(
            f"Result status={future.result().status}, error_code={future.result().result.error_code}"
        )

    time.sleep(0.5)
    del tf_listener
    rclpy.shutdown()
    executor_thread.join()
    exit(0)


if __name__ == "__main__":
    main()
