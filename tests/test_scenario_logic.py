"""Offline smoke tests for scenario scaling and reverse-graph routing."""
import unittest
import networkx as nx


class ScenarioLogicTests(unittest.TestCase):
    def test_congestion_scenarios_are_monotonic(self):
        baseline = 12.0
        moderate = baseline / 0.75
        severe = baseline / 0.50
        self.assertGreaterEqual(moderate, baseline)
        self.assertGreaterEqual(severe, moderate)
        self.assertAlmostEqual(moderate, 16.0)
        self.assertAlmostEqual(severe, 24.0)

    def test_reverse_graph_routes_from_shelter_to_origin_node(self):
        # Original directed path: 1 -> 2 -> 3 (shelter).
        graph = nx.DiGraph()
        graph.add_edge(1, 2, travel_min=3.0)
        graph.add_edge(2, 3, travel_min=4.0)
        graph.add_edge(1, 4, travel_min=9.0)
        reversed_graph = graph.reverse(copy=True)
        distances = nx.multi_source_dijkstra_path_length(reversed_graph, [3], weight="travel_min")
        self.assertEqual(distances[2], 4.0)
        self.assertEqual(distances[1], 7.0)
        self.assertNotIn(4, distances)

    def test_edge_removal_cannot_improve_shortest_path(self):
        graph = nx.DiGraph()
        graph.add_edge(1, 2, travel_min=2.0)
        graph.add_edge(2, 3, travel_min=2.0)
        graph.add_edge(1, 3, travel_min=10.0)
        original = nx.shortest_path_length(graph, 1, 3, weight="travel_min")
        graph.remove_edge(2, 3)
        disrupted = nx.shortest_path_length(graph, 1, 3, weight="travel_min")
        self.assertGreaterEqual(disrupted, original)


if __name__ == "__main__":
    unittest.main()
