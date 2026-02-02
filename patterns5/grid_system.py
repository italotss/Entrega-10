import pygame
import math
from collections import deque


# Singleton Pattern for Grid Configuration
class GridConfig:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(GridConfig, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.width = 1000
        self.height = 400
        self.step_size = 50
        self.grid_color = (200, 200, 200)
        self.bg_color = (255, 255, 255)
        self.rows = self.height // self.step_size
        self.cols = self.width // self.step_size
    
    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance


# Node class for graph structure
class Node:
    def __init__(self, node_id, row, col):
        self.id = node_id
        self.row = row
        self.col = col
        self.position = None
        self.neighbors = []
        self.is_obstacle = False
        self.is_start = False
        self.is_goal = False


# Adapter Pattern for Grid Types
class GridAdapter:
    def calculate_position(self, row, col, step_size):
        raise NotImplementedError
    
    def get_neighbor_offsets(self, row, col):
        raise NotImplementedError
    
    def draw_grid(self, screen, width, height, step_size, color):
        raise NotImplementedError
    
    def get_cell_center(self, position, step_size):
        raise NotImplementedError
    
    def draw_obstacle(self, screen, position, step_size):
        raise NotImplementedError


class RectangularGrid(GridAdapter):
    def calculate_position(self, row, col, step_size):
        x = col * step_size
        y = row * step_size
        return (x, y)
    
    def get_neighbor_offsets(self, row, col):
        return [
            (row, col + 1),
            (row, col - 1),
            (row + 1, col),
            (row - 1, col)
        ]
    
    def draw_grid(self, screen, width, height, step_size, color):
        for x in range(0, width, step_size):
            pygame.draw.line(screen, color, (x, 0), (x, height))
        for y in range(0, height, step_size):
            pygame.draw.line(screen, color, (0, y), (width, y))
    
    def get_cell_center(self, position, step_size):
        return (position[0] + step_size // 2, position[1] + step_size // 2)
    
    def draw_obstacle(self, screen, position, step_size):
        pygame.draw.rect(screen, (0, 0, 0), [position[0] + 1, position[1] + 1, step_size - 1, step_size - 1])


class HexagonalGrid(GridAdapter):
    def __init__(self):
        self.size = GridConfig.get_instance().step_size * 0.8
        self.width = self.size * math.sqrt(3) * 0.85
        self.height = self.size * 3/2 * 1.15
    
    def calculate_position(self, row, col, step_size):
        x = col * self.width
        y = row * self.height + (col % 2) * self.height/2
        return (int(x), int(y))
    
    def get_neighbor_offsets(self, row, col):
        even = col % 2 == 0
        
        if even:
            return [
                (row, col + 1),
                (row, col - 1),
                (row - 1, col),
                (row + 1, col),
                (row - 1, col + 1),
                (row - 1, col - 1)
            ]
        else:
            return [
                (row, col + 1),
                (row, col - 1),
                (row - 1, col),
                (row + 1, col),
                (row + 1, col + 1),
                (row + 1, col - 1)
            ]
    
    def draw_grid(self, screen, width, height, step_size, color):
        cols = int(width / self.width) + 3
        rows = int(height / self.height) + 3
        
        for col in range(-1, cols):
            for row in range(-1, rows):
                x = col * self.width
                y = row * self.height + (col % 2) * self.height/2
                
                self._draw_hexagon(screen, (int(x), int(y)), self.size, color)
    
    def _draw_hexagon(self, screen, center, size, color):
        points = []
        for i in range(6):
            angle = math.pi / 3 * i
            x = center[0] + size * math.cos(angle)
            y = center[1] + size * math.sin(angle)
            points.append((int(x), int(y)))
        pygame.draw.lines(screen, color, True, points, 1)
    
    def get_cell_center(self, position, step_size):
        return position
    
    def draw_obstacle(self, screen, position, step_size):
        points = []
        for i in range(6):
            angle = math.pi / 3 * i
            x = position[0] + self.size * math.cos(angle)
            y = position[1] + self.size * math.sin(angle)
            points.append((int(x), int(y)))
        pygame.draw.polygon(screen, (0, 0, 0), points)


# Graph structure with node-based grid
class GridGraph:
    def __init__(self, rows, cols):
        self.rows = rows
        self.cols = cols
        self.nodes = {}
        
        for row in range(rows):
            for col in range(cols):
                node_id = row * cols + col
                self.nodes[node_id] = Node(node_id, row, col)
    
    def update_positions(self, adapter, step_size):
        for node in self.nodes.values():
            node.position = adapter.calculate_position(node.row, node.col, step_size)
    
    def build_neighbors(self, adapter):
        for node in self.nodes.values():
            node.neighbors = []
            neighbor_offsets = adapter.get_neighbor_offsets(node.row, node.col)
            
            for row, col in neighbor_offsets:
                if 0 <= row < self.rows and 0 <= col < self.cols:
                    neighbor_id = row * self.cols + col
                    node.neighbors.append(self.nodes[neighbor_id])
    
    def get_node_at_position(self, pos, adapter, step_size):
        if isinstance(adapter, RectangularGrid):
            col = pos[0] // step_size
            row = pos[1] // step_size
            
            if 0 <= row < self.rows and 0 <= col < self.cols:
                node_id = row * self.cols + col
                return self.nodes.get(node_id)
            return None
        
        min_dist = float('inf')
        closest_node = None
        
        for node in self.nodes.values():
            if node.position:
                dist = ((pos[0] - node.position[0])**2 + (pos[1] - node.position[1])**2)**0.5
                if dist < min_dist:
                    min_dist = dist
                    closest_node = node
        
        return closest_node if min_dist < step_size else None