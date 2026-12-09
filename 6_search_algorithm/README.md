# AI-Group A2A Graph Search Project

This project reads node coordinates, weighted directed edges, a start node, and goal nodes from a text file. It compares the search results of DFS, BFS, GBFS, A* (`AS`), IDDFS, and IDA* (`IDAS`). `PathFinder-test.txt` provides an example with two goal nodes.

## Set up on Windows

Open PowerShell in the folder containing `search.py`. The project uses Python 3. To run the graphical interface, use a Python installation with Tcl/Tk support.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run the program

```powershell
# Run A* from the command line with the sample input file
.\.venv\Scripts\python.exe search.py PathFinder-test.txt AS

# Open the graphical interface, then select an input file and an algorithm
.\.venv\Scripts\python.exe visualizer.py

# Run the test cases in the testcase folder and generate testResult.xlsx
.\.venv\Scripts\python.exe run_tests.py

# Generate Search_Algorithm_Analysis.docx from the Excel results
.\.venv\Scripts\python.exe generate_docs.py
```

The command-line search and graphical interface use the Python standard library. The third-party packages in `requirements.txt` are used for batch testing and report generation.
