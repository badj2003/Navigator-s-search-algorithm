
import math

def distance(coord1, coord2):
    x1, y1 = coord1
    x2, y2 = coord2
    return math.sqrt((x1 - x2)**2 + (y1 - y2)**2)

def IDAS_search(graph, start, goal, node_coords=None):
    # Support both single goal and multiple goals
    goals = goal if isinstance(goal, (list, set)) else [goal]
    goals_set = set(goals)
    
    nodes_created = [1]  # Count the start node

    def dfs(path, g, bound):
        node = path[-1]
        
        # Use minimum heuristic to any goal
        h = 0
        if node_coords:
            h = min(distance(node_coords[node], node_coords[goal_node]) 
                   for goal_node in goals_set if goal_node in node_coords)
        f = g + h

        if f > bound:
            return f, None
        if node in goals_set:
            return f, path

        min_threshold = float('inf')
        # Get neighbors with their edge costs
        neighbors_with_weights = graph.get(node, [])
        # Sort by node ID for tie-breaking
        neighbors_sorted = sorted(neighbors_with_weights, key=lambda x: x[0])
        
        for neighbor, edge_cost in neighbors_sorted:
            if neighbor not in path:  # Prevent cycles in same path
                nodes_created[0] += 1  # Count when GENERATED (added to recursion)
                t, result = dfs(path + [neighbor], g + edge_cost, bound)
                if result:
                    return t, result
                if t < min_threshold:
                    min_threshold = t
        return min_threshold, None

    bound = 0
    if node_coords:
        bound = min(distance(node_coords[start], node_coords[goal_node]) 
                   for goal_node in goals_set if goal_node in node_coords)

    while True:
        t, result = dfs([start], 0, bound)
        if result:
            return result, nodes_created[0]
        if t == float('inf'):
            return None, nodes_created[0]
        bound = t
