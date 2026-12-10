"""Read-only ROS readiness probe. No goals, velocity commands or transitions."""
import argparse
import math
import time

import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
from rclpy.time import Time
from nav_msgs.msg import Odometry, OccupancyGrid
from nav2_msgs.action import NavigateToPose, ComputePathToPose
from lifecycle_msgs.srv import GetState
from tf2_ros import Buffer, TransformListener, TransformException

BASE = ['map_server']
NAV = ['controller_server', 'smoother_server', 'planner_server',
       'behavior_server', 'velocity_smoother', 'bt_navigator',
       'waypoint_follower']


def stamp_ns(stamp):
    return stamp.sec * 1_000_000_000 + stamp.nanosec


class LabProbe(Node):
    def __init__(self, full):
        super().__init__('roboyard_lab_readiness')
        self.full = full
        self.map_msg = None
        self.odom_msg = None
        self.odom_rx = None
        self.odom_stamps = []
        self.map_sub = self.create_subscription(
            OccupancyGrid, '/map', self.on_map,
            QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                       durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self.odom_sub = self.create_subscription(Odometry, '/odom', self.on_odom, 10)
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self, spin_thread=False)
        self.lifecycle_clients = {n: self.create_client(GetState, f'/{n}/get_state')
                        for n in BASE + (NAV if full else [])}
        self.pending = {}
        self.states = {}
        if full:
            self.nav_action = ActionClient(self, NavigateToPose, '/navigate_to_pose')
            self.plan_action = ActionClient(self, ComputePathToPose, '/compute_path_to_pose')

    def on_map(self, msg):
        self.map_msg = msg

    def on_odom(self, msg):
        self.odom_msg = msg
        self.odom_rx = time.monotonic()
        self.odom_stamps.append(stamp_ns(msg.header.stamp))
        self.odom_stamps = self.odom_stamps[-3:]

    def poll_states(self):
        now = time.monotonic()
        for name, client in self.lifecycle_clients.items():
            if name in self.pending:
                f = self.pending[name]
                if not f.done():
                    continue
                del self.pending[name]
                try:
                    self.states[name] = (f.result().current_state.id, now)
                except Exception:
                    self.states.pop(name, None)
            if client.service_is_ready():
                # At most one outstanding request per server.
                self.pending[name] = client.call_async(GetState.Request())

    def checks(self):
        now = time.monotonic()
        result = {}
        for name in self.lifecycle_clients:
            state, received = self.states.get(name, (None, 0.0))
            result[f'lifecycle:{name}'] = state == 3 and now - received < 2.0
        m = self.map_msg
        result['map:140x140@0.05'] = bool(
            m is not None and m.header.frame_id == 'map'
            and m.info.width == 140 and m.info.height == 140
            and abs(m.info.resolution - 0.05) < 1e-6
            and abs(m.info.origin.position.x + 1.0) < 1e-6
            and abs(m.info.origin.position.y + 1.0) < 1e-6
            and len(m.data) == 19600)
        o = self.odom_msg
        result['odom:fresh+frames'] = bool(
            o is not None and o.header.frame_id == 'odom'
            and o.child_frame_id == 'base_link'
            and now - self.odom_rx < 0.5
            and len(self.odom_stamps) == 3
            and all(0 < b-a <= 500_000_000
                    for a, b in zip(self.odom_stamps, self.odom_stamps[1:]))
            and all(math.isfinite(v) for v in (
                o.pose.pose.position.x, o.pose.pose.position.y,
                o.twist.twist.linear.x, o.twist.twist.angular.z)))
        result['tf:ideal map->odom'] = False
        result['tf:fresh map->base_link'] = False
        try:
            t = self.tf_buffer.lookup_transform('map', 'odom', Time()).transform
            result['tf:ideal map->odom'] = (
                max(abs(t.translation.x), abs(t.translation.y), abs(t.translation.z),
                    abs(t.rotation.x), abs(t.rotation.y), abs(t.rotation.z),
                    abs(abs(t.rotation.w)-1.0)) < 1e-6)
            t = self.tf_buffer.lookup_transform('map', 'base_link', Time())
            age = (self.get_clock().now().nanoseconds - stamp_ns(t.header.stamp))/1e9
            result['tf:fresh map->base_link'] = -0.1 <= age <= 0.5
        except TransformException:
            pass
        for topic, typ in [('/map', 'nav_msgs/msg/OccupancyGrid'),
                           ('/odom', 'nav_msgs/msg/Odometry')]:
            pubs = self.get_publishers_info_by_topic(topic)
            result[f'{topic}:single publisher'] = len(pubs) == 1 and pubs[0].topic_type == typ
        if self.full:
            result['action:navigate_to_pose'] = self.nav_action.server_is_ready()
            result['action:compute_path_to_pose'] = self.plan_action.server_is_ready()
            pubs = self.get_publishers_info_by_topic('/cmd_vel')
            result['cmd_vel:single smoother/Twist'] = (
                len(pubs) == 1 and pubs[0].node_name == 'velocity_smoother'
                and pubs[0].topic_type == 'geometry_msgs/msg/Twist')
            subs = self.get_subscriptions_info_by_topic('/cmd_vel')
            result['cmd_vel:simulator subscriber'] = any(
                s.node_name == 'robot_simulator' and s.topic_type == 'geometry_msgs/msg/Twist'
                for s in subs)
        return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', choices=['base', 'full'], required=True)
    parser.add_argument('--timeout', type=float, default=60.0)
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error('--timeout must be positive')
    rclpy.init(args=[])
    node = LabProbe(args.stage == 'full')
    deadline = time.monotonic() + args.timeout
    stable_since = None
    checks = {}
    passed = False
    try:
        while rclpy.ok() and time.monotonic() < deadline:
            node.poll_states()
            rclpy.spin_once(node, timeout_sec=0.05)
            checks = node.checks()
            now = time.monotonic()
            if checks and all(checks.values()):
                if stable_since is None:
                    stable_since = now
                if now - stable_since >= 1.0:
                    passed = True
                    break
            else:
                stable_since = None
        for label, ok in checks.items():
            print(f'{label}: {"PASS" if ok else "FAIL"}')
        print(f'READINESS {args.stage.upper()}: {"PASS" if passed else "FAIL"}', flush=True)
        return 0 if passed else 1
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    raise SystemExit(main())
