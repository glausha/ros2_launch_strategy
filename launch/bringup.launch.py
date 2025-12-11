# Copyright 2024 Glauca
# SPDX-License-Identifier: Apache-2.0

"""
Main bringup launch file.
Single entry point to launch the entire ROS2 system with composable containers.
All nodes are placed in the same namespace and support lifecycle management.

Profile-based configuration system:
    config/
    ├── base/           # Common defaults
    ├── subsystems/     # Per-subsystem parameters
    ├── variants/       # Hardware version variants
    ├── environments/   # sim/real settings
    └── profiles/       # Profile definitions (merge order)

Lifecycle Management:
    - autostart:=true  -> Nodes automatically transition to active state
    - autostart:=false -> Nodes remain in unconfigured state (manual control)
    - use_lifecycle_manager:=false -> Disable lifecycle manager entirely

Usage:
    ros2 launch ros2_launch_strategy bringup.launch.py
    ros2 launch ros2_launch_strategy bringup.launch.py profile:=real_v2
    ros2 launch ros2_launch_strategy bringup.launch.py profile:=sim_default autostart:=false
    ros2 launch ros2_launch_strategy bringup.launch.py profile:=real_v1 namespace:=robot1
"""

import os
import sys

from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    GroupAction,
    OpaqueFunction,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import PushRosNamespace

# Add utils to path
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from utils.config_loader import get_merged_params_file


def launch_setup(context, *args, **kwargs):
    """Setup function that resolves LaunchConfigurations and creates merged params."""
    pkg_dir = os.path.dirname(os.path.realpath(__file__))
    config_dir = os.path.join(pkg_dir, '..', 'config')

    # Resolve launch configurations
    namespace = LaunchConfiguration('namespace').perform(context)
    profile = LaunchConfiguration('profile').perform(context)
    extra_config = LaunchConfiguration('extra_config').perform(context)
    log_level = LaunchConfiguration('log_level').perform(context)
    autostart = LaunchConfiguration('autostart').perform(context)
    use_lifecycle_manager = LaunchConfiguration('use_lifecycle_manager').perform(context)

    # Generate merged params file for each subsystem
    extra = extra_config if extra_config else None

    perception_params = get_merged_params_file(config_dir, profile, 'perception', extra)
    planning_params = get_merged_params_file(config_dir, profile, 'planning', extra)
    control_params = get_merged_params_file(config_dir, profile, 'control', extra)
    lifecycle_params = get_merged_params_file(config_dir, profile, None, extra)

    # Group all nodes under the same namespace
    actions = []

    if namespace:
        actions.append(PushRosNamespace(namespace))

    # Include perception subsystem
    actions.append(
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(pkg_dir, 'subsystems', 'perception.launch.py')
            ),
            launch_arguments={
                'params_file': perception_params,
                'log_level': log_level,
            }.items()
        )
    )

    # Include planning subsystem
    actions.append(
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(pkg_dir, 'subsystems', 'planning.launch.py')
            ),
            launch_arguments={
                'params_file': planning_params,
                'log_level': log_level,
            }.items()
        )
    )

    # Include control subsystem
    actions.append(
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(pkg_dir, 'subsystems', 'control.launch.py')
            ),
            launch_arguments={
                'params_file': control_params,
                'log_level': log_level,
            }.items()
        )
    )

    # Include lifecycle manager
    actions.append(
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(pkg_dir, 'include', 'lifecycle.launch.py')
            ),
            launch_arguments={
                'params_file': lifecycle_params,
                'autostart': autostart,
                'use_lifecycle_manager': use_lifecycle_manager,
                'log_level': log_level,
            }.items()
        )
    )

    return [GroupAction(actions)]


def generate_launch_description():
    # Declare launch arguments
    namespace_arg = DeclareLaunchArgument(
        'namespace',
        default_value='',
        description='Top-level namespace for all nodes'
    )

    profile_arg = DeclareLaunchArgument(
        'profile',
        default_value='sim_default',
        description='Configuration profile (sim_default, real_v1, real_v2, etc.)'
    )

    extra_config_arg = DeclareLaunchArgument(
        'extra_config',
        default_value='',
        description='Path to additional config file to merge on top of profile'
    )

    log_level_arg = DeclareLaunchArgument(
        'log_level',
        default_value='info',
        description='Log level (debug, info, warn, error, fatal)'
    )

    autostart_arg = DeclareLaunchArgument(
        'autostart',
        default_value='true',
        description='Automatically transition nodes to active state'
    )

    use_lifecycle_manager_arg = DeclareLaunchArgument(
        'use_lifecycle_manager',
        default_value='true',
        description='Enable lifecycle manager for automatic node management'
    )

    return LaunchDescription([
        namespace_arg,
        profile_arg,
        extra_config_arg,
        log_level_arg,
        autostart_arg,
        use_lifecycle_manager_arg,
        OpaqueFunction(function=launch_setup),
    ])
