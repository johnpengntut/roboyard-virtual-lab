import csv
import json
import math
import time

from datetime import datetime, timezone
from pathlib import Path

import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient

from action_msgs.msg import GoalStatus
from geometry_msgs.msg import PoseStamped, Twist
from nav_msgs.msg import Odometry
from nav2_msgs.action import (
    NavigateToPose,
    ComputePathToPose,
)
from lifecycle_msgs.srv import GetState


# Regression parameters

XY_TOL = 0.10
YAW_TOL = math.radians(5.0)

ROBOT_RADIUS = 0.15
CLEARANCE_MARGIN = 0.005

NAV_TIMEOUT = 90.0
PLAN_TIMEOUT = 15.0
ODOM_GAP_LIMIT = 0.15

STOP_TOL = 0.001
SETTLE_TIME = 2.0

RUN_ID = datetime.now(timezone.utc).strftime(
    "%Y%m%dT%H%M%S_%fZ"
)

OUTPUT = (
    Path(__file__).resolve().parent
    / "results"
    / "navigation_regression"
    / RUN_ID
)

OUTPUT.mkdir(parents=True, exist_ok=False)


def angle_error(a, b):
    return abs(math.atan2(
        math.sin(a - b),
        math.cos(a - b)
    ))


def center_clearance(x, y):
    dx = max(2.0 - x, 0.0, x - 3.0)
    dy = max(1.0 - y, 0.0, y - 4.0)

    obstacle = math.hypot(dx, dy)

    wall = min(
        x + 0.9,
        5.9 - x,
        y + 0.9,
        5.9 - y
    )

    return min(obstacle, wall)


def trajectory_clearance(rows):
    minimum = min(
        center_clearance(r["x"], r["y"])
        for r in rows
    )

    for a, b in zip(rows, rows[1:]):
        distance = math.hypot(
            b["x"] - a["x"],
            b["y"] - a["y"]
        )

        steps = max(
            1, math.ceil(distance / 0.01)
        )

        for i in range(steps + 1):
            u = i / steps

            x = a["x"] + u * (
                b["x"] - a["x"]
            )

            y = a["y"] + u * (
                b["y"] - a["y"]
            )

            minimum = min(
                minimum,
                center_clearance(x, y)
            )

    return minimum - ROBOT_RADIUS


class NavigationTest(Node):

    def __init__(self):
        super().__init__(
            "roboyard_navigation_regression"
        )

        self.nav = ActionClient(
            self,
            NavigateToPose,
            "/navigate_to_pose"
        )

        self.planner = ActionClient(
            self,
            ComputePathToPose,
            "/compute_path_to_pose"
        )

        self.odom_sub = self.create_subscription(
            Odometry,
            "/odom",
            self.on_odom,
            100
        )

        self.cmd_sub = self.create_subscription(
            Twist,
            "/cmd_vel",
            self.on_cmd,
            100
        )

        self.latest = None
        self.latest_rx = None
        self.recording = False

        self.rows = []
        self.commands = []
        self.feedback_rows = []

        self.recoveries = 0
        self.goal_handle = None
        self.result_future = None

        self.results = []


    def on_odom(self, msg):

        p = msg.pose.pose.position
        q = msg.pose.pose.orientation
        twist = msg.twist.twist

        yaw = math.atan2(
            2.0 * (q.w*q.z + q.x*q.y),
            1.0 - 2.0*(q.y*q.y + q.z*q.z)
        )

        stamp_ns = (
            msg.header.stamp.sec * 1000000000
            + msg.header.stamp.nanosec
        )

        self.latest_rx = time.monotonic()

        self.latest = {
            "stamp_ns": stamp_ns,
            "rx_mono": self.latest_rx,
            "x": p.x,
            "y": p.y,
            "yaw": yaw,
            "v": twist.linear.x,
            "w": twist.angular.z,
        }

        if self.recording:
            self.rows.append(
                self.latest.copy()
            )


    def on_cmd(self, msg):

        if self.recording:
            self.commands.append({
                "rx_mono": time.monotonic(),
                "v": msg.linear.x,
                "w": msg.angular.z,
            })


    def on_feedback(self, msg):

        f = msg.feedback

        self.recoveries = max(
            self.recoveries,
            f.number_of_recoveries
        )

        self.feedback_rows.append({
            "rx_mono": time.monotonic(),
            "distance_remaining":
                f.distance_remaining,
            "recoveries":
                f.number_of_recoveries,
        })


    def spin_for(self, seconds):

        deadline = time.monotonic() + seconds

        while time.monotonic() < deadline:
            rclpy.spin_once(
                self,
                timeout_sec=0.05
            )


    def wait_future(self, future, seconds):

        deadline = time.monotonic() + seconds

        while not future.done():

            if time.monotonic() > deadline:
                raise TimeoutError(
                    "Future timed out"
                )

            rclpy.spin_once(
                self,
                timeout_sec=0.05
            )

        return future.result()


    def require_fresh_odom(self):

        if self.latest is None:
            raise RuntimeError(
                "No odometry"
            )

        if time.monotonic() - self.latest_rx > 0.5:
            raise RuntimeError(
                "Odometry stale"
            )


    def check_lifecycle(self, name):

        client = self.create_client(
            GetState,
            f"/{name}/get_state"
        )

        try:
            if not client.wait_for_service(
                timeout_sec=5.0
            ):
                raise RuntimeError(
                    f"{name}: unavailable"
                )

            response = self.wait_future(
                client.call_async(
                    GetState.Request()
                ),
                5.0
            )

            if response.current_state.id != 3:
                raise RuntimeError(
                    f"{name}: not active"
                )

            print(f"{name}: ACTIVE")

        finally:
            self.destroy_client(client)


    def preflight(self):

        for name in [
            "map_server",
            "planner_server",
            "controller_server",
            "bt_navigator",
            "velocity_smoother",
        ]:
            self.check_lifecycle(name)

        if not self.nav.wait_for_server(
            timeout_sec=10.0
        ):
            raise RuntimeError(
                "Navigation server unavailable"
            )

        if not self.planner.wait_for_server(
            timeout_sec=10.0
        ):
            raise RuntimeError(
                "Planner unavailable"
            )

        self.spin_for(2.0)
        self.require_fresh_odom()

        p = self.latest

        if math.hypot(p["x"], p["y"]) > 0.02:
            raise RuntimeError(
                "Robot not at origin"
            )

        if angle_error(p["yaw"], 0.0) > 0.05:
            raise RuntimeError(
                "Robot yaw not zero"
            )

        if max(abs(p["v"]), abs(p["w"])) > STOP_TOL:
            raise RuntimeError(
                "Robot is moving"
            )

        publishers = self.get_publishers_info_by_topic(
            "/cmd_vel"
        )

        if (
            len(publishers) != 1
            or publishers[0].node_name
            != "velocity_smoother"
        ):
            raise RuntimeError(
                "Unexpected /cmd_vel publishers"
            )

        print("PREFLIGHT: PASS")


    def make_pose(self, x, y, yaw):

        pose = PoseStamped()

        pose.header.frame_id = "map"

        pose.header.stamp = (
            self.get_clock().now().to_msg()
        )

        pose.pose.position.x = float(x)
        pose.pose.position.y = float(y)

        pose.pose.orientation.z = math.sin(
            yaw / 2.0
        )

        pose.pose.orientation.w = math.cos(
            yaw / 2.0
        )

        return pose


    def start_recording(self):

        self.rows = []
        self.commands = []
        self.feedback_rows = []
        self.recoveries = 0

        self.recording = True

        self.spin_for(0.5)
        self.require_fresh_odom()


    def save_csv(self, filename, rows):

        if not rows:
            return

        with (OUTPUT / filename).open("w") as f:

            writer = csv.DictWriter(
                f,
                fieldnames=list(rows[0])
            )

            writer.writeheader()
            writer.writerows(rows)


    def save_evidence(self, test_id):

        self.save_csv(
            f"{test_id}_odom.csv",
            self.rows
        )

        self.save_csv(
            f"{test_id}_cmd.csv",
            self.commands
        )

        self.save_csv(
            f"{test_id}_feedback.csv",
            self.feedback_rows
        )


    def cancel_current(self):

        if self.goal_handle is None:
            return

        try:
            response = self.wait_future(
                self.goal_handle.cancel_goal_async(),
                5.0
            )

            print(
                "Cancel response:",
                response.return_code
            )

            if self.result_future is not None:
                self.wait_future(
                    self.result_future,
                    10.0
                )

        except Exception as exc:
            print("CANCEL NOT CONFIRMED:", exc)
            print("STOP T4 before another test.")


    def send_action(self, client, goal, timeout,
                    feedback_callback=None):

        self.goal_handle = None
        self.result_future = None

        future = client.send_goal_async(
            goal,
            feedback_callback=feedback_callback
        )

        self.goal_handle = self.wait_future(
            future,
            10.0
        )

        if not self.goal_handle.accepted:
            self.goal_handle = None
            raise RuntimeError("Goal rejected")

        self.result_future = (
            self.goal_handle.get_result_async()
        )

        response = self.wait_future(
            self.result_future,
            timeout
        )

        self.goal_handle = None
        self.result_future = None

        return response


    def nav_test(self, test_id, x, y, yaw):

        print(f"\n=== {test_id} ===")
        print(
            f"Goal: ({x:.4f}, {y:.4f}, "
            f"{math.degrees(yaw):.2f} deg)"
        )

        self.start_recording()

        goal = NavigateToPose.Goal()
        goal.pose = self.make_pose(x, y, yaw)

        start = time.monotonic()

        try:
            response = self.send_action(
                self.nav,
                goal,
                NAV_TIMEOUT,
                self.on_feedback
            )

            action_duration = (
                time.monotonic() - start
            )

            self.spin_for(SETTLE_TIME)
            self.require_fresh_odom()

            if len(self.rows) < 2:
                raise RuntimeError(
                    "Insufficient odometry"
                )

            final = self.rows[-1]

            position_error = math.hypot(
                final["x"] - x,
                final["y"] - y
            )

            yaw_error = angle_error(
                final["yaw"],
                yaw
            )

            gaps = [
                (
                    b["stamp_ns"]
                    - a["stamp_ns"]
                ) / 1e9
                for a, b in zip(
                    self.rows, self.rows[1:]
                )
            ]

            length = sum(
                math.hypot(
                    b["x"] - a["x"],
                    b["y"] - a["y"]
                )
                for a, b in zip(
                    self.rows, self.rows[1:]
                )
            )

            clearance = trajectory_clearance(
                self.rows
            )

            tail = [
                r for r in self.rows
                if (
                    final["stamp_ns"]
                    - r["stamp_ns"]
                ) <= 1000000000
            ]

            stopped = (
                len(tail) >= 10
                and all(
                    abs(r["v"]) <= STOP_TOL
                    and abs(r["w"]) <= STOP_TOL
                    for r in tail
                )
            )

            checks = {
                "action": (
                    response.status
                    == GoalStatus.STATUS_SUCCEEDED
                    and response.result.error_code == 0
                ),
                "position": position_error <= XY_TOL,
                "yaw": yaw_error <= YAW_TOL,
                "stopped": stopped,
                "clearance":
                    clearance >= CLEARANCE_MARGIN,
                "odom_continuity": (
                    min(gaps) > 0
                    and max(gaps) <= ODOM_GAP_LIMIT
                ),
                "commands_recorded":
                    len(self.commands) > 0,
                "feedback_recorded":
                    len(self.feedback_rows) > 0,
            }

            result = {
                "id": test_id,
                "goal": [x, y, yaw],
                "start": self.rows[0],
                "final": final,
                "status": response.status,
                "error_code":
                    response.result.error_code,
                "position_error_m": position_error,
                "yaw_error_deg":
                    math.degrees(yaw_error),
                "duration_s": action_duration,
                "distance_m": length,
                "edge_clearance_m": clearance,
                "max_odom_gap_s": max(gaps),
                "recoveries": self.recoveries,
                "odom_samples": len(self.rows),
                "command_samples": len(self.commands),
                "checks": checks,
                "passed": all(checks.values()),
            }

            return result

        finally:
            self.recording = False
            self.save_evidence(test_id)


    def occupied_goal_test(self):

        test_id = "N05"

        print(f"\n=== {test_id} ===")

        self.start_recording()

        goal = ComputePathToPose.Goal()

        goal.goal = self.make_pose(
            2.5, 2.5, 0.0
        )

        goal.planner_id = "GridBased"
        goal.use_start = False

        try:
            response = self.send_action(
                self.planner,
                goal,
                PLAN_TIMEOUT
            )

            self.spin_for(SETTLE_TIME)
            self.require_fresh_odom()

            start = self.rows[0]

            displacement = max(
                math.hypot(
                    r["x"] - start["x"],
                    r["y"] - start["y"]
                )
                for r in self.rows
            )

            occupied_code = getattr(
                ComputePathToPose.Result,
                "GOAL_OCCUPIED",
                None
            )

            if occupied_code is None:
                raise RuntimeError(
                    "GOAL_OCCUPIED code unavailable; "
                    "inspect installed action definition"
                )

            checks = {
                "action_aborted": (
                    response.status
                    == GoalStatus.STATUS_ABORTED
                ),
                "goal_occupied": (
                    response.result.error_code
                    == occupied_code
                ),
                "no_path":
                    len(response.result.path.poses) == 0,
                "no_movement":
                    displacement <= 0.005,
                "stopped": all(
                    abs(r["v"]) <= STOP_TOL
                    and abs(r["w"]) <= STOP_TOL
                    for r in self.rows
                ),
            }

            return {
                "id": test_id,
                "status": response.status,
                "error_code":
                    response.result.error_code,
                "error_msg":
                    response.result.error_msg,
                "displacement_m": displacement,
                "checks": checks,
                "passed": all(checks.values()),
            }

        finally:
            self.recording = False
            self.save_evidence(test_id)


    def add_result(self, result):

        self.results.append(result)

        (OUTPUT / "summary.json").write_text(
            json.dumps(
                self.results,
                indent=2
            )
        )

        state = (
            "PASS" if result["passed"]
            else "FAIL"
        )

        print(f"{result['id']}: {state}")

        for key, value in result["checks"].items():
            print(
                f"  {key}: "
                f"{'PASS' if value else 'FAIL'}"
            )

        if "position_error_m" in result:

            print(
                "  Position error:",
                round(
                    result["position_error_m"],
                    4
                ),
                "m"
            )

            print(
                "  Yaw error:",
                round(
                    result["yaw_error_deg"],
                    3
                ),
                "deg"
            )

            print(
                "  Edge clearance:",
                round(
                    result["edge_clearance_m"],
                    4
                ),
                "m"
            )

        if not result["passed"]:
            raise RuntimeError(
                "Regression failed; stopping sequence"
            )


    def run(self):

        self.preflight()

        cases = [
            ("N01", 1.0, 0.0, 0.0),
            ("N01R", 0.0, 0.0, 0.0),

            ("N02-1", 5.0, 3.0, 0.0),
            ("N03-1", 0.0, 0.0, 0.0),

            ("N02-2", 5.0, 3.0, 0.0),
            ("N03-2", 0.0, 0.0, 0.0),

            ("N02-3", 5.0, 3.0, 0.0),
            ("N03-3", 0.0, 0.0, 0.0),
        ]

        for test_id, x, y, yaw in cases:

            self.add_result(
                self.nav_test(
                    test_id, x, y, yaw
                )
            )

        # Orientation-only navigation

        self.require_fresh_odom()

        self.add_result(
            self.nav_test(
                "N04",
                self.latest["x"],
                self.latest["y"],
                math.pi / 2.0
            )
        )

        # Invalid goal: planning only

        self.add_result(
            self.occupied_goal_test()
        )


def main():

    rclpy.init()

    node = NavigationTest()
    exit_code = 0

    try:
        node.run()

    except (Exception, KeyboardInterrupt) as exc:

        print(f"\nTEST STOPPED: {exc}")

        node.cancel_current()

        print(
            "If goal state is uncertain, "
            "stop Terminal 4."
        )

        exit_code = 1

    finally:

        passed = sum(
            r["passed"]
            for r in node.results
        )

        print("\n=== REGRESSION SUMMARY ===")
        print(f"Passed: {passed}/10")
        print(f"Executed: {len(node.results)}/10")
        print(f"Evidence: {OUTPUT}")

        overall = (
            passed == 10
            and exit_code == 0
        )

        print(
            "OVERALL:",
            "PASS" if overall else "FAIL"
        )

        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
