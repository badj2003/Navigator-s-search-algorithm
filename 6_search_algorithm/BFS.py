from collections import deque

def BFS_search(graph, start, goal):
    goals = goal if isinstance(goal, (list, set)) else [goal]
    goals_set = set(goals)
    
    queue = deque([(start, [start])])
    visited = set()  # only nodes that have been popped
    nodes_created = 1  # count start node

    while queue:
        node, path = queue.popleft()
        
        # Check if goal BEFORE marking as visited
        if node in goals_set:
            return path, nodes_created
            
        # Skip if already popped (but still count it as created when added to queue)
        if node in visited:
            continue
            
        visited.add(node)

        neighbors_with_weights = graph.get(node, [])
        neighbors = sorted([n for n, w in neighbors_with_weights])

        for neighbor in neighbors:
            # Only skip if the neighbor has already been popped
            if neighbor not in visited:
                queue.append((neighbor, path + [neighbor]))
                nodes_created += 1

    return None, nodes_created
