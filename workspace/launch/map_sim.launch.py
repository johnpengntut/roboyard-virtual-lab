"""Map server and its sole lifecycle manager for the teaching stack."""
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(
            package='nav2_map_server', executable='map_server',
            name='map_server', output='screen',
            parameters=[{'yaml_filename': '/workspace/maps/lab_map.yaml',
                         'use_sim_time': False}],
        ),
        Node(
            package='nav2_lifecycle_manager', executable='lifecycle_manager',
            name='lifecycle_manager_map', output='screen',
            parameters=[{'autostart': True, 'node_names': ['map_server'],
                         'use_sim_time': False}],
        ),
    ])
