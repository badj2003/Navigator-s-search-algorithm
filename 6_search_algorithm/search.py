# search.py
import sys
import os
import time
import tracemalloc
from DFS import DFS_search
from BFS import BFS_search
from GBFS import GBFS_search
from AS import AS_search
from IDDFS import IDDFS_search
from IDAS import IDAS_search


def parse_input(file_path):
    nodes = {}
    edges = []
    origin = None
    destinations = []

    with open(file_path, 'r') as f:
        lines = [line.strip() for line in f if line.strip()]

    mode = None
    for line in lines:
        if line.startswith('Nodes:'):
            mode = 'nodes'
            continue
        elif line.startswith('Edges:'):
            mode = 'edges'
            continue
        elif line.startswith('Origin:'):
            mode = 'origin'
            continue
        elif line.startswith('Destinations:'):
            mode = 'destinations'
            continue

        if mode == 'nodes':
            node_id, coords = line.split(':')
            node_id = int(node_id.strip())
            coords = coords.strip().replace('(', '').replace(')', '')
            x, y = map(float, coords.split(','))
            nodes[node_id] = (x, y)
        elif mode == 'edges':
            parts = line.replace('(', '').replace(')', '').replace(':', ',').split(',')
            a, b, w = map(int, parts)
            edges.append((a, b, w))
        elif mode == 'origin':
            origin = int(line.strip())
        elif mode == 'destinations':
            destinations = [int(x.strip()) for x in line.split(';')]

    # Build adjacency list (directed graph) with edge weights
    graph = {}
    for a, b, w in edges:
        graph.setdefault(a, []).append((b, w))  # Store (neighbor, weight)
        # Removed: graph.setdefault(b, []).append(a)  - Graph is directed

    return graph, nodes, origin, destinations


def format_path_with_coords(path, node_coords):
    if not path:
        return "No path found"
    parts = []
    for node in path:
        if node in node_coords:
            x, y = node_coords[node]
            parts.append(f"{node} ({int(x)},{int(y)})")
        else:
            parts.append(str(node))
    return " -> ".join(parts)


def run_test_case(input_file, algorithm_name, algorithm_func):
    graph, node_coords, origin, destinations = parse_input(input_file)
    
    # Start memory tracking
    tracemalloc.start()
    
    # Time the algorithm execution only
    start_time = time.perf_counter()
    
    # Run search once with all destinations
    if algorithm_name in ["AS", "GBFS", "IDAS"]:
        path, explored_nodes = algorithm_func(graph, origin, destinations, node_coords)
    else:
        path, explored_nodes = algorithm_func(graph, origin, destinations)
    
    # Stop timing
    elapsed_ms = (time.perf_counter() - start_time) * 1000.0
    
    # Get peak memory usage (in KB)
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    memory_kb = peak / 1024  # Convert to KB

    if path:
        # Find which goal was reached
        reached_goal = path[-1]
        print(f"\n{input_file} {algorithm_name}")
        print(f"{reached_goal} {explored_nodes}")
        print(f"{format_path_with_coords(path, node_coords)}")
        # Hidden metrics for run_tests.py (write to temp file)
        try:
            with open('.metrics_temp', 'w') as f:
                f.write(f"##METRICS## {elapsed_ms:.4f} {memory_kb:.4f}\n")
        except:
            pass
    else:
        # No destination reachable
        print(f"\n{input_file} {algorithm_name}")
        print("No reachable destination 0")
        print("No path found")
        # Hidden metrics for run_tests.py (write to temp file)
        try:
            with open('.metrics_temp', 'w') as f:
                f.write(f"##METRICS## {elapsed_ms:.4f} {memory_kb:.4f}\n")
        except:
            pass

def main():
    if len(sys.argv) < 3:
        print("Usage: python search.py <input_file> <algorithm>")
        print("Example: python search.py input.txt DFS")
        sys.exit(1)

    input_file = sys.argv[1]
    algorithm = sys.argv[2].upper()

    search_functions = {
        'DFS': DFS_search,
        'BFS': BFS_search,
        'GBFS': GBFS_search,
        'AS': AS_search,
        'IDDFS': IDDFS_search,
        'IDAS': IDAS_search
    }

    if algorithm not in search_functions:
        print(f"Unknown algorithm: {algorithm}")
        print("Available algorithms:", ", ".join(search_functions.keys()))
        sys.exit(1)

    run_test_case(input_file, algorithm, search_functions[algorithm])


if __name__ == "__main__":
    main()
