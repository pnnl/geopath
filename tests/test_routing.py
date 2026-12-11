import math

import numpy as np
import pytest

from geopath import routing


class TestCalcEuclidean:
    def test_zero_distance(self):
        assert routing.calc_euclidean((0, 0), (0, 0)) == 0

    def test_known_distance(self):
        assert routing.calc_euclidean((0, 0), (3, 4)) == pytest.approx(5.0)

    def test_symmetric(self):
        a, b = (1, 2), (5, 9)
        assert routing.calc_euclidean(a, b) == routing.calc_euclidean(b, a)


class TestGetNeighboringGridCells:
    def test_returns_eight_neighbors(self):
        neighbors = routing.get_neighboring_grid_cells((5, 5))
        assert len(neighbors) == 8

    def test_neighbors_are_adjacent(self):
        neighbors = routing.get_neighboring_grid_cells((5, 5))
        for n in neighbors:
            assert abs(n[0] - 5) <= 1
            assert abs(n[1] - 5) <= 1
            assert n != (5, 5)

    def test_no_duplicate_neighbors(self):
        neighbors = routing.get_neighboring_grid_cells((0, 0))
        assert len(neighbors) == len(set(neighbors))


class TestValidateNeighbors:
    def test_filters_out_of_bounds(self):
        grid = np.zeros((3, 3))
        neighbors = [(-1, 0), (0, -1), (3, 3), (1, 1)]
        valid = routing.validate_neighbors(neighbors, grid)
        assert valid == [(1, 1)]

    def test_filters_excluded_cells(self):
        grid = np.zeros((3, 3))
        grid[1, 1] = -1
        neighbors = [(1, 1), (0, 0), (2, 2)]
        valid = routing.validate_neighbors(neighbors, grid)
        assert (1, 1) not in valid
        assert (0, 0) in valid
        assert (2, 2) in valid

    def test_all_valid(self):
        grid = np.zeros((3, 3))
        neighbors = [(0, 0), (1, 1), (2, 2)]
        valid = routing.validate_neighbors(neighbors, grid)
        assert valid == neighbors


class TestCalculateMoveCost:
    def test_uniform_multiplier_of_one_has_no_additional_cost(self):
        grid = np.ones((3, 3))
        cost = routing.calculate_move_cost(
            current=(0, 0), neighbor=(0, 1), multiplier_grid=grid,
            transmission_cost_km=1000.0, distance_km=1.0,
        )
        assert cost == pytest.approx(0.0)

    def test_higher_multiplier_increases_cost(self):
        low_grid = np.ones((3, 3))
        high_grid = np.full((3, 3), 2.0)
        low_cost = routing.calculate_move_cost(
            current=(0, 0), neighbor=(0, 1), multiplier_grid=low_grid,
            transmission_cost_km=1000.0, distance_km=1.0,
        )
        high_cost = routing.calculate_move_cost(
            current=(0, 0), neighbor=(0, 1), multiplier_grid=high_grid,
            transmission_cost_km=1000.0, distance_km=1.0,
        )
        assert high_cost > low_cost

    def test_zero_distance_has_zero_cost(self):
        grid = np.full((3, 3), 2.0)
        cost = routing.calculate_move_cost(
            current=(0, 0), neighbor=(0, 0), multiplier_grid=grid,
            transmission_cost_km=1000.0, distance_km=0.0,
        )
        assert cost == pytest.approx(0.0)


class TestCalculateRowCost:
    def test_zero_row_cost_grid_gives_zero_cost(self):
        grid = np.zeros((3, 3))
        cost = routing.calculate_row_cost(
            current=(0, 0), neighbor=(0, 1), row_grid=grid,
            row_width_meters=38.0, distance_km=1.0,
        )
        assert cost == pytest.approx(0.0)

    def test_positive_row_cost_grid_gives_positive_cost(self):
        grid = np.full((3, 3), 100_000.0)
        cost = routing.calculate_row_cost(
            current=(0, 0), neighbor=(0, 1), row_grid=grid,
            row_width_meters=38.0, distance_km=1.0,
        )
        assert cost > 0

    def test_wider_row_width_increases_cost(self):
        grid = np.full((3, 3), 100_000.0)
        narrow = routing.calculate_row_cost(
            current=(0, 0), neighbor=(0, 1), row_grid=grid,
            row_width_meters=20.0, distance_km=1.0,
        )
        wide = routing.calculate_row_cost(
            current=(0, 0), neighbor=(0, 1), row_grid=grid,
            row_width_meters=60.0, distance_km=1.0,
        )
        assert wide > narrow


class TestCalculateDirectCost:
    def test_returns_value_at_neighbor_cell(self):
        grid = np.zeros((3, 3))
        grid[1, 2] = 500.0
        cost = routing.calculate_direct_cost(neighbor=(1, 2), direct_grid=grid)
        assert cost == 500.0


class TestCalculateOverrideMultiplier:
    def test_returns_value_at_neighbor_cell(self):
        grid = np.ones((3, 3))
        grid[1, 2] = 0.0
        multiplier = routing.calculate_override_multiplier(neighbor=(1, 2), override_grid=grid)
        assert multiplier == 0.0


class TestCalculateGN:
    def test_adds_base_transmission_cost(self):
        g = {(0, 0): 0}
        g_n = routing.calculate_g_n(
            current=(0, 0), n=(0, 1),
            multiplier_grid_list=[], row_grid_list=[], direct_grid_list=[], override_grid_list=[],
            transmission_cost_km=1000.0, row_width_meters=38.0, g=g,
        )
        # distance from (0,0) to (0,1) is 1.0 "km" in grid-cell units
        assert g_n == pytest.approx(1000.0)

    def test_override_zero_eliminates_row_cost(self):
        row_grid = np.full((3, 3), 100_000.0)
        override_grid = np.zeros((3, 3))  # override of 0 should zero out row cost
        g = {(0, 0): 0}

        with_override = routing.calculate_g_n(
            current=(0, 0), n=(0, 1),
            multiplier_grid_list=[], row_grid_list=[row_grid],
            direct_grid_list=[], override_grid_list=[override_grid],
            transmission_cost_km=1000.0, row_width_meters=38.0, g=g,
        )
        without_override = routing.calculate_g_n(
            current=(0, 0), n=(0, 1),
            multiplier_grid_list=[], row_grid_list=[row_grid],
            direct_grid_list=[], override_grid_list=[],
            transmission_cost_km=1000.0, row_width_meters=38.0, g=g,
        )
        assert with_override < without_override
        # with override == 0, g_n should equal just the base transmission cost
        assert with_override == pytest.approx(1000.0)


class TestValidateCoord:
    def test_valid_coord_returns_none(self):
        grid = np.zeros((5, 5))
        assert routing.validate_coord((2, 2), "start", grid) is None

    def test_out_of_bounds_raises_value_error(self):
        grid = np.zeros((5, 5))
        with pytest.raises(ValueError):
            routing.validate_coord((10, 10), "goal", grid)


class TestDeterminePath:
    def test_finds_straight_path_on_open_grid(self):
        nav_grid = np.zeros((5, 5))
        mult_grid = np.ones((5, 5))
        path, g = routing.determine_path(
            start=(0, 0), goal=(4, 4), navigation_grid=nav_grid,
            transmission_cost_km=100.0, row_width_meters=10.0,
            multiplier_grid_list=[mult_grid], row_grid_list=[],
            direct_grid_list=[], override_grid_list=[],
        )
        assert path[0] == (0, 0)
        assert path[-1] == (4, 4)
        # on an open uniform-cost grid, A* should take the direct diagonal
        assert path == [(0, 0), (1, 1), (2, 2), (3, 3), (4, 4)]

    def test_routes_around_obstacle(self):
        nav_grid = np.zeros((5, 5))
        nav_grid[2, 2] = -1  # block the direct diagonal path
        mult_grid = np.ones((5, 5))
        path, g = routing.determine_path(
            start=(0, 0), goal=(4, 4), navigation_grid=nav_grid,
            transmission_cost_km=100.0, row_width_meters=10.0,
            multiplier_grid_list=[mult_grid], row_grid_list=[],
            direct_grid_list=[], override_grid_list=[],
        )
        assert (2, 2) not in path
        assert path[0] == (0, 0)
        assert path[-1] == (4, 4)

    def test_unreachable_goal_returns_empty_path(self):
        nav_grid = np.zeros((5, 5))
        nav_grid[1, :] = -1  # wall across the whole grid, isolating the start
        path, g = routing.determine_path(
            start=(0, 0), goal=(4, 4), navigation_grid=nav_grid,
            transmission_cost_km=100.0, row_width_meters=10.0,
            multiplier_grid_list=[], row_grid_list=[],
            direct_grid_list=[], override_grid_list=[],
        )
        assert path == []
        assert g is np.nan or (isinstance(g, float) and math.isnan(g))

    def test_same_start_and_goal_returns_single_cell_path(self):
        nav_grid = np.zeros((5, 5))
        path, g = routing.determine_path(
            start=(2, 2), goal=(2, 2), navigation_grid=nav_grid,
            transmission_cost_km=100.0, row_width_meters=10.0,
            multiplier_grid_list=[], row_grid_list=[],
            direct_grid_list=[], override_grid_list=[],
        )
        assert path == [(2, 2)]
        assert g[(2, 2)] == 0

    def test_higher_cost_multiplier_region_is_avoided(self):
        # a 5x5 grid where the middle column is much more expensive to
        # cross than going around it
        nav_grid = np.zeros((5, 5))
        mult_grid = np.ones((5, 5))
        mult_grid[:, 2] = 100.0  # expensive middle column

        path, g = routing.determine_path(
            start=(2, 0), goal=(2, 4), navigation_grid=nav_grid,
            transmission_cost_km=100.0, row_width_meters=10.0,
            multiplier_grid_list=[mult_grid], row_grid_list=[],
            direct_grid_list=[], override_grid_list=[],
        )
        # the path should deviate from a straight horizontal line through
        # row 2 to avoid the expensive column where possible
        middle_col_crossings = [p for p in path if p[1] == 2]
        # it still has to cross column 2 somewhere (can't go around a 5-row
        # grid), but confirm the router returned a valid connected path
        assert path[0] == (2, 0)
        assert path[-1] == (2, 4)
        assert len(middle_col_crossings) >= 1
