# 古晋交通事故分类与路线规划

本项目使用古晋市中心的 OpenStreetMap 路网，根据事故路段的预计延误，用 A* 或 IDA* 搜索路线。Flask 网页版支持用 ResNet50 或 ViT-B/16 对上传的照片分类。Tkinter 桌面版支持手动设置事故等级。

## 在 Windows 上运行

在项目根目录打开 PowerShell。以下命令使用 Python 3.13，并安装 CPU 版 PyTorch，无需 NVIDIA 显卡。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install torch==2.9.0 torchvision==0.24.0 --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe web_ics.py
```

打开 [http://127.0.0.1:5000/](http://127.0.0.1:5000/)。选择起点、终点和模型，上传照片，可选填事故路段，然后提交查询。地图底图需要网络连接。

网页版在项目根目录读取以下权重文件。使用 Git LFS 克隆项目后，如果本地只有 LFS 指针文件，请执行 `git lfs pull`。

- `resNet_best_model_finetune.pth`
- `ViT_B_16_best_model_finetune.pth`

启动桌面版或运行现有路线测试：

```powershell
.\.venv\Scripts\python.exe ics_gui.py
.\.venv\Scripts\python.exe -X utf8 test_intersection_search.py
```

道路数据来自 [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)。

## 首次上传到 GitHub

在 GitHub 上创建一个空仓库。创建时将 README、.gitignore 和许可证选项留空。以下命令适用于尚未初始化 Git 的项目目录。把远程地址换成你仓库的 HTTPS 地址。

```powershell
git init -b main
git lfs install --local
git add .
git status --short
git lfs ls-files
git commit -m "Initial project setup"
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```

提交前检查 `git lfs ls-files` 是否列出两个 `.pth` 文件。项目的 `.gitattributes` 已配置 Git LFS。ViT 权重约 327 MiB，超过 GitHub 普通 Git 文件的 100 MiB 上限。

- [GitHub 上传本地项目说明](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github)
- [Git LFS 配置说明](https://docs.github.com/en/repositories/working-with-files/managing-large-files/configuring-git-large-file-storage)
