from pathlib import Path
import yaml

from ament_index_python.packages import (
    get_package_share_directory
)

source = (
    Path(get_package_share_directory("nav2_bringup"))
    / "params"
    / "nav2_params.yaml"
)

output = Path(__file__).resolve().parent / "roboyard_nav2.yaml"

with source.open() as f:
    cfg = yaml.safe_load(f)


def params(node):
    return cfg[node]["ros__parameters"]


# 1. Navigation Controller

controller = params("controller_server")

controller.update({
    "use_sim_time": False,
    "controller_frequency": 10.0,
    "odom_topic": "/odom",
    "enable_stamped_cmd_vel": False,
    "controller_plugins": ["FollowPath"],
})

controller["FollowPath"] = {
    "plugin": (
        "nav2_regulated_pure_pursuit_controller"
        "::RegulatedPurePursuitController"
    ),
    "desired_linear_vel": 0.3,
    "lookahead_dist": 0.4,
    "min_lookahead_dist": 0.3,
    "max_lookahead_dist": 0.8,
    "lookahead_time": 1.5,
    "use_velocity_scaled_lookahead_dist": False,
    "use_rotate_to_heading": True,
    "rotate_to_heading_angular_vel": 0.6,
    "rotate_to_heading_min_angle": 0.785,
    "max_angular_accel": 1.5,
    "transform_tolerance": 0.3,
    "use_collision_detection": True,
    "max_allowed_time_to_collision_up_to_carrot": 1.0,
    "use_regulated_linear_velocity_scaling": True,
    "use_cost_regulated_linear_velocity_scaling": True,
    "cost_scaling_dist": 0.3,
    "inflation_cost_scaling_factor": 3.0,
    "min_approach_linear_velocity": 0.05,
    "approach_velocity_scaling_dist": 0.5,
    "allow_reversing": False,
}

controller["general_goal_checker"].update({
    "xy_goal_tolerance": 0.1,
    "yaw_goal_tolerance": 0.0872665,
    "stateful": True,
})

controller["progress_checker"].update({
    "required_movement_radius": 0.1,
    "movement_time_allowance": 15.0,
})


# 2. Global Planner

planner = params("planner_server")

planner.update({
    "use_sim_time": False,
    "expected_planner_frequency": 1.0,
    "planner_plugins": ["GridBased"],
})

# Preserve the installed NavFn plugin identifier.

planner["GridBased"].update({
    "tolerance": 0.0,
    "use_astar": True,
    "allow_unknown": False,
})


# 3. Global and Local Costmaps

for name in ("global_costmap", "local_costmap"):

    costmap = cfg[name][name]["ros__parameters"]

    costmap.update({
        "use_sim_time": False,
        "robot_base_frame": "base_link",
        "resolution": 0.05,
        "robot_radius": 0.15,
        "transform_tolerance": 0.3,
        "plugins": [
            "static_layer",
            "inflation_layer",
        ],
        "always_send_full_costmap": True,
    })

    costmap["static_layer"] = {
        "plugin": "nav2_costmap_2d::StaticLayer",
        "map_topic": "/map",
        "map_subscribe_transient_local": True,
    }

    costmap["inflation_layer"] = {
        "plugin": "nav2_costmap_2d::InflationLayer",
        "inflation_radius": 0.35,
        "cost_scaling_factor": 3.0,
    }

    for unused in ("voxel_layer", "obstacle_layer"):
        costmap.pop(unused, None)

    if name == "global_costmap":
        costmap.update({
            "global_frame": "map",
            "rolling_window": False,
            "update_frequency": 2.0,
            "publish_frequency": 1.0,
            "track_unknown_space": True,
        })
    else:
        costmap.update({
            "global_frame": "odom",
            "rolling_window": True,
            "width": 3,
            "height": 3,
            "update_frequency": 10.0,
            "publish_frequency": 5.0,
            "track_unknown_space": False,
        })


# 4. Behavior Tree Navigator

params("bt_navigator").update({
    "use_sim_time": False,
    "global_frame": "map",
    "robot_base_frame": "base_link",
    "odom_topic": "/odom",
})


# 5. Behavior Server

params("behavior_server").update({
    "use_sim_time": False,
    "global_frame": "map",
    "local_frame": "odom",
    "robot_base_frame": "base_link",
    "enable_stamped_cmd_vel": False,
})


# 6. Velocity Smoother

params("velocity_smoother").update({
    "use_sim_time": False,
    "enable_stamped_cmd_vel": False,
    "smoothing_frequency": 20.0,
    "feedback": "OPEN_LOOP",
    "max_velocity": [0.3, 0.0, 1.0],
    "min_velocity": [-0.2, 0.0, -1.0],
    "max_accel": [0.5, 0.0, 1.5],
    "max_decel": [-0.5, 0.0, -1.5],
    "odom_topic": "/odom",
    "velocity_timeout": 0.5,
})

if "docking_server" in cfg:
    params("docking_server")[
        "enable_stamped_cmd_vel"
    ] = False

with output.open("w") as f:
    yaml.safe_dump(cfg, f, sort_keys=False)

print(f"Source: {source}")
print(f"Created: {output}")
print("Planner: NavFn / A*")
print("Controller: Regulated Pure Pursuit")
print("Costmap: Static + Inflation")
print("Command type: Twist")
print("PASS: Configuration generated")
