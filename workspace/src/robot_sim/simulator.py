#!/usr/bin/env python3

import math
import time

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist, TransformStamped
from nav_msgs.msg import Odometry
from tf2_ros import TransformBroadcaster


class RobotSimulator(Node):

    def __init__(self):
        super().__init__('robot_simulator')

        self.x = 0.0
        self.y = 0.0
        self.yaw = 0.0

        self.v = 0.0
        self.omega = 0.0

        self.last_cmd = None
        self.last_update = time.monotonic()
        self.cmd_timeout = 1.0

        self.cmd_sub = self.create_subscription(
            Twist, '/cmd_vel', self.cmd_callback, 10
        )

        self.odom_pub = self.create_publisher(
            Odometry, '/odom', 10
        )

        self.tf_broadcaster = TransformBroadcaster(self)

        self.timer = self.create_timer(0.05, self.update)

        self.get_logger().info(
            'Robot simulator started at 20 Hz'
        )

    def cmd_callback(self, msg):
        v = msg.linear.x
        omega = msg.angular.z

        if not math.isfinite(v) or not math.isfinite(omega):
            self.v = 0.0
            self.omega = 0.0
            self.last_cmd = None
            return

        self.v = v
        self.omega = omega
        self.last_cmd = time.monotonic()

    def update(self):
        now = time.monotonic()
        dt = min(now - self.last_update, 0.1)
        self.last_update = now

        if (self.last_cmd is None or
                now - self.last_cmd > self.cmd_timeout):
            self.v = 0.0
            self.omega = 0.0

        # Differential-drive kinematics
        mid_yaw = self.yaw + self.omega * dt / 2.0

        self.x += self.v * math.cos(mid_yaw) * dt
        self.y += self.v * math.sin(mid_yaw) * dt
        self.yaw += self.omega * dt

        self.yaw = math.atan2(
            math.sin(self.yaw), math.cos(self.yaw)
        )

        # Yaw to quaternion
        qz = math.sin(self.yaw / 2.0)
        qw = math.cos(self.yaw / 2.0)

        stamp = self.get_clock().now().to_msg()

        # Publish odometry
        odom = Odometry()
        odom.header.stamp = stamp
        odom.header.frame_id = 'odom'
        odom.child_frame_id = 'base_link'

        odom.pose.pose.position.x = self.x
        odom.pose.pose.position.y = self.y
        odom.pose.pose.orientation.z = qz
        odom.pose.pose.orientation.w = qw

        odom.twist.twist.linear.x = self.v
        odom.twist.twist.angular.z = self.omega

        self.odom_pub.publish(odom)

        # Broadcast odom -> base_link
        tf = TransformStamped()
        tf.header.stamp = stamp
        tf.header.frame_id = 'odom'
        tf.child_frame_id = 'base_link'

        tf.transform.translation.x = self.x
        tf.transform.translation.y = self.y
        tf.transform.rotation.z = qz
        tf.transform.rotation.w = qw

        self.tf_broadcaster.sendTransform(tf)


def main():
    rclpy.init()
    node = RobotSimulator()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
