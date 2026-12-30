# SantaMap

An animated delivery planner with 195 stops. Santa starts at the North Pole and returns home. In All countries mode the nearest unvisited location wins each step. This greedy method does not guarantee the shortest possible tour. Select countries lets you search by name or code and change the order using Up and Down.

## Run

From the project root in a Python 3.12 virtual environment

    python -m pip install -r requirements.txt
    python main.py

Click Countries, choose a mode, then Done and Run. Space pauses and resumes. The speed button changes playback speed.

## Code guide

- main.py starts the application.
- source_code/database.py reads data/santamap.db in read-only mode, using locations ordered by id. The CSV fallback is data/countries_clean.csv. Both use cca3, name, latitude, longitude and an optional first North Pole record.
- source_code/routes.py computes great-circle distances in kilometers using the haversine formula and a 6371 km Earth radius. The app uses data/distance_matrix.npy when its shape and values match the calculated matrix. Look for + NPY in the header.
- source_code/flight.py handles input, drawing and animation. The generated artwork and manually positioned pins are illustrative. Distances use geographic coordinates.
- tests/test_flight.py checks routing, animation and matrix validation with a temporary SQLite database. Run python -m unittest -v.

Demo mode uses bundled countryinfo-based sample coordinates with manual additions including Palestine. Results may differ from the notebook.

## Notebook

The updater copies the local Untitled.ipynb to notebooks/analysis.ipynb and adds a first cell to run relative data paths from the project root. Use the new copy going forward. The original and Flight folder remain available for reference. Close Jupyter before installing. Review notebook outputs before publishing.
