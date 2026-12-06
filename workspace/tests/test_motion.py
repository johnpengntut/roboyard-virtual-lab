#!/usr/bin/env python3

import math
import time
import rclpy

from rclpy.node import Node
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from tf2_msgs.msg import TFMessage


def wrap(a):
    return math.atan2(math.sin(a), math.cos(a))


def stamp_key(stamp):
    return (stamp.sec, stamp.nanosec)


def stamp_sec(stamp):
    return stamp.sec + stamp.nanosec * 1e-9


def pose(msg):
    p = msg.pose.pose.position
    q = msg.pose.pose.orientation
    yaw = math.atan2(
        2 * (q.w*q.z + q.x*q.y),
        1 - 2 * (q.y*q.y + q.z*q.z)
    )
    return p.x, p.y, yaw


class Regression(Node):

    def __init__(self):
        super().__init__('motion_regression')

        self.pub = self.create_publisher(
            Twist, '/cmd_vel', 10
        )

        self.odom = None
        self.odoms = {}
        self.transforms = {}
        self.results = []
        self.samples = []

        self.odom_sub = self.create_subscription(
            Odometry, '/odom', self.on_odom, 100
        )

        self.tf_sub = self.create_subscription(
            TFMessage, '/tf', self.on_tf, 100
        )

    def on_odom(self, msg):
        if (msg.header.frame_id != 'odom' or
                msg.child_frame_id != 'base_link'):
            return

        self.odom = msg
        self.odoms[stamp_key(msg.header.stamp)] = msg
        self.samples.append((time.monotonic(), msg))

    def on_tf(self, msg):
        for tf in msg.transforms:
            if (tf.header.frame_id == 'odom' and
                    tf.child_frame_id == 'base_link'):
                self.transforms[
                    stamp_key(tf.header.stamp)
                ] = tf

    def spin_for(self, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            rclpy.spin_once(self, timeout_sec=0.01)

    def send(self, v, w):
        msg = Twist()
        msg.linear.x = v
        msg.angular.z = w
        self.pub.publish(msg)

    def stop(self):
        for _ in range(10):
            self.send(0.0, 0.0)
            self.spin_for(0.05)

    def connect(self):
        deadline = time.monotonic() + 10.0

        while (self.odom is None or
               self.pub.get_subscription_count() == 0):

            if time.monotonic() > deadline:
                raise RuntimeError('Simulator not discovered')

            self.spin_for(0.1)

        self.stop()
        print('PASS: Simulator connection')

    def record(self, name, passed):
        self.results.append(bool(passed))
        print(f'{"PASS" if passed else "FAIL"}: {name}')

    def motion(self, name, v, w, duration=5.0):

        self.stop()
        x0, y0, yaw0 = pose(self.odom)

        self.samples.clear()
        start = time.monotonic()

        while time.monotonic() - start < duration:
            self.send(v, w)
            self.spin_for(0.05)

        self.send(0.0, 0.0)
        elapsed = time.monotonic() - start

        self.stop()
        x1, y1, yaw1 = pose(self.odom)

        active = [
            msg for _, msg in self.samples
            if abs(msg.twist.twist.linear.x) > 0.001
            or abs(msg.twist.twist.angular.z) > 0.001
        ]

        if not active:
            self.record(name, False)
            return

        first = stamp_sec(active[0].header.stamp)
        last = stamp_sec(active[-1].header.stamp)

        # Nominal simulator update interval.
        active_time = last - first + 0.05

        if abs(w) < 1e-9:
            xe = x0 + v * elapsed * math.cos(yaw0)
            ye = y0 + v * elapsed * math.sin(yaw0)
        else:
            radius = v / w
            xe = x0 + radius * (
                math.sin(yaw0 + w*elapsed)
                - math.sin(yaw0)
            )
            ye = y0 - radius * (
                math.cos(yaw0 + w*elapsed)
                - math.cos(yaw0)
            )

        yawe = wrap(yaw0 + w*elapsed)

        pos_error = math.hypot(x1-xe, y1-ye)
        yaw_error = abs(math.degrees(
            wrap(yaw1-yawe)
        ))

        stopped = (
            abs(self.odom.twist.twist.linear.x) < 0.001
            and
            abs(self.odom.twist.twist.angular.z) < 0.001
        )

        print(f'\n--- {name} ---')
        print(f'Command duration: {elapsed:.3f} s')
        print(f'Odom active estimate: {active_time:.3f} s')
        print(f'Expected: {xe:.6f}, {ye:.6f}, '
              f'{math.degrees(yawe):.3f} deg')
        print(f'Actual:   {x1:.6f}, {y1:.6f}, '
              f'{math.degrees(yaw1):.3f} deg')
        print(f'Position error: {pos_error:.6f} m')
        print(f'Yaw error: {yaw_error:.3f} deg')

        self.record(
            name,
            pos_error <= 0.03
            and yaw_error <= 3.0
            and abs(active_time-elapsed) <= 0.15
            and stopped
        )

    def watchdog(self):
        self.stop()
        self.samples.clear()

        start = time.monotonic()
        self.send(0.2, 0.0)

        # Do not publish any further commands.
        self.spin_for(3.0)

        moving = [
            t for t, msg in self.samples
            if abs(msg.twist.twist.linear.x) > 0.01
        ]

        if not moving:
            self.record('Watchdog', False)
            return

        stopped = [
            t for t, msg in self.samples
            if t > moving[-1]
            and abs(msg.twist.twist.linear.x) < 0.001
            and abs(msg.twist.twist.angular.z) < 0.001
        ]

        if not stopped:
            self.record('Watchdog', False)
            return

        elapsed = stopped[0] - start

        print('\n--- Watchdog ---')
        print(f'Auto-stop: {elapsed:.3f} s')

        self.record(
            'Watchdog',
            0.9 <= elapsed <= 1.2
        )

    def dynamic_tf(self):

        matched = self.odoms.keys() & self.transforms.keys()

        pos_errors = []
        rot_errors = []

        for k in matched:

            od = self.odoms[k]

            # Only compare samples during motion.
            if (
                abs(od.twist.twist.linear.x) < 0.001
                and
                abs(od.twist.twist.angular.z) < 0.001
            ):
                continue

            p = od.pose.pose.position
            q = od.pose.pose.orientation

            tf = self.transforms[k].transform

            t = tf.translation
            r = tf.rotation

            pos_errors.append(math.sqrt(
                (p.x-t.x)**2 +
                (p.y-t.y)**2 +
                (p.z-t.z)**2
            ))

            a = [q.x, q.y, q.z, q.w]
            b = [r.x, r.y, r.z, r.w]

            rot_errors.append(min(
                math.sqrt(sum(
                    (x-y)**2 for x, y in zip(a, b)
                )),
                math.sqrt(sum(
                    (x+y)**2 for x, y in zip(a, b)
                ))
            ))

        print('\n--- Dynamic TF ---')
        print(f'Matched moving samples: {len(pos_errors)}')

        if not pos_errors:
            self.record('Dynamic TF', False)
            return

        pe = max(pos_errors)
        re = max(rot_errors)

        print(f'Max position error: {pe:.9f} m')
        print(f'Max quaternion error: {re:.9f}')

        self.record(
            'Dynamic TF',
            len(pos_errors) >= 100
            and pe <= 1e-6
            and re <= 1e-6
        )


def main():

    rclpy.init()
    node = Regression()

    try:
        node.connect()

        node.motion('Straight', 0.2, 0.0)
        node.motion('Left turn', 0.0, math.pi/10)
        node.motion('Right turn', 0.0, -math.pi/10)
        node.motion('Arc', 0.2, 0.4)

        node.watchdog()
        node.dynamic_tf()

        passed = sum(node.results)
        total = len(node.results)

        print(f'\nRESULT: {passed}/{total} PASS')

        return 0 if all(node.results) else 1

    finally:
        node.stop()
        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    raise SystemExit(main())
