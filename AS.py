import math
import heapq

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

def AS_search(graph, start, goal, node_coords=None, speed_kmh=60.0):
    """
    A* search that works with time-based graphs.
    
    Args:
        graph: dict of node -> [(neighbor, time_cost), ...]
        start: start node
        goal: goal node or list of goal nodes
        node_coords: dict of node -> (lat, lon) for heuristic
        speed_kmh: speed for converting distance to time (default 60 km/h)
    
    Returns:
        (path, nodes_created) tuple, or (None, nodes_created) if no path found
    """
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
            # Compute heuristic (minimum to any goal) - convert distance to time
            h_new = 0
            if node_coords and neighbor in node_coords:
                dist_km = min(distance(node_coords[neighbor], node_coords[goal_node]) 
                             for goal_node in goals_set if goal_node in node_coords)
                # Convert km to minutes: (km / km/h) * 60 min/h
                h_new = (dist_km / speed_kmh) * 60.0
            f_new = g_new + h_new

            # Push with (f, counter) for chronological tie-breaking (FIFO)
            heapq.heappush(frontier, (f_new, counter, neighbor, path + [neighbor], g_new, h_new))
            nodes_created += 1  # Count when ADDED to frontier (generated)
            counter += 1

    return None, nodes_created
