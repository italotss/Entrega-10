import pygame
import math


# Base Decorator for Agent Visualization
class AgentDecorator:
    def __init__(self, agent):
        self._agent = agent
    
    def draw_path(self, screen, grid_adapter, step_size):
        """Draw the agent's path - base implementation"""
        path = self._agent.get_path()
        for i in range(len(path) - 1):
            center1 = grid_adapter.get_cell_center(path[i], step_size)
            center2 = grid_adapter.get_cell_center(path[i + 1], step_size)
            pygame.draw.line(screen, (0, 255, 0), center1, center2, 3)
    
    def draw_endpoints(self, screen, grid_adapter, step_size):
        """Draw start and goal nodes"""
        if self._agent.start_node and self._agent.start_node.position:
            center = grid_adapter.get_cell_center(self._agent.start_node.position, step_size)
            pygame.draw.circle(screen, (0, 0, 255), center, step_size // 3)
        
        if self._agent.goal_node and self._agent.goal_node.position:
            center = grid_adapter.get_cell_center(self._agent.goal_node.position, step_size)
            pygame.draw.circle(screen, (255, 0, 0), center, step_size // 3)
    
    def draw_agent(self, screen, grid_adapter, step_size):
        """Draw the agent at its current position"""
        current_pos = self._agent.get_current_position()
        if current_pos:
            center = grid_adapter.get_cell_center(current_pos, step_size)
            # Draw agent as a purple circle
            pygame.draw.circle(screen, (128, 0, 128), center, step_size // 4)
            # Draw agent ID
            font = pygame.font.Font(None, 20)
            text = font.render(str(self._agent.id), True, (255, 255, 255))
            text_rect = text.get_rect(center=center)
            screen.blit(text, text_rect)
    
    # Delegate all other agent methods
    def __getattr__(self, name):
        return getattr(self._agent, name)


# Animated Path Decorator - shows moving dot along path
class AnimatedPathDecorator(AgentDecorator):
    def __init__(self, agent):
        super().__init__(agent)
        self.animation_offset = 0
    
    def draw_path(self, screen, grid_adapter, step_size):
        super().draw_path(screen, grid_adapter, step_size)
        
        # Add animated dot moving along path
        path = self._agent.get_path()
        if len(path) > 1:
            idx = int(self.animation_offset) % len(path)
            pos = grid_adapter.get_cell_center(path[idx], step_size)
            pygame.draw.circle(screen, (255, 255, 0), pos, 8)
            pygame.draw.circle(screen, (255, 200, 0), pos, 5)
        
        self.animation_offset += 0.15


# Dashed Path Decorator - draws dashed lines instead of solid
class DashedPathDecorator(AgentDecorator):
    def draw_path(self, screen, grid_adapter, step_size):
        path = self._agent.get_path()
        for i in range(len(path) - 1):
            center1 = grid_adapter.get_cell_center(path[i], step_size)
            center2 = grid_adapter.get_cell_center(path[i + 1], step_size)
            self._draw_dashed_line(screen, (0, 255, 0), center1, center2, 3)
    
    def _draw_dashed_line(self, screen, color, start, end, width):
        """Draw a dashed line between two points"""
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        distance = math.sqrt(dx**2 + dy**2)
        
        if distance == 0:
            return
        
        dash_length = 10
        gap_length = 5
        num_dashes = int(distance / (dash_length + gap_length))
        
        for i in range(num_dashes):
            start_ratio = i * (dash_length + gap_length) / distance
            end_ratio = (i * (dash_length + gap_length) + dash_length) / distance
            
            dash_start = (
                int(start[0] + dx * start_ratio),
                int(start[1] + dy * start_ratio)
            )
            dash_end = (
                int(start[0] + dx * end_ratio),
                int(start[1] + dy * end_ratio)
            )
            pygame.draw.line(screen, color, dash_start, dash_end, width)


# Priority Path Decorator - different colors and thickness based on priority
class PriorityPathDecorator(AgentDecorator):
    def __init__(self, agent, priority_level=0):
        super().__init__(agent)
        self.priority = priority_level
        self.colors = [
            (0, 255, 0),    # Low priority - green
            (255, 165, 0),  # Medium priority - orange
            (255, 0, 0)     # High priority - red
        ]
    
    def draw_path(self, screen, grid_adapter, step_size):
        path = self._agent.get_path()
        color = self.colors[min(self.priority, 2)]
        thickness = 3 + self.priority * 2
        
        for i in range(len(path) - 1):
            center1 = grid_adapter.get_cell_center(path[i], step_size)
            center2 = grid_adapter.get_cell_center(path[i + 1], step_size)
            pygame.draw.line(screen, color, center1, center2, thickness)


# Arrow Path Decorator - shows direction with arrows
class ArrowPathDecorator(AgentDecorator):
    def draw_path(self, screen, grid_adapter, step_size):
        super().draw_path(screen, grid_adapter, step_size)
        
        path = self._agent.get_path()
        # Draw arrows at every few steps
        for i in range(0, len(path) - 1, 2):
            center1 = grid_adapter.get_cell_center(path[i], step_size)
            center2 = grid_adapter.get_cell_center(path[i + 1], step_size)
            self._draw_arrow(screen, center1, center2, (0, 200, 0))
    
    def _draw_arrow(self, screen, start, end, color):
        """Draw an arrow from start to end"""
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        length = math.sqrt(dx**2 + dy**2)
        
        if length == 0:
            return
        
        dx /= length
        dy /= length
        
        arrow_size = 8
        angle = math.atan2(dy, dx)
        left_angle = angle + 2.5
        right_angle = angle - 2.5
        
        arrow_tip = end
        left_point = (
            int(end[0] - arrow_size * math.cos(left_angle)),
            int(end[1] - arrow_size * math.sin(left_angle))
        )
        right_point = (
            int(end[0] - arrow_size * math.cos(right_angle)),
            int(end[1] - arrow_size * math.sin(right_angle))
        )
        
        pygame.draw.polygon(screen, color, [arrow_tip, left_point, right_point])


# Glowing Path Decorator - adds glow effect
class GlowingPathDecorator(AgentDecorator):
    def draw_path(self, screen, grid_adapter, step_size):
        path = self._agent.get_path()
        
        for thickness in [9, 7, 5, 3]:
            color = (0, 255, 0)
            
            for i in range(len(path) - 1):
                center1 = grid_adapter.get_cell_center(path[i], step_size)
                center2 = grid_adapter.get_cell_center(path[i + 1], step_size)
                pygame.draw.line(screen, color, center1, center2, thickness)