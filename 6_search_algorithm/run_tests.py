import os
import sys
import time
import subprocess
import re
import psutil
from openpyxl import Workbook


class AlgorithmTestRunner:
    """Runs search algorithms on test files and collects performance metrics."""
    
    def __init__(self, test_dir="testcase", output_file="testResult.xlsx"):
        """
        Initialize the test runner.
        
        Args:
            test_dir: Directory containing test files
            output_file: Excel file to save results
        """
        self.test_dir = test_dir
        self.output_file = output_file
        # Algorithm names matching your CLI (search.py expects uppercase)
        self.algorithms = ["DFS", "BFS", "GBFS", "AS", "IDDFS", "IDAS"]
        self.test_files = []
        
    def find_test_files(self):
        """Find all .txt test files in the test directory."""
        if not os.path.exists(self.test_dir):
            print(f"Error: Test directory '{self.test_dir}' not found.")
            return []
        
        test_files = []
        for filename in os.listdir(self.test_dir):
            if filename.endswith('.txt'):
                filepath = os.path.join(self.test_dir, filename)
                test_files.append(filepath)
        
        # Sort for consistent ordering
        test_files.sort()
        self.test_files = test_files
        
        print(f"Found {len(test_files)} test files in '{self.test_dir}'")
        return test_files
    
    def classify_test_type(self, filename):
        """
        Classify test type based on filename.
        
        Args:
            filename: Name of the test file
            
        Returns:
            Test type string (e.g., "random", "maze", "dense", "simple")
        """
        filename_lower = filename.lower()
        
        # Check for keywords in filename
        if 'maze' in filename_lower:
            return 'maze'
        elif 'dense' in filename_lower or 'dense' in filename_lower:
            return 'dense'
        elif 'simple' in filename_lower or 'basic' in filename_lower:
            return 'simple'
        elif 'cyclic' in filename_lower or 'cycle' in filename_lower:
            return 'cyclic'
        elif 'deep' in filename_lower:
            return 'deep'
        elif 'unreachable' in filename_lower or 'disconnect' in filename_lower:
            return 'unreachable'
        elif 'branch' in filename_lower:
            return 'branching'
        elif 'tree' in filename_lower:
            return 'tree'
        elif 'weighted' in filename_lower or 'detour' in filename_lower:
            return 'weighted'
        elif 'heuristic' in filename_lower:
            return 'heuristic'
        elif 'network' in filename_lower:
            return 'network'
        else:
            return 'general'
    
    def run_algorithm(self, test_file, algorithm):
        """
        Run a single algorithm on a test file and collect metrics.
        
        Args:
            test_file: Path to the test file
            algorithm: Algorithm name (DFS, BFS, etc.)
            
        Returns:
            Dictionary with results: goal_reached, nodes_visited, path_length, execution_time
        """
        try:
            cmd = ["python", "search.py", test_file, algorithm]
            
            # Run the subprocess
            process = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=60
            )
            
            output = process.stdout or ""
            
            # Read metrics from temp file
            elapsed_ms = 0.0
            memory_kb = 0.0
            try:
                with open('.metrics_temp', 'r') as f:
                    metrics_line = f.read().strip()
                    if metrics_line.startswith("##METRICS##"):
                        parts = metrics_line.split()
                        if len(parts) >= 3:
                            elapsed_ms = float(parts[1])
                            memory_kb = float(parts[2])
                os.remove('.metrics_temp')  # Clean up
            except:
                pass
            
            lines = [l.strip() for l in output.splitlines() if l.strip()]
            
            goal_reached = False
            nodes_visited = 0
            path_length = 0
            
            # Look for the line with: <goal> <nodes_created>
            for i, line in enumerate(lines):
                    
                match = re.match(r'^(\d+)\s+(\d+)$', line)
                if match:
                    goal_int = int(match.group(1))
                    nodes_visited = int(match.group(2))
                    
                    # Check next line for path
                    if i + 1 < len(lines):
                        path_line = lines[i + 1]
                        if not path_line.lower().startswith("no ") and not path_line.startswith("##"):
                            # Path format: "1 (x,y) -> 2 (x,y) -> 3 (x,y)"
                            path_nodes = [seg.strip() for seg in path_line.split('->') if seg.strip()]
                            path_length = len(path_nodes)
                            goal_reached = True
                    break
            
            return {
                "goal_reached": "Yes" if goal_reached else "No",
                "nodes_visited": nodes_visited,
                "path_length": path_length,
                "execution_time": f"{elapsed_ms:.3f}ms",
                "memory_used": f"{memory_kb:.2f} KB"
            }
            
        except subprocess.TimeoutExpired:
            return {
                "goal_reached": "Timeout",
                "nodes_visited": "N/A",
                "path_length": "N/A",
                "execution_time": "60s+",
                "memory_used": "N/A"
            }
        except Exception as e:
            print(f"Error running {algorithm} on {os.path.basename(test_file)}: {e}")
            return {
                "goal_reached": "Error",
                "nodes_visited": "N/A",
                "path_length": "N/A",
                "execution_time": "Error",
                "memory_used": "N/A"
            }
    
    def run_all_tests(self):
        """Run all algorithms on all test files and save results to Excel."""
        # Find test files
        if not self.find_test_files():
            print("No test files found. Exiting.")
            return False
        
        # Create workbook
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Search Results"
        
        # Add headers
        headers = [
            "Input File",
            "Test Type",
            "Algorithm",
            "Goal Reached",
            "Nodes Visited",
            "Path Length",
            "Execution Time",
            "Beam Width",
            "Memory Used (KB)"
        ]
        sheet.append(headers)
        
        # Calculate total tests
        total_tests = len(self.test_files) * len(self.algorithms)
        current = 0
        
        print(f"\nRunning {total_tests} tests ({len(self.test_files)} files × {len(self.algorithms)} algorithms)")
        print("=" * 70)
        
        # Run tests
        for test_file in self.test_files:
            test_filename = os.path.basename(test_file)
            test_type = self.classify_test_type(test_filename)
            
            for algorithm in self.algorithms:
                current += 1
                print(f"[{current}/{total_tests}] Running {algorithm:6s} on {test_filename:30s}", end=" ... ")
                
                # Run the algorithm
                result = self.run_algorithm(test_file, algorithm)
                
                # Print result
                if result["goal_reached"] == "Yes":
                    print(f"Goal found! ({result['nodes_visited']} nodes, {result['execution_time']})")
                elif result["goal_reached"] == "No":
                    print(f"No path ({result['nodes_visited']} nodes, {result['execution_time']})")
                elif result["goal_reached"] == "Timeout":
                    print(f"Timeout")
                else:
                    print(f"Error")
                
                # Add row to Excel
                sheet.append([
                    test_filename,
                    test_type,
                    algorithm,
                    result["goal_reached"],
                    result["nodes_visited"],
                    result["path_length"],
                    result["execution_time"],
                    "N/A",  # Beam width
                    result["memory_used"]
                ])
        
        # Save workbook
        print("=" * 70)
        print(f"Saving results to '{self.output_file}'...", end=" ")
        workbook.save(self.output_file)
        print("Done!")
        
        # Print summary
        print(f"\nTest Summary:")
        print(f"   Total tests run: {total_tests}")
        print(f"   Results saved to: {self.output_file}")
        print(f"\nNext step: Generate documentation report")
        print(f"   python generate_docs.py {self.output_file}")
        
        return True


def main():
    """Main entry point for the test runner."""
    # Get parameters from command line or use defaults
    test_dir = sys.argv[1] if len(sys.argv) > 1 else "testcase"
    output_file = sys.argv[2] if len(sys.argv) > 2 else "testResult.xlsx"
    
    print("Search Algorithm Test Runner")
    print("=" * 70)
    print(f"Test directory: {test_dir}")
    print(f"Output file: {output_file}")
    print()
    
    # Create runner and execute tests
    runner = AlgorithmTestRunner(test_dir, output_file)
    success = runner.run_all_tests()
    
    if success:
        print("\nAll tests completed successfully!")
    else:
        print("\nTest run failed. Please check the errors above.")
        sys.exit(1)


if __name__ == "__main__":
    main()
