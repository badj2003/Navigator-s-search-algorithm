import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import webbrowser
import os
from pathlib import Path

from visualize_assignment_folium_roads_knearest import (
    parse_assignment_file,
    load_osm_graph,
    visualize_with_roads,
    haversine_km,
)

# Import intersection graph builder for Part A integration
from intersection_graph import (
    build_intersection_graph_with_travel_time,
    find_paths_on_intersection_graph,
    calculate_path_time,
)


# ---------------------------------------------------------------------------
# Configuration / constants
# ---------------------------------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent
ASSIGNMENT_FILE = PROJECT_DIR / "heritage_assignment_15_time_asymmetric-1.txt"
OSM_FILE = PROJECT_DIR / "map.osm"
OUTPUT_HTML = PROJECT_DIR / "heritage_map_gui.html"

# Use intersection graph as per Assignment 2B Task 4 requirement
USE_INTERSECTION_GRAPH = True  # Set to False to use old heritage-node-only graph

# Map accident severity labels to ACCIDENT_TYPE multipliers
# (you can adjust these to match your Canvas spec)
SEVERITY_FACTORS = {
    "none": 1.0,
    "minor": 1.2,
    "moderate": 1.5,
    "severe": 2.0,
}


# ---------------------------------------------------------------------------
# Graph utilities for Part A search (on heritage nodes)
# ---------------------------------------------------------------------------

def edge_travel_time(base_time_min, way_id, severity, accident_multiplier):
    """
    Central hook for edge travel time (in minutes).

    Currently implements the assignment formula:
        time_min * ACCIDENT_TYPE * ACCIDENT_MULTIPLIER

    Later you can replace the body of this function with calls to your
    ML/DL traffic predictor so that edge costs are based on predicted
    travel time instead of the static assignment file.
    """
    factor = SEVERITY_FACTORS.get(severity, 1.0)
    if severity == "none":
        return base_time_min
    return base_time_min * factor * accident_multiplier


def build_adj_list(ways, meta, accidents):
    """
    Build adjacency list over heritage nodes using current accident settings.

    accidents: dict[way_id] -> severity_label ('none'|'minor'|'moderate'|'severe')
    Edge cost is given by edge_travel_time(...).
    """
    acc_mult = meta.get("accident_multiplier", 1.0)

    adj = {}
    for w in ways:
        u = w["from"]
        v = w["to"]
        base_t = w["time_min"]
        way_id = w["way_id"]

        severity = accidents.get(way_id, "none")
        cost = edge_travel_time(base_time_min=base_t, way_id=way_id,
                                severity=severity, accident_multiplier=acc_mult)
        
        print("u,v, cost: ", u, v, cost)

        adj.setdefault(u, []).append((v, cost, way_id))

    return adj


def k_shortest_paths(nodes, ways, meta, start_id, goal_id, accidents, k=5):
    """
    Enumerate up to k shortest simple paths between start_id and goal_id.

    Graph is small (heritage nodes), so we use a DFS-based enumeration with
    basic branch-and-bound pruning instead of a heavy-weight algorithm.
    Returns a list of (path, total_cost) sorted by cost ascending.
    """
    adj = build_adj_list(ways, meta, accidents)

    best = []  # list of (cost, path)
    max_depth = len(nodes)  # simple cap to avoid infinite loops

    def dfs(node, path, cost):
        nonlocal best

        if node == goal_id:
            best.append((cost, list(path)))
            best.sort(key=lambda x: x[0])
            if len(best) > k:
                best = best[:k]
            return

        if len(path) >= max_depth:
            return

        for v, edge_cost, _wid in adj.get(node, []):
            if v in path:
                continue  # avoid cycles

            new_cost = cost + edge_cost

            # Branch-and-bound: if we already have k paths and this branch
            # cannot beat the worst of them, skip it.
            if len(best) == k and new_cost >= best[-1][0]:
                continue

            path.append(v)
            dfs(v, path, new_cost)
            path.pop()

    dfs(start_id, [start_id], 0.0)

    return [(p, c) for (c, p) in best]


def heuristic_minutes(nodes, nid, goal_id):
    """
    Straight-line heuristic in minutes using haversine distance and
    a nominal speed of 60km/h.
    """
    n_info = nodes[nid]
    g_info = nodes[goal_id]
    d_km = haversine_km(n_info["lat"], n_info["lon"], g_info["lat"], g_info["lon"])
    # 60 km/h => 1 km = 1 min
    return d_km  # in minutes


def astar_search(nodes, ways, meta, start_id, goal_id, accidents):
    import heapq

    adj = build_adj_list(ways, meta, accidents)

    open_heap = []
    g = {start_id: 0.0}
    parent = {}

    h0 = heuristic_minutes(nodes, start_id, goal_id)
    heapq.heappush(open_heap, (h0, start_id))

    while open_heap:
        f_cur, u = heapq.heappop(open_heap)
        if u == goal_id:
            # reconstruct
            path = [u]
            while u in parent:
                u = parent[u]
                path.append(u)
            path.reverse()
            return path

        for v, cost, _way_id in adj.get(u, []):
            new_g = g[u] + cost
            if v not in g or new_g < g[v]:
                g[v] = new_g
                parent[v] = u
                f = new_g + heuristic_minutes(nodes, v, goal_id)
                heapq.heappush(open_heap, (f, v))

    return None


def idastar_search(nodes, ways, meta, start_id, goal_id, accidents):
    adj = build_adj_list(ways, meta, accidents)

    def search(path, g, bound):
        current = path[-1]
        f = g + heuristic_minutes(nodes, current, goal_id)
        if f > bound:
            return f, None
        if current == goal_id:
            return f, list(path)

        min_bound = float("inf")
        for v, cost, _wid in adj.get(current, []):
            if v in path:
                continue
            path.append(v)
            t, found = search(path, g + cost, bound)
            if found is not None:
                return t, found
            if t < min_bound:
                min_bound = t
            path.pop()
        return min_bound, None

    bound = heuristic_minutes(nodes, start_id, goal_id)
    path = [start_id]
    while True:
        t, found = search(path, 0.0, bound)
        if found is not None:
            return found
        if t == float("inf"):
            return None
        bound = t


# ---------------------------------------------------------------------------
# GUI Application
# ---------------------------------------------------------------------------

class ICSGui(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Kuching Incident Classification System (ICS)")

        # Load data
        try:
            self.nodes, self.ways, self.cameras, self.meta = parse_assignment_file(
                ASSIGNMENT_FILE
            )
            self.osm_nodes, self.osm_graph = load_osm_graph(OSM_FILE)
            
            # Build intersection graph for Part A (Task 4 requirement)
            print(f"Building intersection graph with {len(self.osm_nodes)} OSM nodes...")
            self.intersection_graph = None
            self.node_coords = None
            self.landmark_to_intersections = None
            self._rebuild_intersection_graph()
            print(f"Intersection graph ready: {len(self.intersection_graph)} nodes")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load map data: {e}")
            raise

        # accident settings: way_id -> severity label
        self.accidents = {}

        # GUI state variables
        self.start_var = tk.StringVar()
        self.end_var = tk.StringVar()
        self.algo_var = tk.StringVar(value="astar")
        self.model_var = tk.StringVar(value="resnet")
        self.accident_way_var = tk.StringVar()
        self.damage_var = tk.StringVar(value="none")
        self.image_path_var = tk.StringVar(value="(no image selected)")

        self._build_widgets()
    
    def _rebuild_intersection_graph(self):
        """Rebuild the intersection graph with current accident settings."""
        self.intersection_graph, self.node_coords, self.landmark_to_intersections = \
            build_intersection_graph_with_travel_time(
                self.osm_nodes,
                self.osm_graph,
                self.nodes,
                self.ways,
                self.meta,
                self.accidents,
                speed_kmh=60.0
            )

    # ------------------------- GUI layout ------------------------- #

    def _build_widgets(self):
        padding = {"padx": 8, "pady": 4}

        # Top frame: path settings
        frame_path = ttk.LabelFrame(self, text="Route Settings")
        frame_path.grid(row=0, column=0, sticky="nsew", **padding)

        node_items = [f"{nid}: {info['label']}" for nid, info in sorted(self.nodes.items(), key=lambda x: int(x[0]))]

        ttk.Label(frame_path, text="Start node:").grid(row=0, column=0, sticky="w")
        self.start_combo = ttk.Combobox(frame_path, textvariable=self.start_var, values=node_items, state="readonly", width=40)
        self.start_combo.grid(row=0, column=1, sticky="w")

        ttk.Label(frame_path, text="End node:").grid(row=1, column=0, sticky="w")
        self.end_combo = ttk.Combobox(frame_path, textvariable=self.end_var, values=node_items, state="readonly", width=40)
        self.end_combo.grid(row=1, column=1, sticky="w")

        # Algorithm selection
        algo_frame = ttk.LabelFrame(frame_path, text="Search Algorithm")
        algo_frame.grid(row=2, column=0, columnspan=2, sticky="w", pady=(6, 0))

        ttk.Radiobutton(algo_frame, text="A*", variable=self.algo_var, value="astar").grid(row=0, column=0, sticky="w")
        ttk.Radiobutton(algo_frame, text="IDA*", variable=self.algo_var, value="idastar").grid(row=0, column=1, sticky="w")

        # Middle frame: ML / accident settings
        frame_ml = ttk.LabelFrame(self, text="Incident & ML Settings")
        frame_ml.grid(row=1, column=0, sticky="nsew", **padding)

        # Model selection (just a selector; actual ML hooked in later)
        model_frame = ttk.LabelFrame(frame_ml, text="Damage Classifier Model")
        model_frame.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))

        ttk.Radiobutton(model_frame, text="ResNet", variable=self.model_var, value="resnet").grid(row=0, column=0, sticky="w")
        ttk.Radiobutton(model_frame, text="EfficientNet", variable=self.model_var, value="efficientnet").grid(row=0, column=1, sticky="w")
        ttk.Radiobutton(model_frame, text="MobileNet", variable=self.model_var, value="mobilenet").grid(row=0, column=2, sticky="w")

        # Image selection
        ttk.Label(frame_ml, text="Accident image:").grid(row=1, column=0, sticky="w")
        ttk.Button(frame_ml, text="Browse...", command=self._choose_image).grid(row=1, column=1, sticky="w")
        ttk.Label(frame_ml, textvariable=self.image_path_var).grid(row=2, column=0, columnspan=2, sticky="w")

        # Accident location & severity
        way_items = []
        for w in self.ways:
            u = w["from"]
            v = w["to"]
            rn = w["road_name"]
            way_items.append(f"{w['way_id']}: {rn} ({u}→{v})")
        way_items_sorted = sorted(way_items, key=lambda s: int(s.split(":")[0]))

        ttk.Label(frame_ml, text="Accident on way:").grid(row=3, column=0, sticky="w")
        self.way_combo = ttk.Combobox(frame_ml, textvariable=self.accident_way_var, values=way_items_sorted, state="readonly", width=40)
        self.way_combo.grid(row=3, column=1, sticky="w")

        # Severity will be provided by the image classifier (no manual radio buttons)
        ttk.Label(frame_ml, text="Predicted damage severity:").grid(row=4, column=0, sticky="w")
        ttk.Label(frame_ml, textvariable=self.damage_var).grid(row=4, column=1, sticky="w")

        ttk.Button(frame_ml, text="Apply Accident Update", command=self._apply_accident).grid(row=5, column=0, columnspan=2, pady=(6, 0), sticky="w")

        # Bottom frame: actions
        frame_actions = ttk.Frame(self)
        frame_actions.grid(row=2, column=0, sticky="ew", **padding)

        ttk.Button(frame_actions, text="Find Best Path & Show Map", command=self._run_search_and_show).grid(row=0, column=0, sticky="w")

        self.status_var = tk.StringVar(value="Ready.")
        ttk.Label(frame_actions, textvariable=self.status_var).grid(row=0, column=1, sticky="w", padx=(10, 0))

    # ------------------------- Callbacks ------------------------- #

    def _choose_image(self):
        path = filedialog.askopenfilename(
            title="Select accident image",
            filetypes=[("Image files", "*.png;*.jpg;*.jpeg;*.bmp;*.gif"), ("All files", "*.*")]
        )
        if path:
            self.image_path_var.set(os.path.basename(path))
            # Here is where you would actually call your chosen ML model
            # (ResNet/EfficientNet/MobileNet) to classify the damage.
            # For now, we only record the severity radio button the user chose.

    def _apply_accident(self):
        way_sel = self.accident_way_var.get()
        if not way_sel:
            messagebox.showwarning("Accident", "Please select a way for the accident.")
            return
        way_id = way_sel.split(":")[0].strip()
        severity = self.damage_var.get()
        self.accidents[way_id] = severity
        
        # Rebuild intersection graph with updated accident data
        print(f"Rebuilding intersection graph with accident on way {way_id} (severity: {severity})...")
        self._rebuild_intersection_graph()
        
        self.status_var.set(f"Accident on way {way_id} set to {severity}. Graph updated.")

    def _parse_node_choice(self, value):
        # "id: label" -> "id"
        if not value:
            return None
        return value.split(":")[0].strip()

    def _run_search_and_show(self):
        start_id = self._parse_node_choice(self.start_var.get())
        end_id = self._parse_node_choice(self.end_var.get())

        if not start_id or not end_id:
            messagebox.showwarning("Route", "Please select both start and end nodes.")
            return

        if start_id == end_id:
            messagebox.showwarning("Route", "Start and end nodes must be different.")
            return

        algo = self.algo_var.get()
        
        if USE_INTERSECTION_GRAPH:
            # Part A integration: Search on intersection graph (OSM nodes)
            # as per Assignment 2B Task 4 requirement
            print(f"Searching on intersection graph from landmark {start_id} to {end_id}...")
            print(f"Algorithm: {algo}")
            
            paths_with_times = find_paths_on_intersection_graph(
                self.intersection_graph,
                self.node_coords,
                self.landmark_to_intersections,
                start_id,
                end_id,
                search_algorithm=algo,
                k_paths=5
            )
            
            if not paths_with_times:
                messagebox.showinfo("Route", "No path found between selected nodes.")
                self.status_var.set("No path found.")
                return
            
            # Use the best path (first one)
            path_osm, total_time = paths_with_times[0]
            
            print(f"Best path found: {len(path_osm)} OSM nodes, {total_time:.2f} minutes")
            
            # For visualization, we need to show the heritage landmarks
            # The path is in OSM node IDs, but we'll visualize the route between landmarks
            path_heritage = [start_id, end_id]  # Simplified for visualization
            
        else:
            # Old method: Search directly on heritage nodes (15 nodes only)
            if algo == "astar":
                path_heritage = astar_search(self.nodes, self.ways, self.meta, start_id, end_id, self.accidents)
            else:
                path_heritage = idastar_search(self.nodes, self.ways, self.meta, start_id, end_id, self.accidents)
            
            if not path_heritage:
                messagebox.showinfo("Route", "No path found between selected nodes.")
                self.status_var.set("No path found.")
                return
            
            path_osm = None
            total_time = None

        # Generate map highlighting this path
        try:
            visualize_with_roads(
                self.nodes,
                self.ways,
                self.cameras,
                self.meta,
                self.osm_nodes,
                self.osm_graph,
                out_html=OUTPUT_HTML,
                k_snap=5,
                path_nodes=path_heritage,
                draw_base_graph=True,
            )
            
            if USE_INTERSECTION_GRAPH and total_time is not None:
                self.status_var.set(f"Path: {start_id} → {end_id} ({total_time:.1f} min, {len(path_osm)} intersections)")
            else:
                self.status_var.set(f"Path found: {' → '.join(path_heritage)}")
            
            webbrowser.open(f"file://{os.path.abspath(OUTPUT_HTML)}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to create map: {e}")
            self.status_var.set("Error while generating map.")


if __name__ == "__main__":
    app = ICSGui()
    app.mainloop()


