
def DFS_search(graph, start, goal):
    """
    Perform Depth-First Search (DFS) to find one path from start to goal.
    Returns: (path, number_of_nodes_created)
    """
    # Support both single goal and multiple goals
    goals = goal if isinstance(goal, (list, set)) else [goal]
    goals_set = set(goals)
    
    stack = [(start, [start])]
    visited = set()
    nodes_created = 1  # Count the start node

    while stack:
        node, path = stack.pop()
        
        # Check if goal BEFORE marking as visited
        if node in goals_set:
            return path, nodes_created
            
        # Skip if already visited (but still counted when added to stack)
        if node in visited:
            continue
            
        visited.add(node)

        # Sort neighbors in ascending order, then reverse for DFS stack behavior
        # This ensures when popping from stack, we get smallest node first
        # Extract just node IDs (graph now stores (neighbor, weight) tuples)
        neighbors_with_weights = graph.get(node, [])
        neighbors = sorted([n for n, w in neighbors_with_weights], reverse=True)
        for neighbor in neighbors: 
            if neighbor not in visited:
                stack.append((neighbor, path + [neighbor]))
                nodes_created += 1  # Count when ADDED to stack (generated)

    return None, nodes_created
