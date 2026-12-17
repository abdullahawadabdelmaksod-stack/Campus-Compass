# Campus Compass

A desktop campus navigation app built with Python, Tkinter and Matplotlib. Explore an interactive campus map and compare route-finding algorithms.

## Features

- Interactive map of 26 locations and 51 walkways.
- Route distance, directions and search diagnostics.
- BFS, Uniform Cost Search (UCS) and A* comparison.
- Animated search visualization.
- Close walkways and recalculate routes.
- Optional step-free routing.
- Pan and zoom the map.

## Algorithms

- **BFS** finds a route with the fewest walkways.
- **UCS** finds the route with the lowest total distance.
- **A\*** finds the shortest route using straight-line distance to guide its search.

## Requirements

- Python 3.10 or newer
- Tkinter
- Matplotlib

## Run

On Windows:

```powershell
py -m pip install matplotlib
py main.py
```

On macOS or Linux:

```bash
python3 -m pip install matplotlib
python3 main.py
```

## Use the map

Choose a start, destination and algorithm, then show or animate the route. You can also select locations directly on the map: left-click to set the destination and right-click to set the start. Use the sidebar to enable step-free routes or close a walkway.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Project structure

```text
main.py
core/
  campus.py
  search_algorithms.py
ui/
tests/
```
