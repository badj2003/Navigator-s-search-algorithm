import sys
import math
import folium
import xml.etree.ElementTree as ET
import heapq

###############################################################################
# 1. Parse assignment file (6-column WAYS: time in minutes, directed edges)
###############################################################################

def split_csv_allow_commas(line, min_fields):
    parts = []
    buf = []
    depth = 0
    for ch in line:
        if ch == '(':
            depth += 1
            buf.append(ch)
        elif ch == ')':
            depth = max(depth - 1, 0)
            buf.append(ch)
        elif ch == ',':
            if depth == 0:
                parts.append("".join(buf).strip())
                buf = []
            else:
                buf.append(ch)
        else:
            buf.append(ch)
    if buf:
        parts.append("".join(buf).strip())
    if len(parts) < min_fields:
        raise ValueError(f"Line '{line}' parsed into too few fields: {parts}")
    return parts


def parse_assignment_file(path):
    section = None
    nodes = {}
    ways = []
    cameras = {}
    meta = {"start": None, "goals": [], "accident_multiplier": None}

    def is_header(line):
        return line.startswith("[") and line.endswith("]")

    def ignore(line):
        return (not line.strip()) or line.strip().startswith("#")

    with open(path, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if ignore(line):
                continue
            if is_header(line):
                section = line.upper()
                continue

            if section == "[NODES]":
                p = split_csv_allow_commas(line, 4)
                nid, lat, lon, label = p[0], float(p[1]), float(p[2]), p[3]
                nodes[nid] = {"lat": lat, "lon": lon, "label": label}

            elif section == "[WAYS]":
                # way_id,from_node,to_node,road_name,highway_type,travel_time_min
                p = split_csv_allow_commas(line, 6)
                ways.append({
                    "way_id": p[0],
                    "from": p[1],
                    "to": p[2],
                    "road_name": p[3],
                    "highway_type": p[4],
                    "time_min": float(p[5]),
                })

            elif section == "[CAMERAS]":
                p = split_csv_allow_commas(line, 2)
                cameras[p[0]] = p[1]

            elif section == "[META]":
                p = [x.strip() for x in line.split(",")]
                key = p[0].upper()
                if key == "START":
                    meta["start"] = p[1]
                elif key == "GOAL":
                    meta["goals"] = p[1:]
                elif key == "ACCIDENT_MULTIPLIER":
                    meta["accident_multiplier"] = float(p[1])

    return nodes, ways, cameras, meta

###############################################################################
# 2. Load map.osm into a road graph
###############################################################################

def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    la1, la2 = math.radians(lat1), math.radians(lat2)
    dla = la2 - la1
    dlo = math.radians(lon2 - lon1)
    a = math.sin(dla/2)**2 + math.cos(la1)*math.cos(la2)*math.sin(dlo/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))


def load_osm_graph(osm_path):
    """
    Load OSM data and build a directed graph respecting one-way streets.
    Filters out pedestrian-only, bicycle-only, and restricted access roads.
    """
    tree = ET.parse(osm_path)
    root = tree.getroot()

    osm_nodes = {}
    # Optional: store node -> tags or degrees later if needed
    for n in root.findall("node"):
        nid = n.attrib["id"]
        lat = float(n.attrib["lat"])
        lon = float(n.attrib["lon"])
        osm_nodes[nid] = (lat, lon)

    graph = {nid: [] for nid in osm_nodes}

    # Track one-way violations for debugging
    oneway_count = {"forward": 0, "reverse": 0, "bidirectional": 0, "skipped": 0}

    for w in root.findall("way"):
        nd_refs = [nd.attrib["ref"] for nd in w.findall("nd")]
        tags = {t.attrib.get("k"): t.attrib.get("v") for t in w.findall("tag")}
        
        if "highway" not in tags:
            continue
        
        highway_type = tags.get("highway", "").lower()
        
        # Skip pedestrian-only, cycleway, footway, steps, etc. (not for cars)
        non_car_types = {
            "pedestrian", "footway", "cycleway", "path", "bridleway",
            "steps", "corridor", "track", "service"
        }
        if highway_type in non_car_types:
            oneway_count["skipped"] += 1
            continue
        
        # Check access restrictions
        access = tags.get("access", "").lower()
        motor_vehicle = tags.get("motor_vehicle", "").lower()
        vehicle = tags.get("vehicle", "").lower()
        
        # Skip if explicitly denied access for vehicles
        if access in {"no", "private", "customers", "delivery"} or \
           motor_vehicle in {"no", "private"} or \
           vehicle in {"no", "private"}:
            oneway_count["skipped"] += 1
            continue

        # Respect one-way indications
        oneway = tags.get("oneway", "").lower()
        junction = tags.get("junction", "").lower()
        
        # Determine directionality
        forward_only = False
        reverse_only = False
        
        # Check various one-way indicators
        if oneway in {"yes", "1", "true"}:
            forward_only = True
            oneway_count["forward"] += 1
        elif oneway == "-1":
            reverse_only = True
            oneway_count["reverse"] += 1
        elif oneway == "reversible":
            # Reversible lanes - treat as bidirectional for simplicity
            oneway_count["bidirectional"] += 1
        elif junction == "roundabout" or junction == "circular":
            # Roundabouts are typically one-way in the direction of node order
            forward_only = True
            oneway_count["forward"] += 1
        else:
            # Bidirectional by default
            oneway_count["bidirectional"] += 1

        # Build edges
        for i in range(len(nd_refs) - 1):
            a, b = nd_refs[i], nd_refs[i+1]
            if a in osm_nodes and b in osm_nodes:
                lat1, lon1 = osm_nodes[a]
                lat2, lon2 = osm_nodes[b]
                dist = haversine_km(lat1, lon1, lat2, lon2)

                # Add forward edge (a -> b) unless reverse-only
                if not reverse_only:
                    graph[a].append((b, dist))
                
                # Add reverse edge (b -> a) unless forward-only
                if not forward_only:
                    graph[b].append((a, dist))

    # Remove isolated nodes
    isolated = [nid for nid, nbrs in graph.items() if len(nbrs) == 0]
    for nid in isolated:
        del graph[nid]

    # Print statistics
    print(f"[OSM] Loaded graph with {len(graph)} connected nodes")
    print(f"[OSM] One-way streets: {oneway_count['forward']} forward, {oneway_count['reverse']} reverse")
    print(f"[OSM] Bidirectional streets: {oneway_count['bidirectional']}")
    print(f"[OSM] Skipped non-car roads: {oneway_count['skipped']}")

    return osm_nodes, graph

###############################################################################
# 3. K-nearest snapping
###############################################################################

def k_nearest_graph_nodes(lat, lon, osm_nodes, graph, k=5):
    """
    Return up to k nearby OSM nodes that are *also* reasonably well connected.

    We rank by (distance, -degree) so we prefer:
      - closer nodes
      - with higher degree in the road graph (less likely to be dead ends)
    """
    candidates = []
    for nid, (nlat, nlon) in osm_nodes.items():
        # Must actually appear in the road graph (not an isolated node)
        if nid not in graph:
            continue
        d_lat = lat - nlat
        d_lon = lon - nlon
        d2 = d_lat * d_lat + d_lon * d_lon
        degree = len(graph.get(nid, []))
        candidates.append((d2, -degree, nid))

    # Sort by distance first, then by degree (descending via -degree)
    candidates.sort(key=lambda x: (x[0], x[1]))

    return [nid for _, _, nid in candidates[:k]]

###############################################################################
# 4. Dijkstra in road graph
###############################################################################

def dijkstra_path(graph, start_id, goal_id):
    dist = {start_id: 0.0}
    prev = {}
    pq = [(0.0, start_id)]
    visited = set()

    while pq:
        cur_d, cur = heapq.heappop(pq)
        if cur in visited:
            continue
        visited.add(cur)
        if cur == goal_id:
            break

        for nbr, w in graph.get(cur, []):
            nd = cur_d + w
            if nbr not in dist or nd < dist[nbr]:
                dist[nbr] = nd
                prev[nbr] = cur
                heapq.heappush(pq, (nd, nbr))

    if goal_id not in dist:
        return None

    path = []
    node = goal_id
    while True:
        path.append(node)
        if node == start_id:
            break
        node = prev.get(node)
        if node is None:
            return None
    path.reverse()
    return path


def path_length_km(path, graph):
    if not path or len(path) < 2:
        return 0.0
    total = 0.0
    for a, b in zip(path[:-1], path[1:]):
        for nbr, w in graph.get(a, []):
            if nbr == b:
                total += w
                break
    return total

###############################################################################
# 5. Folium helpers
###############################################################################

def color_for_highway(hwy_type):
    h = (hwy_type or "").lower()
    if h == "primary":
        return "deepskyblue"
    elif h == "secondary":
        return "purple"
    elif h == "tertiary":
        return "darkblue"
    elif h == "service":
        return "slategray"
    else:
        return "white"


def get_map_center(nodes):
    lats = [info["lat"] for info in nodes.values()]
    lons = [info["lon"] for info in nodes.values()]
    return sum(lats)/len(lats), sum(lons)/len(lons)

###############################################################################
# 6. Main visualiser
###############################################################################

def visualize_with_roads(nodes, ways, cameras, meta,
                         osm_nodes, graph,
                         out_html="heritage_map_roads.html",
                         k_snap=5,
                         path_nodes=None,
                         draw_base_graph=True,
                         osm_path=None,  # Best path (OSM intersection nodes)
                         alternate_paths=None):  # List of alternate paths for comparison

    center_lat, center_lon = get_map_center(nodes)
    m = folium.Map(location=[center_lat, center_lon],
                   zoom_start=18,
                   tiles="OpenStreetMap")

    # Precompute snap candidates
    snap_candidates = {}
    for nid, info in nodes.items():
        snap_candidates[nid] = k_nearest_graph_nodes(
            info["lat"], info["lon"], osm_nodes, graph, k=k_snap
        )

    print("[DEBUG] Snap candidates (first 3 per node):")
    for nid, cand in snap_candidates.items():
        print(f"  Node {nid} ({nodes[nid]['label']}): {cand[:3]}")

    # Determine which type of path highlighting to use
    # If osm_path is provided, we're using OSM intersection paths (Part A integration)
    # Otherwise, use the old method with landmark node pairs
    osm_edge_pairs = set()
    path_edge_pairs = set()
    use_osm_overlay = False  # Track if we're using OSM overlay
    
    if osm_path and len(osm_path) >= 2:
        # Build OSM edge pairs for highlighting
        for a, b in zip(osm_path[:-1], osm_path[1:]):
            osm_edge_pairs.add((a, b))
        use_osm_overlay = True  # We'll draw the overlay, so skip way highlighting
        print(f"[DEBUG] Highlighting OSM path with {len(osm_path)} intersections")
    elif path_nodes and len(path_nodes) >= 2:
        # Build landmark node pairs for old method
        for a, b in zip(path_nodes[:-1], path_nodes[1:]):
            path_edge_pairs.add((str(a), str(b)))
        print(f"[DEBUG] Highlighting landmark path: {path_nodes}")

    # Draw each edge following road geometry if possible
    for w in ways:
        way_id = w["way_id"]
        u = w["from"]
        v = w["to"]
        rn = w["road_name"]
        hwy = w["highway_type"]
        time_min = w["time_min"]

        best_path = None
        best_len = None

        for u_osm in snap_candidates[u]:
            for v_osm in snap_candidates[v]:
                path = dijkstra_path(graph, u_osm, v_osm)
                if path is None:
                    continue
                plen = path_length_km(path, graph)
                if best_len is None or plen < best_len:
                    best_len = plen
                    best_path = path

        # If no usable OSM path was found, or the path collapsed to a single
        # node:
        #   - for the full/base graph view, fall back to a straight line
        #   - for the minimal route-only view, skip this edge so we don't
        #     draw unrealistic shortcuts cutting across areas.
        if best_path is None or len(best_path) < 2:
            if draw_base_graph:
                latlngs = [(nodes[u]["lat"], nodes[u]["lon"]),
                           (nodes[v]["lat"], nodes[v]["lon"])]
            else:
                # Skip this edge entirely in route-only mode
                continue
        else:
            latlngs = [(osm_nodes[nid][0], osm_nodes[nid][1]) for nid in best_path]

        is_camera = way_id in cameras
        
        # Check if this edge is on the chosen path
        # For OSM paths: Don't highlight individual ways when using overlay
        # For landmark paths: check landmark node pairs
        on_path = False
        if use_osm_overlay:
            # When using OSM overlay, don't highlight individual way segments
            # The overlay will show the complete path clearly
            on_path = False
        elif osm_edge_pairs and best_path:
            # Legacy: Check if any consecutive pair in best_path is in osm_edge_pairs
            for i in range(len(best_path) - 1):
                if (best_path[i], best_path[i+1]) in osm_edge_pairs:
                    on_path = True
                    break
        else:
            on_path = (u, v) in path_edge_pairs

        if not draw_base_graph and not on_path:
            # Skip non-path edges when only the chosen route should be drawn
            continue

        if on_path:
            # Highlight chosen route segments on top of base graph (if any)
            line_color = "red"
            weight = 7
            dash_array = None
        else:
            if is_camera:
                line_color = "crimson"
                weight = 6
                dash_array = "8,4"
            else:
                line_color = color_for_highway(hwy)
                weight = 5 if hwy in ["primary", "secondary"] else 4
                dash_array = None

        tooltip_text = f"{rn} ({time_min} min)"
        popup_html = (
            f"<b>{rn}</b><br>"
            f"way_id: {way_id}<br>"
            f"type: {hwy}<br>"
            f"time: {time_min} min<br>"
        )
        if is_camera:
            popup_html += "<b>CAMERA MONITORED</b><br>Accident → time multiplied"

        folium.PolyLine(
            locations=latlngs,
            color=line_color,
            weight=weight,
            dash_array=dash_array,
            tooltip=tooltip_text,
            popup=folium.Popup(popup_html, max_width=250)
        ).add_to(m)

    # Draw alternate paths first (so they appear under the best path)
    if alternate_paths:
        for idx, alt_path in enumerate(alternate_paths, start=2):
            if len(alt_path) >= 2:
                alt_coords = []
                for osm_node_id in alt_path:
                    if osm_node_id in osm_nodes:
                        lat, lon = osm_nodes[osm_node_id]
                        alt_coords.append((lat, lon))
                
                if len(alt_coords) >= 2:
                    # Draw alternate paths with less prominence
                    folium.PolyLine(
                        locations=alt_coords,
                        color="#FFA500",  # Orange for alternates
                        weight=6,  # Thinner than best path
                        opacity=0.5,  # More transparent
                        dash_array="10,5",  # Dashed line for distinction
                        tooltip=f"📍 Alternate Route #{idx} ({len(alt_path)} intersections)",
                        popup=folium.Popup(
                            f"<b>📍 Alternate Route #{idx}</b><br>"
                            f"Intersections: {len(alt_path)}<br>"
                            f"Alternative path for comparison",
                            max_width=250
                        )
                    ).add_to(m)
        print(f"[DEBUG] Drew {len(alternate_paths)} alternate paths")

    # Draw the best OSM intersection path as a continuous prominent line overlay
    if osm_path and len(osm_path) >= 2:
        path_coords = []
        for osm_node_id in osm_path:
            if osm_node_id in osm_nodes:
                lat, lon = osm_nodes[osm_node_id]
                path_coords.append((lat, lon))
        
        if len(path_coords) >= 2:
            # Draw a thicker, more visible line for the best route
            folium.PolyLine(
                locations=path_coords,
                color="#FF0000",  # Bright red
                weight=10,  # Thicker line
                opacity=0.9,  # More opaque
                tooltip=f"🎯 Best Route ({len(osm_path)} intersections)",
                popup=folium.Popup(
                    f"<b>🎯 Best Route (Route #1)</b><br>"
                    f"Intersections: {len(osm_path)}<br>"
                    f"This is the optimal path found by the search algorithm",
                    max_width=250
                )
            ).add_to(m)
            print(f"[DEBUG] Drew best OSM path overlay with {len(path_coords)} coordinates")

    # Node markers
    start_node = meta["start"]
    goal_nodes = set(meta["goals"])

    for nid, info in nodes.items():
        lat, lon, label = info["lat"], info["lon"], info["label"]

        if nid == start_node:
            fill_color = "green"
            role = "START"
        elif nid in goal_nodes:
            fill_color = "blue"
            role = "GOAL"
        else:
            fill_color = "white"
            role = "Node"

        folium.CircleMarker(
            location=(lat, lon),
            radius=8,
            color="black",
            weight=1,
            fill=True,
            fill_color=fill_color,
            fill_opacity=0.9,
            popup=folium.Popup(
                f"<b>Node {nid}: {label}</b><br>"
                f"lat: {lat:.6f}<br>lon: {lon:.6f}<br>{role}",
                max_width=250
            ),
            tooltip=f"{nid}: {label} ({role})"
        ).add_to(m)

        folium.map.Marker(
            [lat, lon],
            icon=folium.DivIcon(
                html=f"""
                <div style="
                    font-size:10px;
                    font-weight:bold;
                    color:black;
                    background-color:rgba(255,255,255,0.8);
                    border:1px solid black;
                    border-radius:3px;
                    padding:2px 3px;
                    white-space:nowrap;
                ">{nid}: {label}</div>
                """
            )
        ).add_to(m)

    # Legend
    acc_mult = meta["accident_multiplier"]
    
    # Build legend with route information if paths are shown
    route_legend = ""
    if osm_path:
        route_legend = f"""
    <span style="color:#FF0000;font-weight:bold;font-size:14px;">━━━</span> 🎯 Best Route (fastest)<br>"""
    if alternate_paths:
        route_legend += f"""
    <span style="color:#FFA500;font-weight:bold;">- - -</span> 📍 Alternate Routes (comparison)<br>"""
    
    legend_html = f"""
    <div style="
        position: fixed;
        bottom: 20px;
        left: 20px;
        z-index: 9999;
        background: rgba(255,255,255,0.95);
        padding: 10px 14px;
        border: 2px solid #333;
        border-radius: 6px;
        font-size: 12px;
        line-height: 1.6;
        box-shadow: 0 2px 6px rgba(0,0,0,0.3);
    ">
    <b style="font-size:13px;">Kuching ICS Route Map</b><br>
    {route_legend}
    <span style="color:green;font-weight:bold;">●</span> START ({start_node})<br>
    <span style="color:blue;font-weight:bold;">●</span> GOAL(s) {', '.join(goal_nodes)}<br>
    <span style="color:crimson;font-weight:bold;">▬ ▬</span> Camera road (accident → time ×{acc_mult})<br>
    <span style="color:deepskyblue;font-weight:bold;">▬</span> Primary road<br>
    <span style="color:purple;font-weight:bold;">▬</span> Secondary road<br>
    <span style="color:darkblue;font-weight:bold;">▬</span> Tertiary road<br>
    <span style="color:slategray;font-weight:bold;">▬</span> Service/local<br>
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))

    m.save(out_html)
    print(f"[OK] Saved map with road-following edges to {out_html}")

###############################################################################
# 7. CLI
###############################################################################

def main():
    if len(sys.argv) < 3:
        print("Usage: python visualize_assignment_folium_roads_knearest.py heritage_assignment_15_time_asymmetric.txt map.osm")
        sys.exit(1)

    assignment_path = sys.argv[1]
    osm_path = sys.argv[2]

    nodes, ways, cameras, meta = parse_assignment_file(assignment_path)
    osm_nodes, graph = load_osm_graph(osm_path)

    print(f"[INFO] Loaded assignment: {len(nodes)} nodes; {len(ways)} ways")
    print(f"[INFO] Loaded OSM graph: {len(osm_nodes)} nodes; "
          f"{sum(len(v) for v in graph.values())} directed edges")

    visualize_with_roads(nodes, ways, cameras, meta, osm_nodes, graph)

if __name__ == "__main__":
    main()
