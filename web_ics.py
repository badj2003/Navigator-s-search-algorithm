import os

from flask import Flask, render_template, request, url_for
import torch
import torch.nn as nn
from torchvision import transforms
from torchvision.models import resnet50, vit_b_16
from PIL import Image

from visualize_assignment_folium_roads_knearest import (
    parse_assignment_file,
    load_osm_graph,
    visualize_with_roads,
)
from ics_gui import (
    ASSIGNMENT_FILE,
    OSM_FILE,
    PROJECT_DIR,
    SEVERITY_FACTORS,
    USE_INTERSECTION_GRAPH,
    k_shortest_paths,
)
from intersection_graph import (
    build_intersection_graph_with_travel_time,
    find_paths_on_intersection_graph,
)


app = Flask(__name__)


# -----------------------------------------------------------------------------
# Load data once at startup
# -----------------------------------------------------------------------------

########################################################################################

MODEL_RESNET_PATH = PROJECT_DIR / "resNet_best_model_finetune.pth"
MODEL_VIT_PATH = PROJECT_DIR / "ViT_B_16_best_model_finetune.pth"

NUM_CLASSES = 4   # number of classes
class_names = ['Minor', 'Moderate', 'None', 'Severe']  # dataset labels

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

def load_resnet():
    model = resnet50(weights=None)
    model.fc = nn.Linear(model.fc.in_features, NUM_CLASSES)

    model.load_state_dict(torch.load(MODEL_RESNET_PATH, map_location=DEVICE))
    model.to(DEVICE)
    model.eval()
    print("Loaded ResNet50 Fine-Tuned Model.")
    return model


def load_vit():
    model = vit_b_16(weights=None)
    model.heads.head = nn.Linear(model.heads.head.in_features, NUM_CLASSES)

    model.load_state_dict(torch.load(MODEL_VIT_PATH, map_location=DEVICE))
    model.to(DEVICE)
    model.eval()
    print("Loaded ViT_B_16 Fine-Tuned Model.")
    return model

def get_preprocess(model_name):
    if model_name == "resnet":
        return transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225]
            ),
        ])
    elif model_name == "vit":
        return transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.5, 0.5, 0.5],
                std=[0.5, 0.5, 0.5]
            ),
        ])


def preprocess_image(image_path, transform):
    img = Image.open(image_path).convert("RGB")
    img = transform(img)
    img = img.unsqueeze(0)
    return img.to(DEVICE)


def predict(model, img_tensor):
    with torch.no_grad():
        outputs = model(img_tensor)
        prob = torch.softmax(outputs, dim=1)
        pred_idx = torch.argmax(prob, dim=1).item()
        confidence = prob[0][pred_idx].item()
        return pred_idx, confidence
    
########################################################################################

nodes, ways, cameras, meta = parse_assignment_file(ASSIGNMENT_FILE)
osm_nodes, osm_graph = load_osm_graph(OSM_FILE)

# Build intersection graph for Part A (Task 4 requirement)
print(f"Building intersection graph with {len(osm_nodes)} OSM nodes...")
intersection_graph, node_coords, landmark_to_intersections = \
    build_intersection_graph_with_travel_time(
        osm_nodes, osm_graph, nodes, ways, meta, 
        accidents={}, speed_kmh=60.0
    )
print(f"Intersection graph ready: {len(intersection_graph)} nodes")

STATIC_MAP_NAME = "heritage_map_web.html"
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(STATIC_DIR, exist_ok=True)
STATIC_MAP_PATH = os.path.join(STATIC_DIR, STATIC_MAP_NAME)

# Generate an initial base map (full graph, no highlighted route) so the
# map iframe always has content, even before the first search.
if not os.path.exists(STATIC_MAP_PATH):
    visualize_with_roads(
        nodes,
        ways,
        cameras,
        meta,
        osm_nodes,
        osm_graph,
        out_html=STATIC_MAP_PATH,
        k_snap=5,
        path_nodes=None,
        draw_base_graph=True,
    )


def _build_single_accident(way_id, severity):
    """
    Build an accidents dict (way_id -> severity_label) from a single form entry.
    """
    accidents = {}
    if way_id and severity:
        severity = severity.lower()
        if severity in SEVERITY_FACTORS:
            accidents[way_id] = severity
    return accidents


@app.route("/", methods=["GET", "POST"])
def index():
    error = None
    k_paths = None
    # Always point the map iframe at the latest generated map file
    map_url = url_for("static", filename=STATIC_MAP_NAME)

    # Build node and way dropdown items
    node_items = [
        {"id": nid, "label": info["label"]}
        for nid, info in sorted(nodes.items(), key=lambda x: int(x[0]))
    ]

    way_items = []
    for w in ways:
        way_items.append(
            {
                "id": w["way_id"],
                "from": w["from"],
                "to": w["to"],
                "road_name": w["road_name"],
            }
        )
    way_items.sort(key=lambda w: int(w["id"]))

    if request.method == "POST":
        start_id = request.form.get("start_id")
        end_id = request.form.get("end_id")
        algo = request.form.get("algo", "astar")
        model_selected = request.form.get("model", "resnet")
        accident_way = request.form.get("accident_way")
        image_file = request.files.get("image")

        print("model_selected: ", model_selected)

        if start_id not in nodes or end_id not in nodes:
            error = "Please select a valid start and end node."
        elif start_id == end_id:
            error = "Start and end nodes must be different."
        elif model_selected not in ("resnet", "vitnet"):
            error = "Please select ResNet or ViT."
        elif not image_file:
            error = "Please upload an accident image."
        elif accident_way and accident_way not in {way["id"] for way in way_items}:
            error = "Please select a valid accident location."
        else:
            if model_selected == "resnet":
                model = load_resnet()
                transform = get_preprocess("resnet")
            elif model_selected == "vitnet":
                model = load_vit()
                transform = get_preprocess("vit")

            img_tensor = preprocess_image(image_file, transform)

            pred_idx, confidence = predict(model, img_tensor)

            severity = class_names[pred_idx]

            print("pred_idx, confidence: ", severity, confidence)

            accidents = _build_single_accident(accident_way, severity)

            if USE_INTERSECTION_GRAPH:
                # Part A integration: Search on intersection graph (OSM nodes)
                # Rebuild graph with current accidents
                int_graph, coords, landmark_map = \
                    build_intersection_graph_with_travel_time(
                        osm_nodes, osm_graph, nodes, ways, meta,
                        accidents, speed_kmh=60.0
                    )
                
                # Find paths using intersection graph
                paths_with_times = find_paths_on_intersection_graph(
                    int_graph, coords, landmark_map,
                    start_id, end_id,
                    search_algorithm=algo,
                    k_paths=5
                )
                
                if not paths_with_times:
                    error = "No path found between selected nodes."
                else:
                    # Prepare data for template - display times properly
                    k_paths = []
                    for (path, time) in paths_with_times:
                        # Format time for better readability
                        if time >= 1.0:
                            time_str = f"{time:.2f} min"
                        else:
                            # Convert to seconds for very short durations
                            time_str = f"{time * 60:.1f} sec"
                        
                        print("k_paths: ", k_paths)

                        k_paths.append({
                            "nodes": [start_id, end_id],  # Simplified for display
                            "cost": time,
                            "time_display": time_str,
                            "intersections": len(path)
                        })
                    
                    # Use the best path (first one) for visualization - use actual OSM path
                    best_osm_path = paths_with_times[0][0]
                    
                    # Collect all OSM paths for visualization (best + alternates)
                    all_osm_paths = [path for (path, time) in paths_with_times]
                    
                    # Generate updated map showing the actual route through OSM intersections
                    visualize_with_roads(
                        nodes, ways, cameras, meta,
                        osm_nodes, osm_graph,
                        out_html=STATIC_MAP_PATH,
                        k_snap=5,
                        path_nodes=None,  # Not using landmark paths
                        draw_base_graph=False,
                        osm_path=best_osm_path,  # Pass the best OSM intersection path
                        alternate_paths=all_osm_paths[1:]  # Pass alternate paths (paths 2-5)
                    )
            else:
                # Old method: k-shortest paths on heritage nodes only
                k_paths_raw = k_shortest_paths(nodes, ways, meta, start_id, end_id, accidents, k=5)

                if not k_paths_raw:
                    error = "No path found between selected nodes."
                else:
                    # Prepare data for template: list of dicts
                    k_paths = [
                        {"nodes": p, "cost": c}
                        for (p, c) in k_paths_raw
                    ]

                    print("k_paths: ", k_paths)
                    # Use the best path (first) for visualisation
                    path = k_paths_raw[0][0]

                    # Generate updated map showing ONLY this path (plus base tiles)
                    visualize_with_roads(
                        nodes, ways, cameras, meta,
                        osm_nodes, osm_graph,
                        out_html=STATIC_MAP_PATH,
                        k_snap=5,
                        path_nodes=path,
                        draw_base_graph=False,
                    )

    return render_template(
        "index.html",
        node_items=node_items,
        way_items=way_items,
        error=error,
        paths=k_paths,
        map_url=map_url,
        start_id = request.form.get("start_id"),
        end_id = request.form.get("end_id"),
        algo = request.form.get("algo", "astar"),
        model_selected = request.form.get("model", "resnet"),
        accident_way = request.form.get("accident_way")
    )


if __name__ == "__main__":
    app.run()


