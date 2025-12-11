# Copyright 2024 Glauca
# SPDX-License-Identifier: Apache-2.0

"""
Configuration loader utility for ROS2 launch files.
Provides YAML merging and profile-based configuration management.
"""

import os
import yaml
import tempfile
from typing import Dict, List, Any, Optional


def deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    """
    Deep merge two dictionaries. Override values take precedence.
    """
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


class ConfigLoader:
    """
    Loads and merges YAML configuration files based on profiles.
    """

    def __init__(self, config_dir: str):
        self.config_dir = config_dir
        self._cache: Dict[str, Dict[str, Any]] = {}

    def _load_yaml(self, filepath: str) -> Dict[str, Any]:
        """Load a single YAML file with caching."""
        if filepath in self._cache:
            return self._cache[filepath]

        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Config file not found: {filepath}")

        with open(filepath, 'r') as f:
            data = yaml.safe_load(f) or {}

        self._cache[filepath] = data
        return data

    def _resolve_path(self, relative_path: str) -> str:
        """Resolve relative path to absolute path."""
        return os.path.join(self.config_dir, relative_path)

    def load_profile(self, profile_name: str) -> Dict[str, Any]:
        """
        Load a profile and return the merged configuration.

        Profile YAML format:
            profile:
              name: "profile_name"
              layers:
                - base/common.yaml
                - subsystems/perception.yaml
                - environments/sim.yaml
        """
        profile_path = self._resolve_path(f"profiles/{profile_name}.yaml")
        profile_data = self._load_yaml(profile_path)

        if 'profile' not in profile_data:
            raise ValueError(f"Invalid profile format: {profile_name}")

        layers = profile_data['profile'].get('layers', [])
        return self.merge_layers(layers)

    def merge_layers(self, layers: List[str]) -> Dict[str, Any]:
        """Merge multiple YAML files in order (later overrides earlier)."""
        result: Dict[str, Any] = {}

        for layer in layers:
            filepath = self._resolve_path(layer)
            if os.path.exists(filepath):
                layer_data = self._load_yaml(filepath)
                result = deep_merge(result, layer_data)

        return result

    def get_subsystem_params(
        self,
        profile_name: str,
        subsystem: str,
        extra_layers: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Get merged parameters for a specific subsystem.

        Args:
            profile_name: Name of the profile to load
            subsystem: Subsystem name (perception, planning, control)
            extra_layers: Additional YAML files to merge on top
        """
        profile_path = self._resolve_path(f"profiles/{profile_name}.yaml")
        profile_data = self._load_yaml(profile_path)

        if 'profile' not in profile_data:
            raise ValueError(f"Invalid profile format: {profile_name}")

        layers = profile_data['profile'].get('layers', [])

        # Filter to subsystem-relevant layers
        subsystem_layers = [
            layer for layer in layers
            if 'base/' in layer or f'subsystems/{subsystem}' in layer or
               'environments/' in layer or f'variants/{subsystem}' in layer
        ]

        result = self.merge_layers(subsystem_layers)

        if extra_layers:
            for layer in extra_layers:
                if os.path.exists(layer):
                    layer_data = self._load_yaml(layer)
                    result = deep_merge(result, layer_data)

        return result


def load_profile(config_dir: str, profile_name: str) -> Dict[str, Any]:
    """Convenience function to load a profile."""
    loader = ConfigLoader(config_dir)
    return loader.load_profile(profile_name)


def get_merged_params_file(
    config_dir: str,
    profile_name: str,
    subsystem: Optional[str] = None,
    extra_config: Optional[str] = None
) -> str:
    """
    Create a temporary merged YAML file for ROS2 node parameters.

    Returns the path to the temporary file.
    """
    loader = ConfigLoader(config_dir)

    extra_layers = [extra_config] if extra_config and os.path.exists(extra_config) else None

    if subsystem:
        merged = loader.get_subsystem_params(profile_name, subsystem, extra_layers)
    else:
        merged = loader.load_profile(profile_name)
        if extra_layers:
            for layer in extra_layers:
                layer_data = loader._load_yaml(layer)
                merged = deep_merge(merged, layer_data)

    # Write to temporary file
    fd, temp_path = tempfile.mkstemp(suffix='.yaml', prefix=f'ros2_params_{profile_name}_')
    with os.fdopen(fd, 'w') as f:
        yaml.dump(merged, f, default_flow_style=False)

    return temp_path
