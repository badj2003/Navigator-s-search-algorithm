# Kuching Incident Classification and Route Planning

This project uses OpenStreetMap road data for central Kuching to find routes with A* or IDA*. The Flask web app classifies accident photos using ResNet50 or ViT-B/16 and uses the predicted severity to estimate delays on a selected road segment. The Tkinter desktop app lets you set accident severity manually.

## Set up on Windows

Open PowerShell in the folder containing `web_ics.py` and `requirements.txt`. Use Python 3.13 with Tcl/Tk installed if you plan to launch the desktop app.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install torch==2.9.0 torchvision==0.24.0 --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

These commands install the CPU version of PyTorch, so you can run the web app without a GPU. Run the setup once for each new virtual environment.

## Run the web app

1. Check that both model weights are next to `web_ics.py`: `resNet_best_model_finetune.pth` and `ViT_B_16_best_model_finetune.pth`. If you cloned the repository and only have Git LFS pointer files, run `git lfs pull`.
2. Start Flask from PowerShell.

   ```powershell
   .\.venv\Scripts\python.exe web_ics.py
   ```

3. Open [http://127.0.0.1:5000/](http://127.0.0.1:5000/) in your browser.
4. Choose a start point, a destination, a search algorithm, and a classifier. Upload an accident photo. To apply the predicted delay to your route search, select the road segment where the accident occurred.
5. Click **Find Best Path & Update Map** to see the estimated travel times and highlighted routes.

Keep PowerShell open while using the app. Press **Ctrl+C** in PowerShell to stop it. The map tiles require an internet connection.

## Run the desktop app

```powershell
.\.venv\Scripts\python.exe ics_gui.py
```

Choose a start point, a destination, and a search algorithm. To include an accident, select its road segment and severity, then click **Apply Accident Update**. Click **Find Best Path & Show Map** to calculate the route and open it in your browser.

## Run the route tests

```powershell
.\.venv\Scripts\python.exe -X utf8 test_intersection_search.py
```

Road data is provided by [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).
