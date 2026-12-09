import math
import heapq

def distance(coord1, coord2):
    x1, y1 = coord1
    x2, y2 = coord2
    return math.sqrt((x1 - x2)**2 + (y1 - y2)**2)

def AS_search(graph, start, goal, node_coords=None):
    goals = goal if isinstance(goal, (list, set)) else [goal]
    goals_set = set(goals)
    
    frontier = []
    counter = 0  # For chronological tie-breaking (FIFO)

    heapq.heappush(frontier, (0, counter, start, [start], 0, 0))
    counter += 1
    visited = {}
    nodes_created = 1  # Count the start node

    while frontier:
        f, cnt, node, path, g, h = heapq.heappop(frontier)

        if node in goals_set:
            return path, nodes_created

        if node in visited and visited[node] <= g:
            continue
        visited[node] = g

        for neighbor, edge_cost in graph.get(node, []):
            g_new = g + edge_cost
            # Compute heuristic (minimum to any goal)
            h_new = 0
            if node_coords:
                h_new = min(distance(node_coords[neighbor], node_coords[goal_node]) 
                           for goal_node in goals_set if goal_node in node_coords)
            f_new = g_new + h_new

            # Push with (f, counter) for chronological tie-breaking (FIFO)
            heapq.heappush(frontier, (f_new, counter, neighbor, path + [neighbor], g_new, h_new))
            nodes_created += 1  # Count when ADDED to frontier (generated)
            counter += 1

    return None, nodes_created
