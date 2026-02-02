from collections import deque


# Strategy Pattern for Pathfinding
class PathfindingStrategy:
    def find_path(self, start_node, goal_node):
        raise NotImplementedError


class BFSStrategy(PathfindingStrategy):
    def find_path(self, start_node, goal_node):
        if not start_node or not goal_node:
            return []
        
        queue = deque([(start_node, [start_node])])
        visited = {start_node.id}
        
        while queue:
            current, path = queue.popleft()
            
            if current.id == goal_node.id:
                return [node.position for node in path]
            
            for neighbor in current.neighbors:
                if neighbor.id not in visited and not neighbor.is_obstacle:
                    visited.add(neighbor.id)
                    queue.append((neighbor, path + [neighbor]))
        
        return []


class DFSStrategy(PathfindingStrategy):
    def find_path(self, start_node, goal_node):
        if not start_node or not goal_node:
            return []
        
        stack = [(start_node, [start_node])]
        visited = {start_node.id}
        
        while stack:
            current, path = stack.pop()
            
            if current.id == goal_node.id:
                return [node.position for node in path]
            
            for neighbor in current.neighbors:
                if neighbor.id not in visited and not neighbor.is_obstacle:
                    visited.add(neighbor.id)
                    stack.append((neighbor, path + [neighbor]))
        
        return []


# Agent class to represent individual pathfinding entities
class Agent:
    def __init__(self, agent_id, start_node, goal_node):
        self.id = agent_id
        self.start_node = start_node
        self.goal_node = goal_node
        self.path = []
        self.strategy = None
        # Movement tracking
        self.current_step = 0
        self.current_node = start_node
        # Collision detection
        self.collision_radius = 1  # Expanded area for prediction (3x3 = radius 1)
        # Movement timing state
        self.base_move_interval = None
        self.move_interval = None
        self.move_frame_counter = 0
    
    def compute_path(self, strategy):
        self.strategy = strategy
        self.path = strategy.find_path(self.start_node, self.goal_node)
        # Reset movement when path changes
        self.current_step = 0
        self.current_node = self.start_node
    
    def get_path(self):
        return self.path
    
    def get_current_position(self):
        """Get agent's current position for rendering"""
        if self.current_node:
            return self.current_node.position
        return None
    
    def is_at_goal(self):
        """Check if agent reached its goal"""
        return self.current_step >= len(self.path) if self.path else True

    def set_base_move_interval(self, interval):
        """Set base movement interval (frames between moves)"""
        self.base_move_interval = interval
        if self.move_interval is None:
            self.move_interval = interval

    def recompute_path_from_current(self):
        """Recompute path from current node to goal"""
        if not self.strategy:
            return
        start_node = self.current_node if self.current_node else self.start_node
        self.path = self.strategy.find_path(start_node, self.goal_node)
        self.current_step = 0
    
    def get_expanded_area(self, node):
        """
        Get 3x3 expanded area around a node for collision prediction.
        Returns list of nodes in the expanded area.
        """
        if not node or not node.position:
            return []
        
        expanded_nodes = [node]  # Include the center node
        
        # Add all neighbors (creates 3x3 area)
        for neighbor in node.neighbors:
            if not neighbor.is_obstacle:
                expanded_nodes.append(neighbor)
        
        return expanded_nodes


# Aggregator Pattern - manages multiple agents
class AgentAggregator:
    def __init__(self, grid_graph=None):
        self.agents = []
        self.default_strategy = BFSStrategy()
        self.grid_graph = grid_graph  # Store reference to grid
    
    def add_agent(self, start_node, goal_node):
        agent_id = len(self.agents)
        agent = Agent(agent_id, start_node, goal_node)
        agent.compute_path(self.default_strategy)
        self.agents.append(agent)
        return agent
    
    def remove_agent(self, agent):
        if agent in self.agents:
            self.agents.remove(agent)
    
    def apply_strategy_to_all(self, strategy):
        self.default_strategy = strategy
        for agent in self.agents:
            agent.compute_path(strategy)
    
    def recompute_all_paths(self):
        for agent in self.agents:
            if agent.strategy:
                agent.compute_path(agent.strategy)
            else:
                agent.compute_path(self.default_strategy)
    
    def clear_all_agents(self):
        """Clear all agents and clean up node occupation data"""
        # Clear occupation from all nodes
        if self.grid_graph:
            for node in self.grid_graph.nodes.values():
                if hasattr(node, 'occupied_by'):
                    node.occupied_by = None
        
        # Clear start/goal markers
        for agent in self.agents:
            if agent.start_node:
                agent.start_node.is_start = False
            if agent.goal_node:
                agent.goal_node.is_goal = False
        
        # Clear agents list
        self.agents = []


# Factory Pattern for Endpoints
class Endpoint:
    def __init__(self, node, endpoint_type):
        self.node = node
        self.type = endpoint_type


class EndpointFactory:
    @staticmethod
    def create_endpoint(node, endpoint_type):
        if not node:
            return None
        if node.is_obstacle or node.is_start or node.is_goal:
            return None
        return Endpoint(node, endpoint_type)