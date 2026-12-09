"""
Intersection Graph Builder for Part A Integration

This module implements the requirement from Assignment 2B Task 4:
"Integrate Part A of Assignment 2 with the ICS to replace the nodes by the 
intersections, the cost of each edge by the travel time..."

Instead of using the 15 heritage landmarks as graph nodes, this uses the 
actual OSM road intersections as nodes, with heritage landmarks mapped to 
their nearest intersections.
"""

import math
from visualize_assignment_folium_roads_knearest import (
    load_osm_graph,
    k_nearest_graph_nodes,
    haversine_km
)


def build_intersection_graph_with_travel_time(osm_nodes, osm_graph, 
                                              nodes, ways, meta, 
                                              accidents, 
                                              speed_kmh=60.0):
    """
    Build a graph where:
    - Nodes are OSM intersections (not heritage landmarks)
    - Edge weights are travel times in minutes
    - Travel times incorporate accident delays
    
    Args:
        osm_nodes: dict of OSM node_id -> (lat, lon)
        osm_graph: dict of OSM node_id -> [(neighbor_id, distance_km), ...]
        nodes: dict of heritage landmark id -> {lat, lon, label}
        ways: list of heritage ways (used for accident info)
        meta: metadata dict with accident_multiplier
        accidents: dict of way_id -> severity ('none'|'minor'|'moderate'|'severe')
        speed_kmh: base speed in km/h (default 60 as per assignment)
    
    Returns:
        tuple: (
            intersection_graph: dict of osm_node_id -> [(neighbor_id, time_minutes), ...],
            node_coords: dict of osm_node_id -> (lat, lon),
            landmark_to_intersections: dict of heritage_id -> [osm_node_ids]
        )
    """
    # Severity multipliers as per assignment
    SEVERITY_FACTORS = {
        "none": 1.0,
        "minor": 1.2,
        "moderate": 1.5,
        "severe": 2.0,
    }
    
    accident_multiplier = meta.get("accident_multiplier", 1.0)
    
    # Build a map of which OSM edges are affected by accidents
    # We need to identify OSM edges that correspond to heritage ways with accidents
    affected_osm_edges = {}  # (osm_from, osm_to) -> multiplier
    
    # For each heritage way that has an accident, find corresponding OSM path
    for way in ways:
        way_id = way["way_id"]
        severity = accidents.get(way_id, "none")
        
        if severity != "none":
            # This heritage edge has an accident
            from_id = way["from"]
            to_id = way["to"]
            
            # Get OSM nodes near these heritage landmarks
            from_lat = nodes[from_id]["lat"]
            from_lon = nodes[from_id]["lon"]
            to_lat = nodes[to_id]["lat"]
            to_lon = nodes[to_id]["lon"]
            
            from_osm_candidates = k_nearest_graph_nodes(from_lat, from_lon, osm_nodes, osm_graph, k=3)
            to_osm_candidates = k_nearest_graph_nodes(to_lat, to_lon, osm_nodes, osm_graph, k=3)
            
            # Mark OSM edges between these candidates as affected
            factor = SEVERITY_FACTORS.get(severity, 1.0)
            if severity != "none":
                time_multiplier = factor * accident_multiplier
            else:
                time_multiplier = 1.0
            
            for from_osm in from_osm_candidates:
                for to_osm in to_osm_candidates:
                    affected_osm_edges[(from_osm, to_osm)] = time_multiplier
                    # Also mark reverse if it exists in graph
                    affected_osm_edges[(to_osm, from_osm)] = time_multiplier
    
    # Build intersection graph with travel times
    intersection_graph = {}
    
    for osm_node, neighbors in osm_graph.items():
        intersection_graph[osm_node] = []
        
        for neighbor, dist_km in neighbors:
            # Base travel time at speed_kmh
            base_time_minutes = (dist_km / speed_kmh) * 60.0
            
            # Apply accident multiplier if this edge is affected
            multiplier = affected_osm_edges.get((osm_node, neighbor), 1.0)
            travel_time = base_time_minutes * multiplier
            
            intersection_graph[osm_node].append((neighbor, travel_time))
    
    # Create node coordinates dict for heuristic calculation
    node_coords = {nid: (lat, lon) for nid, (lat, lon) in osm_nodes.items()}
    
    # Map heritage landmarks to nearby intersections (k=5 for robustness)
    landmark_to_intersections = {}
    for landmark_id, info in nodes.items():
        candidates = k_nearest_graph_nodes(
            info["lat"], info["lon"], 
            osm_nodes, intersection_graph, k=5
        )
        landmark_to_intersections[landmark_id] = candidates
    
    return intersection_graph, node_coords, landmark_to_intersections


def find_paths_on_intersection_graph(intersection_graph, node_coords,
                                     landmark_to_intersections,
                                     start_landmark, goal_landmark,
                                     search_algorithm="astar",
                                     k_paths=5):
    """
    Find top-k paths between two heritage landmarks using the intersection graph.
    
    This implements the Part A requirement: search runs on intersection nodes,
    not on the 15 heritage landmarks directly.
    
    Args:
        intersection_graph: dict of osm_node -> [(neighbor, time), ...]
        node_coords: dict of osm_node -> (lat, lon)
        landmark_to_intersections: dict of landmark_id -> [osm_node_ids]
        start_landmark: heritage landmark ID (string)
        goal_landmark: heritage landmark ID (string)
        search_algorithm: "astar" or "idastar"
        k_paths: number of paths to find
    
    Returns:
        list of (path, total_time) tuples, where path is list of OSM node IDs
    """
    from AS import AS_search
    from IDAS import IDAS_search
    
    # Get candidate intersections for start and goal
    start_intersections = landmark_to_intersections.get(start_landmark, [])
    goal_intersections = landmark_to_intersections.get(goal_landmark, [])
    
    if not start_intersections or not goal_intersections:
        return []
    
    # Collect all paths from any start intersection to any goal intersection
    all_paths = []
    
    for start_osm in start_intersections[:3]:  # Try top 3 start points
        for goal_osm in goal_intersections[:3]:  # Try top 3 goal points
            if search_algorithm == "astar":
                result = AS_search(intersection_graph, start_osm, goal_osm, node_coords)
            else:  # idastar
                result = IDAS_search(intersection_graph, start_osm, goal_osm, node_coords)
            
            if result and result[0]:
                path = result[0]
                # Calculate total time
                total_time = calculate_path_time(path, intersection_graph)
                all_paths.append((path, total_time))
    
    # Sort by time and return top k unique paths
    all_paths.sort(key=lambda x: x[1])
    
    # Remove duplicate paths (same sequence of nodes)
    unique_paths = []
    seen_paths = set()
    for path, time in all_paths:
        path_key = tuple(path)
        if path_key not in seen_paths:
            seen_paths.add(path_key)
            unique_paths.append((path, time))
            if len(unique_paths) >= k_paths:
                break
    
    return unique_paths


def calculate_path_time(path, graph):
    """Calculate total travel time for a path in minutes."""
    if not path or len(path) < 2:
        return 0.0
    
    total_time = 0.0
    for i in range(len(path) - 1):
        current = path[i]
        next_node = path[i + 1]
        
        # Find edge cost
        for neighbor, time in graph.get(current, []):
            if neighbor == next_node:
                total_time += time
                break
    
    return total_time


def heuristic_distance_minutes(coord1, coord2, speed_kmh=60.0):
    """
    Straight-line heuristic in minutes using haversine distance.
    At 60 km/h: 1 km ≈ 1 minute
    """
    lat1, lon1 = coord1
    lat2, lon2 = coord2
    dist_km = haversine_km(lat1, lon1, lat2, lon2)
    return (dist_km / speed_kmh) * 60.0  # Convert to minutes


if __name__ == "__main__":
    # Test the intersection graph builder
    from visualize_assignment_folium_roads_knearest import parse_assignment_file
    
    print("Testing intersection graph builder...")
    
    # Load data
    nodes, ways, cameras, meta = parse_assignment_file("heritage_assignment_15_time_asymmetric-1.txt")
    osm_nodes, osm_graph = load_osm_graph("map.osm")
    
    print(f"Loaded {len(nodes)} heritage landmarks")
    print(f"Loaded {len(osm_nodes)} OSM nodes (intersections)")
    print(f"OSM graph has {sum(len(v) for v in osm_graph.values())} edges")
    
    # Build intersection graph
    accidents = {}  # No accidents for this test
    int_graph, coords, landmark_map = build_intersection_graph_with_travel_time(
        osm_nodes, osm_graph, nodes, ways, meta, accidents
    )
    
    print(f"\nIntersection graph built:")
    print(f"  {len(int_graph)} intersection nodes")
    print(f"  {sum(len(v) for v in int_graph.values())} directed edges")
    
    print("\nLandmark to intersection mapping:")
    for lid, osm_list in sorted(landmark_map.items(), key=lambda x: int(x[0])):
        print(f"  Landmark {lid} ({nodes[lid]['label']}): {len(osm_list)} candidate intersections")
    
    print("\nTest complete!")
