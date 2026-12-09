# AI-Group A2A 图搜索项目

从文本文件读取节点坐标、带权有向边、起点和目标，比较 DFS、BFS、GBFS、A*（`AS`）、IDDFS 和 IDA*（`IDAS`）的搜索结果。`PathFinder-test.txt` 提供了一个带有两个目标的示例。

## Windows 环境配置

在包含 `search.py` 的目录中打开 PowerShell。项目使用 Python 3，图形界面需要安装带 Tcl/Tk 的 Python。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 运行

```powershell
# 命令行示例
.\.venv\Scripts\python.exe search.py PathFinder-test.txt AS

# 打开图形界面，在窗口中选择输入文件和算法
.\.venv\Scripts\python.exe visualizer.py

# 批量运行 testcase 目录中的用例，生成 testResult.xlsx
.\.venv\Scripts\python.exe run_tests.py

# 根据 Excel 结果生成 Search_Algorithm_Analysis.docx
.\.venv\Scripts\python.exe generate_docs.py
```

命令行搜索和图形界面使用 Python 标准库。`requirements.txt` 中的第三方依赖用于批量测试和报告生成。
