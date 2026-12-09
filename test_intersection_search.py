"""
Comprehensive test suite for A* and IDA* on the intersection graph
Tests 10+ different scenarios covering various problem complexities
"""

from visualize_assignment_folium_roads_knearest import parse_assignment_file, load_osm_graph
from intersection_graph import (
    build_intersection_graph_with_travel_time,
    find_paths_on_intersection_graph,
)
import time

# Test results tracking
test_results = []

def run_test(test_num, description, start, goal, algorithm, expected_result, 
             accidents=None, k_paths=5, graph_data=None):
    """Run a single test case and record results"""
    print(f"\n{'='*70}")
    print(f"TEST {test_num}: {description}")
    print(f"{'='*70}")
    print(f"Start: Node {start} ({nodes[start]['label']})")
    print(f"Goal:  Node {goal} ({nodes[goal]['label']})")
    print(f"Algorithm: {algorithm.upper()}")
    
    # Use custom graph if provided (for accident tests)
    if graph_data:
        int_graph, coords, landmark_map = graph_data
    else:
        int_graph, coords, landmark_map = base_graph_data
    
    # Run search
    start_time = time.time()
    try:
        paths = find_paths_on_intersection_graph(
            int_graph, coords, landmark_map,
            start, goal,
            search_algorithm=algorithm,
            k_paths=k_paths
        )
        elapsed = time.time() - start_time
        
        if paths:
            success = True
            print(f"✓ Found {len(paths)} path(s) in {elapsed:.3f} seconds")
            for i, (path, travel_time) in enumerate(paths, 1):
                print(f"  Path {i}: {len(path)} nodes, {travel_time:.2f} min")
            
            # Verify result
            if expected_result == "path_found":
                result = "PASS"
                print(f"✓ Result: {result} - Path found as expected")
            elif expected_result == "no_path":
                result = "FAIL"
                print(f"✗ Result: {result} - Expected no path but found one")
            else:
                result = "PASS"
                print(f"✓ Result: {result}")
        else:
            success = False
            elapsed = time.time() - start_time
            print(f"✗ No path found in {elapsed:.3f} seconds")
            
            if expected_result == "no_path":
                result = "PASS"
                print(f"✓ Result: {result} - No path found as expected")
            else:
                result = "FAIL"
                print(f"✗ Result: {result} - Expected path but none found")
                
    except Exception as e:
        elapsed = time.time() - start_time
        success = False
        result = "ERROR"
        print(f"✗ ERROR: {str(e)}")
        paths = None
    
    # Record result
    test_results.append({
        "test": test_num,
        "description": description,
        "algorithm": algorithm,
        "result": result,
        "time": elapsed,
        "paths_found": len(paths) if paths else 0
    })
    
    return paths

print("=" * 70)
print("COMPREHENSIVE INTERSECTION GRAPH SEARCH TEST SUITE")
print("=" * 70)

# Load data
print("\n[SETUP] Loading data...")
nodes, ways, cameras, meta = parse_assignment_file("heritage_assignment_15_time_asymmetric-1.txt")
osm_nodes, osm_graph = load_osm_graph("map.osm")
print(f"   ✓ Loaded {len(nodes)} heritage landmarks")
print(f"   ✓ Loaded {len(osm_nodes)} OSM nodes")

# Build base intersection graph (no accidents)
print("\n[SETUP] Building base intersection graph...")
base_graph_data = build_intersection_graph_with_travel_time(
    osm_nodes, osm_graph, nodes, ways, meta, {}, speed_kmh=60.0
)
int_graph, coords, landmark_map = base_graph_data
print(f"   ✓ Built graph with {len(int_graph)} intersection nodes")
print(f"   ✓ Graph has {sum(len(v) for v in int_graph.values())} directed edges")

# =============================================================================
# TEST CASES
# =============================================================================

# Test 1: Short distance route - A*
run_test(1, "Short Distance Route (Adjacent Landmarks) - A*",
         start="1", goal="2", algorithm="astar", expected_result="path_found")

# Test 2: Short distance route - IDA*
run_test(2, "Short Distance Route (Adjacent Landmarks) - IDA*",
         start="1", goal="2", algorithm="idastar", expected_result="path_found")

# Test 3: Medium distance route - A*
run_test(3, "Medium Distance Route - A*",
         start="1", goal="10", algorithm="astar", expected_result="path_found")

# Test 4: Medium distance route - IDA*
run_test(4, "Medium Distance Route - IDA*",
         start="1", goal="10", algorithm="idastar", expected_result="path_found")

# Test 5: Long distance route - A*
run_test(5, "Long Distance Route (Cross-City) - A*",
         start="1", goal="15", algorithm="astar", expected_result="path_found")

# Test 6: Long distance route - IDA*
run_test(6, "Long Distance Route (Cross-City) - IDA*",
         start="1", goal="15", algorithm="idastar", expected_result="path_found")

# Test 7: Same start and goal - A*
run_test(7, "Same Start and Goal Node - A*",
         start="5", goal="5", algorithm="astar", expected_result="path_found")

# Test 8: Reverse direction - A*
run_test(8, "Reverse Direction (Goal to Start) - A*",
         start="10", goal="1", algorithm="astar", expected_result="path_found")

# Test 9: Multiple alternate paths - A*
run_test(9, "Multiple Alternate Paths (K=5) - A*",
         start="3", goal="12", algorithm="astar", expected_result="path_found", k_paths=5)

# Test 10: Multiple alternate paths - IDA*
run_test(10, "Multiple Alternate Paths (K=5) - IDA*",
         start="3", goal="12", algorithm="idastar", expected_result="path_found", k_paths=5)

# Test 11: Route with severe accident
print("\n[SETUP] Building graph with severe accident on way 2001...")
accidents_severe = {"2001": "severe"}
graph_severe = build_intersection_graph_with_travel_time(
    osm_nodes, osm_graph, nodes, ways, meta, accidents_severe, speed_kmh=60.0
)
run_test(11, "Route with Severe Accident (3x delay) - A*",
         start="1", goal="10", algorithm="astar", expected_result="path_found",
         graph_data=graph_severe)

# Test 12: Route with moderate accident
print("\n[SETUP] Building graph with moderate accident on way 2001...")
accidents_moderate = {"2001": "moderate"}
graph_moderate = build_intersection_graph_with_travel_time(
    osm_nodes, osm_graph, nodes, ways, meta, accidents_moderate, speed_kmh=60.0
)
run_test(12, "Route with Moderate Accident (2x delay) - A*",
         start="1", goal="10", algorithm="astar", expected_result="path_found",
         graph_data=graph_moderate)

# Test 13: Route with minor accident
print("\n[SETUP] Building graph with minor accident on way 2001...")
accidents_minor = {"2001": "minor"}
graph_minor = build_intersection_graph_with_travel_time(
    osm_nodes, osm_graph, nodes, ways, meta, accidents_minor, speed_kmh=60.0
)
run_test(13, "Route with Minor Accident (1.5x delay) - A*",
         start="1", goal="10", algorithm="astar", expected_result="path_found",
         graph_data=graph_minor)

# Test 14: Different speed scenarios
print("\n[SETUP] Building graph with low speed (30 km/h)...")
graph_slow = build_intersection_graph_with_travel_time(
    osm_nodes, osm_graph, nodes, ways, meta, {}, speed_kmh=30.0
)
run_test(14, "Low Speed Scenario (30 km/h) - A*",
         start="5", goal="8", algorithm="astar", expected_result="path_found",
         graph_data=graph_slow)

# Test 15: Diagonal route across map
run_test(15, "Diagonal Route Across Map - A*",
         start="1", goal="14", algorithm="astar", expected_result="path_found")

# =============================================================================
# TEST RESULTS SUMMARY
# =============================================================================

print("\n" + "=" * 70)
print("TEST RESULTS SUMMARY")
print("=" * 70)

passed = sum(1 for r in test_results if r["result"] == "PASS")
failed = sum(1 for r in test_results if r["result"] == "FAIL")
errors = sum(1 for r in test_results if r["result"] == "ERROR")

print(f"\nTotal Tests: {len(test_results)}")
print(f"✓ Passed:    {passed}")
print(f"✗ Failed:    {failed}")
print(f"✗ Errors:    {errors}")
print(f"Success Rate: {passed/len(test_results)*100:.1f}%")

print("\n" + "-" * 70)
print("DETAILED RESULTS")
print("-" * 70)

for r in test_results:
    status_icon = "✓" if r["result"] == "PASS" else "✗"
    print(f"{status_icon} Test {r['test']:2d}: {r['description']:50s} [{r['result']:5s}] {r['time']:.3f}s")

print("\n" + "-" * 70)
print("ALGORITHM COMPARISON")
print("-" * 70)

astar_tests = [r for r in test_results if r["algorithm"] == "astar"]
idastar_tests = [r for r in test_results if r["algorithm"] == "idastar"]

if astar_tests:
    astar_avg_time = sum(r["time"] for r in astar_tests) / len(astar_tests)
    astar_passed = sum(1 for r in astar_tests if r["result"] == "PASS")
    print(f"A* Algorithm:")
    print(f"  Tests: {len(astar_tests)}, Passed: {astar_passed}, Avg Time: {astar_avg_time:.3f}s")

if idastar_tests:
    idastar_avg_time = sum(r["time"] for r in idastar_tests) / len(idastar_tests)
    idastar_passed = sum(1 for r in idastar_tests if r["result"] == "PASS")
    print(f"IDA* Algorithm:")
    print(f"  Tests: {len(idastar_tests)}, Passed: {idastar_passed}, Avg Time: {idastar_avg_time:.3f}s")

print("\n" + "=" * 70)
if passed == len(test_results):
    print("🎉 ALL TESTS PASSED! The routing system is working correctly.")
elif passed >= len(test_results) * 0.8:
    print("⚠️  MOST TESTS PASSED. Some issues need attention.")
else:
    print("❌ MULTIPLE FAILURES. System requires debugging.")
print("=" * 70)
