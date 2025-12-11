# Copyright 2024 Glauca
# SPDX-License-Identifier: Apache-2.0

"""
Main bringup launch file.
Single entry point to launch the entire ROS2 system with composable containers.
All nodes are placed in the same namespace and support lifecycle management.

Config Structure:
    config/
    ├── bringup.yaml          # System-wide settings
    ├── defaults/common.yaml  # Shared defaults
    ├── subsystems/           # Per-subsystem parameters
    └── overrides/            # Environment-specific overrides

Usage:
    ros2 launch ros2_launch_strategy bringup.launch.py
    ros2 launch ros2_launch_strategy bringup.launch.py namespace:=robot1
    ros2 launch ros2_launch_strategy bringup.launch.py use_sim:=true
"""

from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    GroupAction,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import PushRosNamespace
import os


def generate_launch_description():
    pkg_dir = os.path.dirname(os.path.realpath(__file__))
    config_dir = os.path.join(pkg_dir, '..', 'config')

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

    log_level_arg = DeclareLaunchArgument(
        'log_level',
        default_value='info',
        description='Log level (debug, info, warn, error, fatal)'
    )

    # Config file paths
    common_params_arg = DeclareLaunchArgument(
        'common_params_file',
        default_value=os.path.join(config_dir, 'defaults', 'common.yaml'),
        description='Path to common default parameters'
    )

    bringup_params_arg = DeclareLaunchArgument(
        'bringup_params_file',
        default_value=os.path.join(config_dir, 'bringup.yaml'),
        description='Path to bringup parameters'
    )

    override_sim_params_arg = DeclareLaunchArgument(
        'override_sim_params_file',
        default_value=os.path.join(config_dir, 'overrides', 'sim.yaml'),
        description='Path to simulation override parameters'
    )

    override_real_params_arg = DeclareLaunchArgument(
        'override_real_params_file',
        default_value=os.path.join(config_dir, 'overrides', 'real.yaml'),
        description='Path to real hardware override parameters'
    )

    # Launch configurations
    namespace = LaunchConfiguration('namespace')
    use_sim = LaunchConfiguration('use_sim')
    log_level = LaunchConfiguration('log_level')
    common_params_file = LaunchConfiguration('common_params_file')
    override_sim_params_file = LaunchConfiguration('override_sim_params_file')
    override_real_params_file = LaunchConfiguration('override_real_params_file')

    # Subsystem config paths
    perception_params = os.path.join(config_dir, 'subsystems', 'perception.yaml')
    planning_params = os.path.join(config_dir, 'subsystems', 'planning.yaml')
    control_params = os.path.join(config_dir, 'subsystems', 'control.yaml')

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
                'common_params_file': common_params_file,
                'subsystem_params_file': perception_params,
                'override_sim_params_file': override_sim_params_file,
                'override_real_params_file': override_real_params_file,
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
                'common_params_file': common_params_file,
                'subsystem_params_file': planning_params,
                'override_sim_params_file': override_sim_params_file,
                'override_real_params_file': override_real_params_file,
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
                'common_params_file': common_params_file,
                'subsystem_params_file': control_params,
                'override_sim_params_file': override_sim_params_file,
                'override_real_params_file': override_real_params_file,
                'log_level': log_level,
            }.items()
        ),
    ])

    return LaunchDescription([
        namespace_arg,
        use_sim_arg,
        log_level_arg,
        common_params_arg,
        bringup_params_arg,
        override_sim_params_arg,
        override_real_params_arg,
        bringup_group,
    ])
