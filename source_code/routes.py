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


def selecting_rout(matrix, countries):

    if len(countries) == 0:
        rout = all_countries(matrix)

# Countries is a 1D list, I have to convert it to 2D distance matrix in order to put into nearest naibour algorithm
    else:
        indices = [0] + countries
        new_matrix = []

        for i in indices:
            row = []

            for j in indices:
                row.append(matrix[i, j])

            new_matrix.append(row)

        new_matrix = np.array(new_matrix)
        rout = all_countries(new_matrix)
    return rout

"""Uses the Greedy Nearest Neighbor algorithm to generate a short route by visiting the nearest unvisited country at each step, starting and ending at the North Pole."""
def all_countries(matrix):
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
