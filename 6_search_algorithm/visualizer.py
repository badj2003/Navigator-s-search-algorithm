import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import math
from search import parse_input
from DFS import DFS_search
from BFS import BFS_search
from GBFS import GBFS_search
from AS import AS_search
from IDDFS import IDDFS_search
from IDAS import IDAS_search


class GraphVisualizer:
    def __init__(self, root):
        self.root = root
        self.root.title("Search Algorithm Visualizer")
        self.root.geometry("1200x800")
        
        # Data storage
        self.graph = {}
        self.node_coords = {}
        self.start_node = None
        self.goals = []
        self.current_path = None
        self.nodes_created = 0
        
        # Canvas settings
        self.canvas_width = 900
        self.canvas_height = 700
        self.margin = 50
        self.node_radius = 20
        
        self.setup_ui()
        
    def setup_ui(self):
        # Top control panel
        control_frame = tk.Frame(self.root, bg='lightgray', padx=10, pady=10)
        control_frame.pack(side=tk.TOP, fill=tk.X)
        
        # File selection
        tk.Button(control_frame, text="Load Test File", command=self.load_file, 
                 bg='#4CAF50', fg='white', font=('Arial', 10, 'bold')).pack(side=tk.LEFT, padx=5)
        
        self.file_label = tk.Label(control_frame, text="No file loaded", 
                                   bg='lightgray', font=('Arial', 9))
        self.file_label.pack(side=tk.LEFT, padx=10)
        
        # Algorithm selection
        tk.Label(control_frame, text="Algorithm:", bg='lightgray', 
                font=('Arial', 10, 'bold')).pack(side=tk.LEFT, padx=(20, 5))
        
        self.algorithm_var = tk.StringVar(value="BFS")
        algorithms = ["DFS", "BFS", "GBFS", "AS", "IDDFS", "IDAS"]
        self.algo_dropdown = ttk.Combobox(control_frame, textvariable=self.algorithm_var, 
                                          values=algorithms, state='readonly', width=10)
        self.algo_dropdown.pack(side=tk.LEFT, padx=5)
        
        # Run button
        tk.Button(control_frame, text="Run Search", command=self.run_search,
                 bg='#2196F3', fg='white', font=('Arial', 10, 'bold')).pack(side=tk.LEFT, padx=10)
        
        # Clear button
        tk.Button(control_frame, text="Clear", command=self.clear_visualization,
                 bg='#f44336', fg='white', font=('Arial', 10, 'bold')).pack(side=tk.LEFT, padx=5)
        
        # Main container
        main_frame = tk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Canvas for graph visualization
        canvas_frame = tk.Frame(main_frame, bg='white', relief=tk.SUNKEN, borderwidth=2)
        canvas_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.canvas = tk.Canvas(canvas_frame, width=self.canvas_width, 
                               height=self.canvas_height, bg='white')
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # Info panel
        info_frame = tk.Frame(main_frame, bg='#f5f5f5', width=250, relief=tk.SUNKEN, borderwidth=2)
        info_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
        info_frame.pack_propagate(False)
        
        tk.Label(info_frame, text="Search Results", bg='#f5f5f5', 
                font=('Arial', 12, 'bold')).pack(pady=10)
        
        # Results display
        self.info_text = tk.Text(info_frame, wrap=tk.WORD, font=('Courier', 9), 
                                bg='#ffffff', relief=tk.FLAT, padx=10, pady=10)
        self.info_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
    def load_file(self):
        """Load a test file and parse the graph."""
        filename = filedialog.askopenfilename(
            title="Select Test File",
            initialdir="testcase",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        
        if not filename:
            return
            
        try:
            self.graph, self.node_coords, self.start_node, self.goals = parse_input(filename)
            
            # Update UI
            import os
            self.file_label.config(text=f"Loaded: {os.path.basename(filename)}")
            self.current_path = None
            self.nodes_created = 0
            
            # Draw the graph
            self.draw_graph()
            
            # Update info
            self.update_info(f"File loaded successfully!\n\n"
                           f"Nodes: {len(self.node_coords)}\n"
                           f"Edges: {sum(len(v) for v in self.graph.values())}\n"
                           f"Start: {self.start_node}\n"
                           f"Goals: {', '.join(map(str, self.goals))}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load file:\n{str(e)}")
    
    def normalize_coords(self):
        """Normalize node coordinates to fit canvas with margins."""
        if not self.node_coords:
            return {}
            
        # Find min/max coordinates
        xs = [coord[0] for coord in self.node_coords.values()]
        ys = [coord[1] for coord in self.node_coords.values()]
        
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        
        # Calculate scaling factors
        width_range = max_x - min_x if max_x != min_x else 1
        height_range = max_y - min_y if max_y != min_y else 1
        
        canvas_width = self.canvas_width - 2 * self.margin
        canvas_height = self.canvas_height - 2 * self.margin
        
        scale = min(canvas_width / width_range, canvas_height / height_range) * 0.8
        
        # Normalize coordinates
        normalized = {}
        for node, (x, y) in self.node_coords.items():
            norm_x = self.margin + (x - min_x) * scale + (canvas_width - (max_x - min_x) * scale) / 2
            norm_y = self.margin + (y - min_y) * scale + (canvas_height - (max_y - min_y) * scale) / 2
            normalized[node] = (norm_x, norm_y)
            
        return normalized
    
    def draw_graph(self):
        """Draw the graph on canvas."""
        self.canvas.delete("all")
        
        if not self.node_coords:
            return
            
        normalized_coords = self.normalize_coords()
        
        # Draw edges first (so they appear behind nodes)
        for node, neighbors in self.graph.items():
            if node not in normalized_coords:
                continue
            x1, y1 = normalized_coords[node]
            
            for neighbor, weight in neighbors:
                if neighbor not in normalized_coords:
                    continue
                x2, y2 = normalized_coords[neighbor]
                
                # Check if this edge is in the path
                edge_color = '#cccccc'
                edge_width = 2
                
                if self.current_path and node in self.current_path:
                    node_idx = self.current_path.index(node)
                    if node_idx < len(self.current_path) - 1 and self.current_path[node_idx + 1] == neighbor:
                        edge_color = '#FF5722'
                        edge_width = 4
                
                # Draw arrow
                self.canvas.create_line(x1, y1, x2, y2, fill=edge_color, 
                                       width=edge_width, arrow=tk.LAST, 
                                       arrowshape=(10, 12, 5))
                
                # Draw weight label with background rectangle
                mid_x, mid_y = (x1 + x2) / 2, (y1 + y2) / 2
                # Draw white rectangle background for weight label
                self.canvas.create_rectangle(mid_x - 10, mid_y - 15, 
                                             mid_x + 10, mid_y - 5,
                                             fill='white', outline='')
                self.canvas.create_text(mid_x, mid_y - 10, text=str(weight), 
                                       fill='#666666', font=('Arial', 8, 'bold'))
        
        # Draw nodes
        for node, (x, y) in normalized_coords.items():
            # Determine node color
            if node == self.start_node:
                color = '#4CAF50'  # Green for start
                outline = '#2E7D32'
            elif node in self.goals:
                color = '#2196F3'  # Blue for goals
                outline = '#1565C0'
            elif self.current_path and node in self.current_path:
                color = '#FF9800'  # Orange for path nodes
                outline = '#E65100'
            else:
                color = '#ffffff'  # White for other nodes
                outline = '#666666'
            
            # Draw node circle
            self.canvas.create_oval(x - self.node_radius, y - self.node_radius,
                                   x + self.node_radius, y + self.node_radius,
                                   fill=color, outline=outline, width=3)
            
            # Draw node label
            self.canvas.create_text(x, y, text=str(node), 
                                   font=('Arial', 12, 'bold'), fill='black')
        
        # Draw legend
        self.draw_legend()
    
    def draw_legend(self):
        """Draw legend on canvas."""
        legend_x = 20
        legend_y = self.canvas_height - 100
        
        # Legend items
        items = [
            ("Start Node", '#4CAF50'),
            ("Goal Node", '#2196F3'),
            ("Path Node", '#FF9800'),
            ("Other Node", '#ffffff')
        ]
        
        for i, (label, color) in enumerate(items):
            y_pos = legend_y + i * 25
            self.canvas.create_oval(legend_x, y_pos, legend_x + 15, y_pos + 15,
                                   fill=color, outline='#666666', width=2)
            self.canvas.create_text(legend_x + 25, y_pos + 7, text=label, 
                                   anchor=tk.W, font=('Arial', 9))
    
    def run_search(self):
        """Run the selected search algorithm."""
        if not self.graph or not self.node_coords:
            messagebox.showwarning("Warning", "Please load a test file first!")
            return
        
        algorithm = self.algorithm_var.get()
        
        try:
            # Run the appropriate algorithm
            if algorithm == "DFS":
                path, nodes_created = DFS_search(self.graph, self.start_node, self.goals)
            elif algorithm == "BFS":
                path, nodes_created = BFS_search(self.graph, self.start_node, self.goals)
            elif algorithm == "GBFS":
                path, nodes_created = GBFS_search(self.graph, self.start_node, 
                                                  self.goals, self.node_coords)
            elif algorithm == "AS":
                path, nodes_created = AS_search(self.graph, self.start_node, 
                                               self.goals, self.node_coords)
            elif algorithm == "IDDFS":
                path, nodes_created = IDDFS_search(self.graph, self.start_node, self.goals)
            elif algorithm == "IDAS":
                path, nodes_created = IDAS_search(self.graph, self.start_node, 
                                                  self.goals, self.node_coords)
            else:
                messagebox.showerror("Error", f"Unknown algorithm: {algorithm}")
                return
            
            # Store results
            self.current_path = path
            self.nodes_created = nodes_created
            
            # Redraw with path highlighted
            self.draw_graph()
            
            # Update info panel
            if path:
                path_length = len(path) - 1
                path_str = " → ".join(map(str, path))
                
                # Calculate total cost
                total_cost = 0
                for i in range(len(path) - 1):
                    node = path[i]
                    next_node = path[i + 1]
                    for neighbor, weight in self.graph.get(node, []):
                        if neighbor == next_node:
                            total_cost += weight
                            break
                
                result_text = (f"Algorithm: {algorithm}\n"
                             f"{'='*30}\n\n"
                             f"✓ Path Found!\n\n"
                             f"Path: {path_str}\n\n"
                             f"Path Length: {path_length} edges\n"
                             f"Total Cost: {total_cost}\n"
                             f"Nodes Created: {nodes_created}\n"
                             f"Goal Reached: {path[-1]}")
            else:
                result_text = (f"Algorithm: {algorithm}\n"
                             f"{'='*30}\n\n"
                             f"✗ No Path Found!\n\n"
                             f"Nodes Created: {nodes_created}\n"
                             f"The goal is unreachable from\nthe start node.")
            
            self.update_info(result_text)
            
        except Exception as e:
            messagebox.showerror("Error", f"Search failed:\n{str(e)}")
    
    def clear_visualization(self):
        """Clear the current path visualization."""
        self.current_path = None
        self.nodes_created = 0
        self.draw_graph()
        
        if self.graph:
            self.update_info(f"Visualization cleared.\n\n"
                           f"Nodes: {len(self.node_coords)}\n"
                           f"Edges: {sum(len(v) for v in self.graph.values())}\n"
                           f"Start: {self.start_node}\n"
                           f"Goals: {', '.join(map(str, self.goals))}\n\n"
                           f"Select an algorithm and\nclick 'Run Search'")
        else:
            self.update_info("No file loaded.\n\nClick 'Load Test File'\nto begin.")
    
    def update_info(self, text):
        """Update the info panel with new text."""
        self.info_text.delete(1.0, tk.END)
        self.info_text.insert(1.0, text)


def main():
    root = tk.Tk()
    app = GraphVisualizer(root)
    root.mainloop()


if __name__ == "__main__":
    main()
