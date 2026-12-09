import math

def haversine_km(lat1, lon1, lat2, lon2):
    """Calculate haversine distance in kilometers."""
    R = 6371.0
    la1, la2 = math.radians(lat1), math.radians(lat2)
    dla = la2 - la1
    dlo = math.radians(lon2 - lon1)
    a = math.sin(dla/2)**2 + math.cos(la1)*math.cos(la2)*math.sin(dlo/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

def distance(coord1, coord2):
    """
    Calculate distance between two coordinates.
    For lat/lon coordinates (OSM nodes), uses haversine.
    For planar coordinates, uses euclidean distance.
    """
    lat1, lon1 = coord1
    lat2, lon2 = coord2
    
    # If coordinates are in lat/lon range, use haversine
    if -90 <= lat1 <= 90 and -180 <= lon1 <= 180:
        return haversine_km(lat1, lon1, lat2, lon2)
    else:
        # Euclidean distance for planar coordinates
        return math.sqrt((lat1 - lat2)**2 + (lon1 - lon2)**2)

def IDAS_search(graph, start, goal, node_coords=None, speed_kmh=60.0):
    """
    IDA* search that works with time-based graphs.
    
    Args:
        graph: dict of node -> [(neighbor, time_cost), ...]
        start: start node
        goal: goal node or list of goal nodes
        node_coords: dict of node -> (lat, lon) for heuristic
        speed_kmh: speed for converting distance to time (default 60 km/h)
    
    Returns:
        (path, nodes_created) tuple, or (None, nodes_created) if no path found
    """
    # Support both single goal and multiple goals
    goals = goal if isinstance(goal, (list, set)) else [goal]
    goals_set = set(goals)
    
    nodes_created = [1]  # Count the start node

    def dfs(path, g, bound):
        node = path[-1]
        
        # Use minimum heuristic to any goal (converted to time in minutes)
        h = 0
        if node_coords:
            # Calculate distance-based heuristic and convert to time
            dist_km = min(distance(node_coords[node], node_coords[goal_node]) 
                         for goal_node in goals_set if goal_node in node_coords)
            # Convert km to minutes: (km / km/h) * 60 min/h
            h = (dist_km / speed_kmh) * 60.0
        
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

    # Initial bound is heuristic from start to goal (in time)
    bound = 0
    if node_coords:
        dist_km = min(distance(node_coords[start], node_coords[goal_node]) 
                     for goal_node in goals_set if goal_node in node_coords)
        bound = (dist_km / speed_kmh) * 60.0  # Convert to minutes

    while True:
        t, result = dfs([start], 0, bound)
        if result:
            return result, nodes_created[0]
        if t == float('inf'):
            return None, nodes_created[0]
        bound = t
