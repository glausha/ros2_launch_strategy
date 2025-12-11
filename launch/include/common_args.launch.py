# Copyright 2024 Glauca
# SPDX-License-Identifier: Apache-2.0

"""
Common launch arguments used across multiple launch files.
Include this file to ensure consistent argument definitions.
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
import os


def generate_launch_description():
    pkg_dir = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))

    return LaunchDescription([
        DeclareLaunchArgument(
            'namespace',
            default_value='',
            description='Top-level namespace for all nodes'
        ),
        DeclareLaunchArgument(
            'use_sim',
            default_value='false',
            description='Use simulation mode'
        ),
        DeclareLaunchArgument(
            'params_file',
            default_value=os.path.join(pkg_dir, 'config', 'params.yaml'),
            description='Path to the parameter file'
        ),
        DeclareLaunchArgument(
            'log_level',
            default_value='info',
            description='Log level (debug, info, warn, error, fatal)'
        ),
        DeclareLaunchArgument(
            'autostart',
            default_value='true',
            description='Automatically transition lifecycle nodes to active state'
        ),
    ])
