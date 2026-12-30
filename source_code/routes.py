"""Location zero is always the North Pole."""

import numpy as np


def distances(rows):
    """Haversine distances in km. Each row is (code, name, latitude, longitude)."""
    lat, lon = np.radians([r[2:] for r in rows]).T
    a = (
        np.sin((lat[:, None] - lat) / 2) ** 2
        + np.cos(lat[:, None]) * np.cos(lat) * np.sin((lon[:, None] - lon) / 2) ** 2
    )
    matrix = 12742 * np.arcsin(np.sqrt(a.clip(0, 1)))
    if not np.isfinite(matrix).all():
        raise ValueError("Check location coordinates for missing values")
    return matrix


def selected_countries(chosen):
    return [0, *chosen, 0] if chosen else [0]


def all_countries(matrix):
    """Greedy nearest neighbor. A short route, with no optimality guarantee."""
    route = [0]
    visited = {0}
    for _ in range(len(matrix) - 1):
        current = route[-1]
        minimum = float("inf")
        for j in range(len(matrix)):
            if j not in visited and matrix[current, j] < minimum:
                minimum = matrix[current, j]
                nearest = j
        visited.add(nearest)
        route.append(nearest)
    return route + [0]
