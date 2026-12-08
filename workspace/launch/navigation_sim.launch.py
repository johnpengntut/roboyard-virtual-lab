from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():

    params = (
        '/workspace/config/nav2/'
        'roboyard_nav2.yaml'
    )

    def make_node(package, executable,
                  name, remappings=None):

        return Node(
            package=package,
            executable=executable,
            name=name,
            output='screen',
            parameters=[
                params,
                {'use_sim_time': False},
            ],
            remappings=remappings or [],
        )

    managed_nodes = [
        'controller_server',
        'smoother_server',
        'planner_server',
        'behavior_server',
        'velocity_smoother',
        'bt_navigator',
        'waypoint_follower',
    ]

    return LaunchDescription([

        make_node(
            'nav2_controller',
            'controller_server',
            'controller_server',
            [('cmd_vel', 'cmd_vel_nav')],
        ),

        make_node(
            'nav2_smoother',
            'smoother_server',
            'smoother_server',
        ),

        make_node(
            'nav2_planner',
            'planner_server',
            'planner_server',
        ),

        make_node(
            'nav2_behaviors',
            'behavior_server',
            'behavior_server',
            [('cmd_vel', 'cmd_vel_nav')],
        ),

        make_node(
            'nav2_velocity_smoother',
            'velocity_smoother',
            'velocity_smoother',
            [
                ('cmd_vel', 'cmd_vel_nav'),
                ('cmd_vel_smoothed', 'cmd_vel'),
            ],
        ),

        make_node(
            'nav2_bt_navigator',
            'bt_navigator',
            'bt_navigator',
        ),

        make_node(
            'nav2_waypoint_follower',
            'waypoint_follower',
            'waypoint_follower',
        ),

        Node(
            package='nav2_lifecycle_manager',
            executable='lifecycle_manager',
            name='lifecycle_manager_navigation',
            output='screen',
            parameters=[{
                'use_sim_time': False,
                'autostart': True,
                'node_names': managed_nodes,
            }],
        ),

    ])
