
def depth_limited_search(graph, node, goals_set, limit, path, nodes_created):
    """
    Depth-limited search helper for IDDFS.
    Counts nodes when generated (added to recursion).
    """
    # Check if goal
    if node in goals_set:
        return path
    
    if limit <= 0:
        return None
    
    # Get neighbors and sort by node ID for tie-breaking
    neighbors_with_weights = graph.get(node, [])
    neighbors = sorted([n for n, w in neighbors_with_weights])
    
    for neighbor in neighbors:
        # Prevent cycles: don't revisit nodes already in the current path
        if neighbor not in path:
            nodes_created[0] += 1  # Count when GENERATED
            result = depth_limited_search(graph, neighbor, goals_set, limit - 1, 
                                         path + [neighbor], nodes_created)
            if result:
                return result
    return None


def IDDFS_search(graph, start, goal, max_depth=50):
    # Support both single goal and multiple goals
    goals = goal if isinstance(goal, (list, set)) else [goal]
    goals_set = set(goals)
    
    nodes_created = [1]  # Count the start node
    
    for depth in range(max_depth):
        path = depth_limited_search(graph, start, goals_set, depth, [start], nodes_created)
        if path:
            return path, nodes_created[0]
    
    return None, nodes_created[0]
