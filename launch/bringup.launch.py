# Copyright 2024 Glauca
# SPDX-License-Identifier: Apache-2.0

"""
Main bringup launch file.
Single entry point to launch the entire ROS2 system with composable containers.
All nodes are placed in the same namespace and support lifecycle management.

Usage:
    ros2 launch ros2_launch_strategy bringup.launch.py
    ros2 launch ros2_launch_strategy bringup.launch.py namespace:=robot1
"""

from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    GroupAction,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import ComposableNodeContainer, PushRosNamespace
from launch_ros.descriptions import ComposableNode
import os


def generate_launch_description():
    pkg_dir = os.path.dirname(os.path.realpath(__file__))

    # Declare launch arguments
    namespace_arg = DeclareLaunchArgument(
        'namespace',
        default_value='',
        description='Top-level namespace for all nodes'
    )

    use_sim_arg = DeclareLaunchArgument(
        'use_sim',
        default_value='false',
        description='Use simulation mode'
    )

    params_file_arg = DeclareLaunchArgument(
        'params_file',
        default_value=os.path.join(pkg_dir, '..', 'config', 'params.yaml'),
        description='Path to the parameter file'
    )

    log_level_arg = DeclareLaunchArgument(
        'log_level',
        default_value='info',
        description='Log level (debug, info, warn, error, fatal)'
    )

    # Launch configurations
    namespace = LaunchConfiguration('namespace')
    use_sim = LaunchConfiguration('use_sim')
    params_file = LaunchConfiguration('params_file')
    log_level = LaunchConfiguration('log_level')

    # Group all nodes under the same namespace
    bringup_group = GroupAction([
        PushRosNamespace(namespace),

        # Include perception subsystem
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(pkg_dir, 'subsystems', 'perception.launch.py')
            ),
            launch_arguments={
                'use_sim': use_sim,
                'params_file': params_file,
                'log_level': log_level,
            }.items()
        ),

        # Include planning subsystem
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(pkg_dir, 'subsystems', 'planning.launch.py')
            ),
            launch_arguments={
                'use_sim': use_sim,
                'params_file': params_file,
                'log_level': log_level,
            }.items()
        ),

        # Include control subsystem
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(pkg_dir, 'subsystems', 'control.launch.py')
            ),
            launch_arguments={
                'use_sim': use_sim,
                'params_file': params_file,
                'log_level': log_level,
            }.items()
        ),
    ])

    return LaunchDescription([
        namespace_arg,
        use_sim_arg,
        params_file_arg,
        log_level_arg,
        bringup_group,
    ])
