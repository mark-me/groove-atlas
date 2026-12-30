"""Divides the points of a graph in groups with more ties to each other than to the rest."""

import random

import igraph as ig


def leiden(graph: ig.Graph, weights: list, resolution: float = 1.0) -> ig.VertexClustering:
    """The Leiden method, always with the same dice, so the same collection gives the same groups.

    Args:
        graph (ig.Graph): The points and their ties.
        weights (list): How strong each tie is.
        resolution (float): The higher, the more and the smaller the groups.
    """
    ig.set_random_number_generator(random.Random(1))
    try:
        return graph.community_leiden(objective_function="modularity", weights=weights, resolution=resolution, n_iterations=10)
    finally:
        ig.set_random_number_generator(random)
