#!/usr/bin/env python3
# Copyright 2024 Glauca
# SPDX-License-Identifier: Apache-2.0

"""
Launch file structure visualizer (No Graphviz required).
Generates a Mermaid.js Markdown file of launch file hierarchy.

Usage:
    python3 visualize_launch_mermaid.py
    # Then open launch_structure.md in VS Code (Preview) or GitHub.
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


def generate_mermaid(launch_dir: str, output_file: str = "launch_structure.md"):
    """Generate Mermaid Markdown file from launch directory."""

    # Mermaid header
    lines = [
        "# Launch File Structure",
        "",
        "```mermaid",
        "graph TD;",
        "    %% Styles",
        "    classDef main fill:#4A90D9,stroke:#333,stroke-width:2px,color:white;",
        "    classDef sub fill:#90D94A,stroke:#333,stroke-width:2px,color:black;",
        "    classDef inc fill:#D9D94A,stroke:#333,stroke-width:2px,color:black;",
        "    classDef container fill:#D94A90,stroke:#333,stroke-width:2px,color:white,shape:cyl;",
        ""
    ]

    launch_files = list(Path(launch_dir).rglob("*.launch.py"))

    if not launch_files:
        print(f"No .launch.py files found in {launch_dir}")
        return

    edges = []
    containers_map = {}

    # 1. Nodes definition
    for lf in launch_files:
        rel_path = lf.relative_to(launch_dir)
        # Create a safe ID for Mermaid
        node_id = str(rel_path).replace("/", "_").replace(".", "_").replace("-", "_")
        label = lf.name

        # Determine class based on path
        if "subsystems" in str(rel_path):
            css_class = "sub"
        elif "include" in str(rel_path):
            css_class = "inc"
        else:
            css_class = "main"

        lines.append(f'    {node_id}["{label}"]:::{css_class};')

        # Find includes (Edges)
        includes = find_includes(str(lf))
        for inc in includes:
            inc_name = Path(inc).name
            inc_id = inc_name.replace(".", "_").replace("-", "_")
            edges.append((node_id, inc_id))

        # Find containers
        containers = find_containers(str(lf))
        containers_map[node_id] = containers

    lines.append("")

    # 2. Containers definition
    for file_id, containers in containers_map.items():
        for container in containers:
            container_id = container.replace("-", "_")
            # Cylinder shape in Mermaid is tricky with class, using standard box with specific color
            # Or use subgraph if strictly nested, but linking is safer here
            lines.append(f'    {container_id}[("Container: {container}")]:::container;')
            edges.append((file_id, container_id))

    lines.append("")

    # 3. Edges definition
    for src, dst in edges:
        lines.append(f"    {src} --> {dst};")

    lines.append("```")
    lines.append("")
    lines.append("**Legend:**")
    lines.append("* <span style='background:#4A90D9; color:white; padding:2px 5px;'>Blue</span>: Main Launch Files")
    lines.append("* <span style='background:#90D94A; color:black; padding:2px 5px;'>Green</span>: Subsystems")
    lines.append("* <span style='background:#D9D94A; color:black; padding:2px 5px;'>Yellow</span>: Includes")
    lines.append("* <span style='background:#D94A90; color:white; padding:2px 5px;'>Pink</span>: Containers")

    # Write File
    with open(output_file, 'w') as f:
        f.write("\n".join(lines))

    print(f"Successfully generated: {output_file}")
    print("-" * 40)
    print("To view the diagram:")
    print("1. Open this file in VS Code.")
    print("2. Press 'Ctrl + Shift + V' (or Cmd+Shift+V) to open the Markdown Preview.")
    print("   (Ensure you have the 'Markdown Preview Mermaid Support' extension installed if it doesn't render)")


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
        container_str = f" [Container: {', '.join(containers)}]" if containers else ""

        print(f"{indent}{prefix}{lf.name}{container_str}")

        includes = find_includes(str(lf))
        for inc in includes:
            inc_name = Path(inc).name
            print(f"{indent}  └─> {inc_name}")


if __name__ == "__main__":
    script_dir = os.path.dirname(os.path.realpath(__file__))
    # Adjust directory as needed
    launch_dir = os.path.join(script_dir, "..", "launch")

    if not os.path.exists(launch_dir):
        launch_dir = os.getcwd()

    print(f"Scanning directory: {launch_dir}")
    print_tree(launch_dir)
    print()
    generate_mermaid(launch_dir)
