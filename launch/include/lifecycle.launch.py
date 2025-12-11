# Copyright 2024 Glauca
# SPDX-License-Identifier: Apache-2.0

"""
Lifecycle manager launch file.
Manages the lifecycle state transitions of all managed nodes.

Features:
    - Automatic startup sequence (configurable)
    - Bond-based node health monitoring
    - Ordered activation/deactivation of nodes
    - External lifecycle control support

The lifecycle manager will transition nodes through:
    unconfigured -> inactive -> active

And can be controlled externally via:
    ros2 lifecycle set /lifecycle_manager configure
    ros2 lifecycle set /lifecycle_manager activate
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    # Declare launch arguments
    params_file_arg = DeclareLaunchArgument(
        'params_file',
        default_value='',
        description='Path to lifecycle manager parameters file'
    )

    autostart_arg = DeclareLaunchArgument(
        'autostart',
        default_value='true',
        description='Automatically startup the lifecycle manager'
    )

    use_lifecycle_manager_arg = DeclareLaunchArgument(
        'use_lifecycle_manager',
        default_value='true',
        description='Enable lifecycle manager'
    )

    log_level_arg = DeclareLaunchArgument(
        'log_level',
        default_value='info',
        description='Log level'
    )

    # Launch configurations
    params_file = LaunchConfiguration('params_file')
    autostart = LaunchConfiguration('autostart')
    use_lifecycle_manager = LaunchConfiguration('use_lifecycle_manager')
    log_level = LaunchConfiguration('log_level')

    # Lifecycle manager node
    # Uses nav2_lifecycle_manager package for comprehensive lifecycle management
    lifecycle_manager_node = Node(
        package='nav2_lifecycle_manager',
        executable='lifecycle_manager',
        name='lifecycle_manager',
        output='screen',
        parameters=[
            params_file,
            {'autostart': autostart},
        ],
        arguments=['--ros-args', '--log-level', log_level],
        condition=IfCondition(use_lifecycle_manager),
    )

    return LaunchDescription([
        params_file_arg,
        autostart_arg,
        use_lifecycle_manager_arg,
        log_level_arg,
        lifecycle_manager_node,
    ])
