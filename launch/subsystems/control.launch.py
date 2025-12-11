# Copyright 2024 Glauca
# SPDX-License-Identifier: Apache-2.0

"""
Control subsystem launch file.
Contains motor control and actuator nodes as composable components.
Supports lifecycle management for external state control.
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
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

    params_file_arg = DeclareLaunchArgument(
        'params_file',
        default_value='',
        description='Path to the parameter file'
    )

    log_level_arg = DeclareLaunchArgument(
        'log_level',
        default_value='info',
        description='Log level'
    )

    # Launch configurations
    use_sim = LaunchConfiguration('use_sim')
    params_file = LaunchConfiguration('params_file')
    log_level = LaunchConfiguration('log_level')

    # Control container with composable nodes
    control_container = ComposableNodeContainer(
        name='control_container',
        namespace='',
        package='rclcpp_components',
        executable='component_container',
        composable_node_descriptions=[
            # Motor controller (example - replace with actual package)
            # ComposableNode(
            #     package='motor_controller',
            #     plugin='motor_controller::MotorNode',
            #     name='motor_node',
            #     parameters=[params_file],
            #     extra_arguments=[{'use_intra_process_comms': True}],
            # ),
            # Trajectory follower (example)
            # ComposableNode(
            #     package='trajectory_follower',
            #     plugin='trajectory_follower::FollowerNode',
            #     name='follower_node',
            #     parameters=[params_file],
            #     extra_arguments=[{'use_intra_process_comms': True}],
            # ),
        ],
        output='screen',
        arguments=['--ros-args', '--log-level', log_level],
    )

    return LaunchDescription([
        use_sim_arg,
        params_file_arg,
        log_level_arg,
        control_container,
    ])
