import math
import heapq

def distance(coord1, coord2):
    """Compute Euclidean distance between two (x, y) coordinates."""
    x1, y1 = coord1
    x2, y2 = coord2
    return math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2)

def GBFS_search(graph, start, goals, node_coords=None):
    """Greedy Best-First Search (GBFS) with Euclidean heuristic."""
    
    # Allow both single and multiple goals
    goals = sorted(goals) if isinstance(goals, (list, set)) else [goals]
    goals_set = set(goals)

    # Priority queue: (heuristic, counter, node, path)
    # Tie-breaking: chronological order (FIFO)
    frontier = []
    counter = 0
    heapq.heappush(frontier, (0, counter, start, [start]))
    counter += 1

    visited = set()
    nodes_created = 1  # Count the start node

    while frontier:
        h_val, cnt, node, path = heapq.heappop(frontier)

        # Check if goal reached BEFORE marking as visited
        if node in goals_set:
            return path, nodes_created

        # Skip if already visited (but still counted when added to frontier)
        if node in visited:
            continue
        visited.add(node)

        # Sort neighbors by ascending node ID (for deterministic expansion)
        neighbors_with_weights = graph.get(node, [])
        neighbors = sorted([n for n, _ in neighbors_with_weights])

        for neighbor in neighbors:
            if neighbor not in visited:
                # Compute heuristic: min distance to any goal
                if node_coords:
                    h = min(
                        distance(node_coords[neighbor], node_coords[g])
                        for g in goals_set if g in node_coords
                    )
                else:
                    h = 0  # Default if no coordinates

                # Push into frontier with chronological tie-breaking (FIFO)
                heapq.heappush(frontier, (h, counter, neighbor, path + [neighbor]))
                nodes_created += 1  # Count when ADDED to frontier (generated)
                counter += 1

    # No goal found
    return None, nodes_created
