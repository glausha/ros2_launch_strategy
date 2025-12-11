#!/usr/bin/env python3
# Copyright 2024 Glauca
# SPDX-License-Identifier: Apache-2.0

"""
Launch file structure visualizer.
Generates a GraphViz diagram of launch file hierarchy.

Usage:
    python3 visualize_launch.py
    dot -Tpng launch_structure.dot -o launch_structure.png
"""

import os
import re
from pathlib import Path


def find_includes(file_path: str) -> list[str]:
    """Find IncludeLaunchDescription in a launch file."""
    includes = []
    try:
        with open(file_path, 'r') as f:
            content = f.read()
            # Match launch file names ending with .launch.py
            pattern = r"['\"]([a-zA-Z0-9_]+\.launch\.py)['\"]"
            for match in re.finditer(pattern, content):
                filename = match.group(1)
                if filename not in includes:
                    includes.append(filename)
    except Exception as e:
        print(f"Warning: Could not parse {file_path}: {e}")
    return includes


def find_containers(file_path: str) -> list[str]:
    """Find ComposableNodeContainer in a launch file."""
    containers = []
    try:
        with open(file_path, 'r') as f:
            content = f.read()
            pattern = r"ComposableNodeContainer\s*\([^)]*name\s*=\s*['\"]([^'\"]+)['\"]"
            for match in re.finditer(pattern, content):
                containers.append(match.group(1))
    except Exception as e:
        print(f"Warning: Could not parse {file_path}: {e}")
    return containers


def generate_dot(launch_dir: str, output_file: str = "launch_structure.dot"):
    """Generate GraphViz DOT file from launch directory."""

    lines = [
        "digraph LaunchStructure {",
        "    rankdir=TB;",
        "    node [shape=box, style=filled];",
        "",
        "    // Launch files",
        '    node [fillcolor="#4A90D9"];',
    ]

    # Find all launch files
    launch_files = list(Path(launch_dir).rglob("*.launch.py"))

    # Track relationships
    edges = []
    containers_map = {}

    for lf in launch_files:
        rel_path = lf.relative_to(launch_dir)
        node_id = str(rel_path).replace("/", "_").replace(".", "_")
        label = lf.name

        # Color by directory
        if "subsystems" in str(rel_path):
            color = "#90D94A"  # Green for subsystems
        elif "include" in str(rel_path):
            color = "#D9D94A"  # Yellow for includes
        else:
            color = "#4A90D9"  # Blue for main

        lines.append(f'    {node_id} [label="{label}", fillcolor="{color}"];')

        # Find includes
        includes = find_includes(str(lf))
        for inc in includes:
            inc_name = Path(inc).name
            inc_id = inc_name.replace(".", "_")
            edges.append((node_id, inc_id))

        # Find containers
        containers = find_containers(str(lf))
        containers_map[node_id] = containers

    # Add container nodes
    lines.append("")
    lines.append("    // Containers")
    lines.append('    node [shape=cylinder, fillcolor="#D94A90"];')

    for file_id, containers in containers_map.items():
        for container in containers:
            container_id = container.replace("-", "_")
            lines.append(f'    {container_id} [label="{container}"];')
            edges.append((file_id, container_id))

    # Add edges
    lines.append("")
    lines.append("    // Relationships")
    for src, dst in edges:
        lines.append(f"    {src} -> {dst};")

    # Add legend
    lines.append("")
    lines.append("    // Legend")
    lines.append("    subgraph cluster_legend {")
    lines.append('        label="Legend";')
    lines.append('        legend_main [label="Main Launch", fillcolor="#4A90D9"];')
    lines.append('        legend_sub [label="Subsystem", fillcolor="#90D94A"];')
    lines.append('        legend_inc [label="Include", fillcolor="#D9D94A"];')
    lines.append('        legend_cont [label="Container", shape=cylinder, fillcolor="#D94A90"];')
    lines.append("    }")

    lines.append("}")

    with open(output_file, 'w') as f:
        f.write("\n".join(lines))

    print(f"Generated: {output_file}")
    print(f"To create PNG: dot -Tpng {output_file} -o launch_structure.png")
    print(f"To create SVG: dot -Tsvg {output_file} -o launch_structure.svg")


def print_tree(launch_dir: str):
    """Print ASCII tree of launch structure."""
    print("\n=== Launch File Structure ===\n")

    launch_files = sorted(Path(launch_dir).rglob("*.launch.py"))

    for lf in launch_files:
        rel_path = lf.relative_to(launch_dir)
        depth = len(rel_path.parts) - 1
        indent = "  " * depth
        prefix = "├── " if depth > 0 else ""

        containers = find_containers(str(lf))
        container_str = f" [{', '.join(containers)}]" if containers else ""

        print(f"{indent}{prefix}{lf.name}{container_str}")

        includes = find_includes(str(lf))
        for inc in includes:
            inc_name = Path(inc).name
            print(f"{indent}  └─> {inc_name}")


if __name__ == "__main__":
    script_dir = os.path.dirname(os.path.realpath(__file__))
    launch_dir = os.path.join(script_dir, "..", "launch")

    print_tree(launch_dir)
    print()
    generate_dot(launch_dir)
