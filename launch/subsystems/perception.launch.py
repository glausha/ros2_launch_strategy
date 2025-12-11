# Copyright 2024 Glauca
# SPDX-License-Identifier: Apache-2.0

"""
Perception subsystem launch file.
Contains sensor drivers and perception nodes as composable components.
Supports lifecycle management for external state control.

Parameters are loaded in the following order (later overrides earlier):
    1. defaults/common.yaml        - Shared defaults
    2. subsystems/perception.yaml  - Subsystem-specific parameters
    3. overrides/sim.yaml or overrides/real.yaml - Environment overrides
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import ComposableNodeContainer
from launch_ros.descriptions import ComposableNode


def generate_launch_description():
    # Declare launch arguments
    use_sim_arg = DeclareLaunchArgument(
        'use_sim',
        default_value='false',
        description='Use simulation mode'
    )

    common_params_arg = DeclareLaunchArgument(
        'common_params_file',
        default_value='',
        description='Path to common default parameters'
    )

    subsystem_params_arg = DeclareLaunchArgument(
        'subsystem_params_file',
        default_value='',
        description='Path to subsystem-specific parameters'
    )

    override_sim_params_arg = DeclareLaunchArgument(
        'override_sim_params_file',
        default_value='',
        description='Path to simulation override parameters'
    )

    override_real_params_arg = DeclareLaunchArgument(
        'override_real_params_file',
        default_value='',
        description='Path to real hardware override parameters'
    )

    log_level_arg = DeclareLaunchArgument(
        'log_level',
        default_value='info',
        description='Log level'
    )

    # Launch configurations
    use_sim = LaunchConfiguration('use_sim')
    common_params_file = LaunchConfiguration('common_params_file')
    subsystem_params_file = LaunchConfiguration('subsystem_params_file')
    override_sim_params_file = LaunchConfiguration('override_sim_params_file')
    override_real_params_file = LaunchConfiguration('override_real_params_file')
    log_level = LaunchConfiguration('log_level')

    # Perception container for simulation
    perception_container_sim = ComposableNodeContainer(
        name='perception_container',
        namespace='',
        package='rclcpp_components',
        executable='component_container',
        composable_node_descriptions=[
            # Camera driver (example - replace with actual package)
            # ComposableNode(
            #     package='camera_driver',
            #     plugin='camera_driver::CameraNode',
            #     name='camera_node',
            #     parameters=[
            #         common_params_file,
            #         subsystem_params_file,
            #         override_sim_params_file,
            #     ],
            #     extra_arguments=[{'use_intra_process_comms': True}],
            # ),
            # LiDAR driver (example - replace with actual package)
            # ComposableNode(
            #     package='lidar_driver',
            #     plugin='lidar_driver::LidarNode',
            #     name='lidar_node',
            #     parameters=[
            #         common_params_file,
            #         subsystem_params_file,
            #         override_sim_params_file,
            #     ],
            #     extra_arguments=[{'use_intra_process_comms': True}],
            # ),
            # Object detection (example lifecycle node)
            # ComposableNode(
            #     package='object_detection',
            #     plugin='object_detection::DetectorNode',
            #     name='detector_node',
            #     parameters=[
            #         common_params_file,
            #         subsystem_params_file,
            #         override_sim_params_file,
            #     ],
            #     extra_arguments=[{'use_intra_process_comms': True}],
            # ),
        ],
        output='screen',
        arguments=['--ros-args', '--log-level', log_level],
        condition=IfCondition(use_sim),
    )

    # Perception container for real hardware
    perception_container_real = ComposableNodeContainer(
        name='perception_container',
        namespace='',
        package='rclcpp_components',
        executable='component_container',
        composable_node_descriptions=[
            # Camera driver (example - replace with actual package)
            # ComposableNode(
            #     package='camera_driver',
            #     plugin='camera_driver::CameraNode',
            #     name='camera_node',
            #     parameters=[
            #         common_params_file,
            #         subsystem_params_file,
            #         override_real_params_file,
            #     ],
            #     extra_arguments=[{'use_intra_process_comms': True}],
            # ),
            # LiDAR driver (example - replace with actual package)
            # ComposableNode(
            #     package='lidar_driver',
            #     plugin='lidar_driver::LidarNode',
            #     name='lidar_node',
            #     parameters=[
            #         common_params_file,
            #         subsystem_params_file,
            #         override_real_params_file,
            #     ],
            #     extra_arguments=[{'use_intra_process_comms': True}],
            # ),
            # Object detection (example lifecycle node)
            # ComposableNode(
            #     package='object_detection',
            #     plugin='object_detection::DetectorNode',
            #     name='detector_node',
            #     parameters=[
            #         common_params_file,
            #         subsystem_params_file,
            #         override_real_params_file,
            #     ],
            #     extra_arguments=[{'use_intra_process_comms': True}],
            # ),
        ],
        output='screen',
        arguments=['--ros-args', '--log-level', log_level],
        condition=UnlessCondition(use_sim),
    )

    return LaunchDescription([
        use_sim_arg,
        common_params_arg,
        subsystem_params_arg,
        override_sim_params_arg,
        override_real_params_arg,
        log_level_arg,
        perception_container_sim,
        perception_container_real,
    ])
