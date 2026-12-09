"""
Search Algorithm Documentation Generator

This script generates a comprehensive Word document report analyzing the performance
of search algorithms (DFS, BFS, GBFS, A*, IDDFS, IDA*) based on test results stored
in an Excel file.

Usage:
    python generate_docs.py [excel_file]

If no excel_file is provided, it defaults to 'testResult.xlsx'.
"""

import sys
import os
from openpyxl import load_workbook
from docx import Document


class SearchAlgorithmDocGenerator:
    """Generates performance analysis documentation for search algorithms."""
    
    def __init__(self, excel_file="testResult.xlsx"):
        """
        Initialize the documentation generator.
        
        Args:
            excel_file: Path to the Excel file containing test results
        """
        self.excel_file = excel_file
        # Algorithm names that match your current implementation
        self.algorithms = ["DFS", "BFS", "GBFS", "AS", "IDDFS", "IDAS"]
        
    def generate_report(self, output_file="Search_Algorithm_Analysis.docx"):
        """
        Generate a comprehensive Word document report.
        
        Args:
            output_file: Name of the output Word document
            
        Returns:
            Path to the generated document
        """
        # Check if Excel file exists
        if not os.path.exists(self.excel_file):
            print(f"Error: Excel file '{self.excel_file}' not found.")
            print(f"   Please run your tests first to generate '{self.excel_file}'")
            return None
            
        # Load the workbook
        try:
            workbook = load_workbook(self.excel_file)
        except Exception as e:
            print(f"Error loading Excel file: {e}")
            return None
            
        # Create a new Word document
        doc = Document()
        
        # Add title
        doc.add_heading('Search Algorithm Performance Analysis', 0)
        
        # Add introduction
        doc.add_paragraph(
            'This report presents a comparative analysis of search algorithms for pathfinding '
            'in directed graph environments. The algorithms tested include Depth-First Search (DFS), '
            'Breadth-First Search (BFS), Greedy Best-First Search (GBFS), A* Search (AS), '
            'Iterative Deepening Depth-First Search (IDDFS), and Iterative Deepening A* (IDAS).'
        )
        
        # Extract data from workbook
        results_sheet = workbook["Search Results"]
        
        # Parse test types from data
        test_types = set()
        test_type_counts = {}
        
        for row in list(results_sheet.rows)[1:]:  # Skip header
            test_type = row[1].value
            if test_type:
                test_types.add(test_type)
                test_type_counts[test_type] = test_type_counts.get(test_type, 0) + 1
        
        # Add test summary section if test types are available
        if test_types:
            doc.add_heading('Test Case Summary', level=1)
            
            # Create test distribution table
            table = doc.add_table(rows=1, cols=2)
            table.style = 'Table Grid'
            hdr_cells = table.rows[0].cells
            hdr_cells[0].text = 'Test Type'
            hdr_cells[1].text = 'Number of Tests'
            
            # Add rows for each test type
            total_tests = 0
            for test_type in sorted(test_type_counts.keys()):
                row_cells = table.add_row().cells
                row_cells[0].text = test_type.upper() if test_type else "UNKNOWN"
                row_cells[1].text = str(test_type_counts[test_type])
                total_tests += test_type_counts[test_type]
            
            # Add total row
            row_cells = table.add_row().cells
            row_cells[0].text = 'TOTAL'
            row_cells[1].text = str(total_tests)
        
        # Extract performance data
        performance_by_type = {}
        for test_type in test_types:
            performance_by_type[test_type] = {}
            for algo in self.algorithms:
                performance_by_type[test_type][algo] = {
                    "runs": 0,
                    "successes": 0,
                    "total_time": 0.0,
                    "total_nodes": 0,
                    "total_path_length": 0,
                    "total_memory": 0.0
                }
        
        # Extract data from results sheet
        for row in list(results_sheet.rows)[1:]:  # Skip header
            test_type = row[1].value
            algo = row[2].value
            goal_reached = row[3].value == "Yes"
            
            try:
                nodes = int(row[4].value) if row[4].value not in ["N/A", None, ""] else 0
                path_length = int(row[5].value) if row[5].value not in ["N/A", None, ""] else 0
                
                # Parse execution time
                time_str = str(row[6].value) if row[6].value else "0"
                time_val = 0.0
                if "ms" in time_str:
                    time_val = float(time_str.replace("ms", "").strip())
                elif "s" in time_str:
                    time_val = float(time_str.replace("s", "").strip()) * 1000.0
                else:
                    try:
                        time_val = float(time_str)
                    except:
                        pass

                # Parse memory usage
                mem_str = str(row[8].value) if row[8].value else "0"
                memory_val = 0.0
                if "KB" in mem_str:
                    memory_val = float(mem_str.split()[0])
                
                # Update statistics
                if test_type in performance_by_type and algo in performance_by_type[test_type]:
                    performance_by_type[test_type][algo]["runs"] += 1
                    if goal_reached:
                        performance_by_type[test_type][algo]["successes"] += 1
                        performance_by_type[test_type][algo]["total_time"] += time_val
                        performance_by_type[test_type][algo]["total_nodes"] += nodes
                        performance_by_type[test_type][algo]["total_path_length"] += path_length
                        performance_by_type[test_type][algo]["total_memory"] += memory_val
            except Exception as e:
                pass  # Skip problematic data
        
        # Add overall performance section
        doc.add_heading('Overall Algorithm Performance', level=1)
        
        # Create table for overall performance
        table = doc.add_table(rows=1, cols=6)
        table.style = 'Table Grid'
        hdr_cells = table.rows[0].cells
        hdr_cells[0].text = 'Algorithm'
        hdr_cells[1].text = 'Success Rate'
        hdr_cells[2].text = 'Avg Time (ms)'
        hdr_cells[3].text = 'Avg Nodes'
        hdr_cells[4].text = 'Avg Path Length'
        hdr_cells[5].text = 'Avg Memory (KB)'
        
        # Calculate overall stats
        overall_stats = {}
        for algo in self.algorithms:
            overall_stats[algo] = {
                "runs": 0, "successes": 0, "total_time": 0.0,
                "total_nodes": 0, "total_path_length": 0, "total_memory": 0.0
            }
        
        # Aggregate stats across all test types
        for test_type in test_types:
            for algo in self.algorithms:
                if algo in performance_by_type[test_type]:
                    stats = performance_by_type[test_type][algo]
                    overall_stats[algo]["runs"] += stats["runs"]
                    overall_stats[algo]["successes"] += stats["successes"]
                    overall_stats[algo]["total_time"] += stats["total_time"]
                    overall_stats[algo]["total_nodes"] += stats["total_nodes"]
                    overall_stats[algo]["total_path_length"] += stats["total_path_length"]
                    overall_stats[algo]["total_memory"] += stats["total_memory"]
        
        # Add rows with overall stats
        for algo in sorted(self.algorithms):
            stats = overall_stats[algo]
            row_cells = table.add_row().cells
            row_cells[0].text = algo
            
            success_rate = f"{(stats['successes'] / stats['runs'] * 100):.1f}%" if stats['runs'] > 0 else "N/A"
            avg_time = f"{(stats['total_time'] / stats['successes']):.2f}" if stats['successes'] > 0 else "N/A"
            avg_nodes = f"{(stats['total_nodes'] / stats['successes']):.1f}" if stats['successes'] > 0 else "N/A"
            avg_path = f"{(stats['total_path_length'] / stats['successes']):.1f}" if stats['successes'] > 0 else "N/A"
            avg_memory = f"{(stats['total_memory'] / stats['successes']):.2f}" if stats['successes'] > 0 else "N/A"
            
            row_cells[1].text = success_rate
            row_cells[2].text = avg_time
            row_cells[3].text = avg_nodes
            row_cells[4].text = avg_path
            row_cells[5].text = avg_memory
        
        doc.add_paragraph(
            'The table above summarizes the overall performance of each algorithm across all test cases.'
        )
        
        # Add performance by grid type section (if test types exist)
        if test_types:
            doc.add_heading('Performance by Test Type', level=1)
            
            # Analyze each test type
            for test_type in sorted(test_types):
                # Add test type heading
                doc.add_heading(f'{test_type.upper()} Tests', level=2)
                
                # Create table for this test type
                table = doc.add_table(rows=1, cols=6)
                table.style = 'Table Grid'
                hdr_cells = table.rows[0].cells
                hdr_cells[0].text = 'Algorithm'
                hdr_cells[1].text = 'Success Rate'
                hdr_cells[2].text = 'Avg Time (ms)'
                hdr_cells[3].text = 'Avg Nodes'
                hdr_cells[4].text = 'Avg Path Length'
                hdr_cells[5].text = 'Avg Memory (KB)'
                
                # Add data for each algorithm
                for algo in sorted(self.algorithms):
                    if algo in performance_by_type[test_type]:
                        perf = performance_by_type[test_type][algo]
                        row_cells = table.add_row().cells
                        row_cells[0].text = algo
                        
                        success_rate = f"{(perf['successes'] / perf['runs'] * 100):.1f}%" if perf['runs'] > 0 else "N/A"
                        avg_time = f"{(perf['total_time'] / perf['successes']):.2f}" if perf['successes'] > 0 else "N/A"
                        avg_nodes = f"{(perf['total_nodes'] / perf['successes']):.1f}" if perf['successes'] > 0 else "N/A"
                        avg_path = f"{(perf['total_path_length'] / perf['successes']):.1f}" if perf['successes'] > 0 else "N/A"
                        avg_memory = f"{(perf['total_memory'] / perf['successes']):.2f}" if perf['successes'] > 0 else "N/A"
                        
                        row_cells[1].text = success_rate
                        row_cells[2].text = avg_time
                        row_cells[3].text = avg_nodes
                        row_cells[4].text = avg_path
                        row_cells[5].text = avg_memory
                
                # Add recommendations for this test type
                doc.add_heading(f'Recommendations for {test_type.upper()} Tests', level=3)
                
                # Find best algorithms
                best_overall = self._find_best_overall(performance_by_type[test_type])
                fastest = self._find_fastest(performance_by_type[test_type])
                best_memory = self._find_best_memory(performance_by_type[test_type])
                
                # Add recommendation paragraphs
                if best_overall:
                    doc.add_paragraph(f'• Best Overall Algorithm: {best_overall}')
                if fastest:
                    doc.add_paragraph(f'• Fastest Algorithm: {fastest}')
                if best_memory:
                    doc.add_paragraph(f'• Most Memory Efficient: {best_memory}')
        
        # Add algorithm descriptions section
        doc.add_heading('Algorithm Descriptions', level=1)
        
        doc.add_heading('Depth-First Search (DFS)', level=2)
        doc.add_paragraph(
            'DFS explores as far as possible along each branch before backtracking. '
            'It uses a stack (LIFO) data structure and is memory efficient but may not find the shortest path.'
        )
        
        doc.add_heading('Breadth-First Search (BFS)', level=2)
        doc.add_paragraph(
            'BFS explores all neighbors at the present depth before moving to nodes at the next depth level. '
            'It uses a queue (FIFO) data structure and guarantees the shortest path in unweighted graphs.'
        )
        
        doc.add_heading('Greedy Best-First Search (GBFS)', level=2)
        doc.add_paragraph(
            'GBFS selects nodes to expand based solely on a heuristic function that estimates the cost to reach the goal. '
            'It can be fast but does not guarantee optimal paths.'
        )
        
        doc.add_heading('A* Search (AS)', level=2)
        doc.add_paragraph(
            'A* combines actual cost from start (g) with heuristic cost to goal (h) using f = g + h. '
            'It guarantees the optimal path if the heuristic is admissible and consistent.'
        )
        
        doc.add_heading('Iterative Deepening Depth-First Search (IDDFS)', level=2)
        doc.add_paragraph(
            'IDDFS combines the space efficiency of DFS with the completeness and optimality of BFS '
            'by repeatedly performing depth-limited DFS with increasing depth limits.'
        )
        
        doc.add_heading('Iterative Deepening A* (IDAS)', level=2)
        doc.add_paragraph(
            'IDAS applies iterative deepening to A* search, using f-cost thresholds instead of depth limits. '
            'It combines the optimality of A* with improved memory efficiency.'
        )
        
        # Save the report
        doc.save(output_file)
        print(f"Documentation generated: {output_file}")
        
        return output_file

    def _find_best_overall(self, algorithms_perf):
        """Find the best overall algorithm balancing success rate, speed, and memory."""
        candidates = []
        
        for algo, perf in algorithms_perf.items():
            if perf.get("runs", 0) > 0 and perf.get("successes", 0):
                success_rate = perf.get("successes", 0) / perf.get("runs", 1) * 100
                
                if perf.get("successes", 0) > 0:
                    avg_time = perf.get("total_time", 0) / perf.get("successes", 1)
                    avg_memory = perf.get("total_memory", 0) / perf.get("successes", 1)
                    
                    # Lower is better - normalize and weight the score components
                    score = (
                        (100 - success_rate) * 0.4 +  # Success rate (40% weight)
                        (min(avg_time / 100, 1.0)) * 0.3 +  # Time (30% weight)
                        (min(avg_memory / 1000, 1.0)) * 0.3  # Memory (30% weight)
                    )
                    
                    candidates.append((algo, score))
        
        if candidates:
            return min(candidates, key=lambda x: x[1])[0]
        return None

    def _find_fastest(self, algorithms_perf):
        """Find the fastest algorithm among those with good success rates."""
        best_time = float('inf')
        best_algo = None
        
        for algo, perf in algorithms_perf.items():
            if perf.get("runs", 0) > 0 and perf.get("successes", 0) > 0:
                avg_time = perf.get("total_time", 0) / perf.get("successes", 1)
                if avg_time < best_time:
                    best_time = avg_time
                    best_algo = algo
        
        return best_algo

    def _find_best_memory(self, algorithms_perf):
        """Find the algorithm with lowest memory usage among those with good success rates."""
        best_memory = float('inf')
        best_algo = None
        
        for algo, perf in algorithms_perf.items():
            if perf.get("runs", 0) > 0 and perf.get("successes", 0) > 0:
                avg_memory = perf.get("total_memory", 0) / perf.get("successes", 1)
                if avg_memory < best_memory:
                    best_memory = avg_memory
                    best_algo = algo
        
        return best_algo


def main():
    """Main entry point for the documentation generator."""
    # Get Excel file from command line or use default
    excel_file = sys.argv[1] if len(sys.argv) > 1 else "testResult.xlsx"
    
    print(f"Search Algorithm Documentation Generator")
    print(f"   Reading from: {excel_file}")
    print()
    
    # Create generator and generate report
    generator = SearchAlgorithmDocGenerator(excel_file)
    output_file = generator.generate_report()
    
    if output_file:
        print()
        print(f"Success! Documentation saved to: {output_file}")
        print(f"   Open the file to view the performance analysis report.")
    else:
        print()
        print("Failed to generate documentation.")
        print("   Please ensure you have test results in an Excel file.")


if __name__ == "__main__":
    main()
