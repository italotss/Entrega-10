import pygame
import random
from abc import ABC, abstractmethod


# Command Pattern for Agent Movement

class Command(ABC):
    """Base command interface"""
    @abstractmethod
    def execute(self):
        """Execute the command"""
        pass
    
    @abstractmethod
    def undo(self):
        """Undo the command"""
        pass
    
    @abstractmethod
    def can_execute(self):
        """Check if command can be executed (for collision detection)"""
        pass


class MoveAgentCommand(Command):
    """Command to move an agent one step along its path"""
    def __init__(self, agent, grid_graph):
        self.agent = agent
        self.grid_graph = grid_graph
        self.previous_node = None
        self.target_node = None
        self.step_index = getattr(agent, 'current_step', 0)
        self.recompute_after_move = False
    
    def can_execute(self):
        """Check if agent can move without collision"""
        self.target_node = self._select_target_node()
        self.recompute_after_move = False
        
        if not self.target_node:
            return False
        
        # Check if target is an obstacle
        if self.target_node.is_obstacle:
            return False
        
        # REAL COLLISION CHECK (1x1 actual size)
        # Check if target node is actually occupied
        if hasattr(self.target_node, 'occupied_by') and self.target_node.occupied_by:
            if self.target_node.occupied_by != self.agent:
                alt_node = self._select_random_alternative()
                if alt_node:
                    self.target_node = alt_node
                    self.recompute_after_move = True
                    return True
                return False  # Real collision detected and no alternative
        
        # PREDICTED COLLISION CHECK (3x3 expanded area)
        # Get expanded area around current position
        current_expanded = self.agent.get_expanded_area(self.agent.current_node)
        # Get expanded area around target position
        target_expanded = self.agent.get_expanded_area(self.target_node)
        
        # Check if any agent in our current expanded area will collide with our real next step
        for node in current_expanded:
            if hasattr(node, 'occupied_by') and node.occupied_by:
                other_agent = node.occupied_by
                if other_agent != self.agent:
                    # There's another agent near us
                    # Check if THEIR next step would collide with OUR next step
                    other_path = other_agent.get_path()
                    other_step = getattr(other_agent, 'current_step', 0)
                    
                    if other_path and other_step < len(other_path):
                        other_target_position = other_path[other_step]
                        other_target_node = self._get_node_at_position(other_target_position)
                        
                        # If other agent is trying to move to the same node as us
                        if other_target_node == self.target_node:
                            # Pick a random alternative location and move there
                            alt_node = self._select_random_alternative()
                            if alt_node:
                                self.target_node = alt_node
                                self.recompute_after_move = True
                                return True

                            return False  # We would collide and no alternative found
        
        return True
    
    def execute(self):
        """Move agent to next position"""
        if not self.can_execute():
            return False
        
        # Clear previous position (real occupation)
        if hasattr(self.agent, 'current_node') and self.agent.current_node:
            self.previous_node = self.agent.current_node
            if hasattr(self.previous_node, 'occupied_by'):
                self.previous_node.occupied_by = None
        
        # Move to new position (real occupation)
        self.agent.current_node = self.target_node
        self.target_node.occupied_by = self.agent
        if not self.recompute_after_move:
            self.agent.current_step = self.step_index + 1
        else:
            if hasattr(self.agent, 'recompute_path_from_current'):
                self.agent.recompute_path_from_current()
        
        return True
    
    def undo(self):
        """Undo the movement"""
        if self.previous_node and self.target_node:
            # Clear current position (real)
            if hasattr(self.target_node, 'occupied_by'):
                self.target_node.occupied_by = None
            
            # Restore previous position (real)
            self.agent.current_node = self.previous_node
            self.previous_node.occupied_by = self.agent
            self.agent.current_step = self.step_index
    
    def _get_node_at_position(self, position):
        """Find node at given position"""
        for node in self.grid_graph.nodes.values():
            if node.position == position:
                return node
        return None

    def _select_target_node(self):
        """Select target node following the current path"""
        path = self.agent.get_path()

        if not path or self.step_index >= len(path):
            return None

        target_position = path[self.step_index]
        return self._get_node_at_position(target_position)

    def _select_random_alternative(self):
        """Pick a random neighbor that is free and not an obstacle"""
        if not self.agent.current_node:
            return None

        candidates = []
        for neighbor in self.agent.current_node.neighbors:
            if neighbor.is_obstacle:
                continue
            if hasattr(neighbor, 'occupied_by') and neighbor.occupied_by and neighbor.occupied_by != self.agent:
                continue
            candidates.append(neighbor)

        if not candidates:
            return None

        return candidates[0] if len(candidates) == 1 else random.choice(candidates)


class ResetAgentCommand(Command):
    """Command to reset agent to start position"""
    def __init__(self, agent):
        self.agent = agent
        self.previous_step = None
        self.previous_node = None
    
    def can_execute(self):
        return True
    
    def execute(self):
        """Reset agent to start"""
        self.previous_step = getattr(self.agent, 'current_step', 0)
        self.previous_node = getattr(self.agent, 'current_node', None)
        
        # Clear current position (real)
        if self.previous_node and hasattr(self.previous_node, 'occupied_by'):
            self.previous_node.occupied_by = None
        
        # Set to start (real)
        self.agent.current_step = 0
        self.agent.current_node = self.agent.start_node
        if self.agent.start_node:
            self.agent.start_node.occupied_by = self.agent
        
        return True
    
    def undo(self):
        """Restore previous state"""
        # Clear start position
        if self.agent.start_node and hasattr(self.agent.start_node, 'occupied_by'):
            self.agent.start_node.occupied_by = None
        
        # Restore previous position
        if self.previous_node and hasattr(self.previous_node, 'occupied_by'):
            self.previous_node.occupied_by = self.agent
        
        if hasattr(self.agent, 'current_node') and self.agent.current_node:
            self.agent.current_node.occupied_by = None
        
        self.agent.current_step = self.previous_step
        self.agent.current_node = self.previous_node


class CommandInvoker:
    """Manages and executes commands with collision avoidance"""
    def __init__(self):
        self.command_history = []
        self.max_history = 100
    
    def execute_command(self, command):
        """Execute a single command"""
        if command.can_execute():
            success = command.execute()
            if success:
                self.command_history.append(command)
                # Limit history size
                if len(self.command_history) > self.max_history:
                    self.command_history.pop(0)
            return success
        return False
    
    def execute_commands_with_collision_avoidance(self, commands):
        """
        Execute multiple commands with smart collision detection.
        
        Logic:
        1. Expanded area (3x3) detects nearby agents
        2. If nearby agent's next step would collide with our next step -> we stop
        3. Only one agent stops (the one checking), allowing the other to proceed
        """
        executed = []
        waiting = []
        
        # First pass: try to execute all commands
        for command in commands:
            if command.can_execute():
                success = command.execute()
                if success:
                    executed.append(command)
                    self.command_history.append(command)
                else:
                    waiting.append(command)
            else:
                waiting.append(command)
        
        # Limit history size
        if len(self.command_history) > self.max_history:
            self.command_history = self.command_history[-self.max_history:]
        
        return executed, waiting
    
    def undo_last_command(self):
        """Undo the last executed command"""
        if self.command_history:
            command = self.command_history.pop()
            command.undo()
            return True
        return False
    
    def undo_all(self):
        """Undo all commands in history"""
        while self.command_history:
            self.undo_last_command()


class MovementController:
    """High-level controller for agent movement using commands"""
    def __init__(self, grid_graph):
        self.grid_graph = grid_graph
        self.invoker = CommandInvoker()
        self.is_playing = False
        self.movement_speed = 30  # frames between moves
        self.agents_ref = None
    
    def initialize_agents(self, agents):
        """Initialize all agents at their start positions"""
        self.agents_ref = agents
        for agent in agents:
            # Add occupied_by attribute to nodes
            for node in self.grid_graph.nodes.values():
                if not hasattr(node, 'occupied_by'):
                    node.occupied_by = None
            
            # Reset agent to start
            reset_cmd = ResetAgentCommand(agent)
            self.invoker.execute_command(reset_cmd)

            if hasattr(agent, 'set_base_move_interval'):
                agent.set_base_move_interval(self.movement_speed)
            if hasattr(agent, 'move_frame_counter'):
                agent.move_frame_counter = 0
    
    def update(self, agents):
        """Update agent positions (call this every frame)"""
        if not self.is_playing:
            return

        self.agents_ref = agents
        ready_agents = []

        for agent in agents:
            if hasattr(agent, 'set_base_move_interval'):
                agent.set_base_move_interval(self.movement_speed)

            if not hasattr(agent, 'move_frame_counter'):
                continue

            agent.move_frame_counter += 1
            interval = getattr(agent, 'move_interval', self.movement_speed)
            if interval is None:
                interval = self.movement_speed
            if agent.move_frame_counter >= interval:
                agent.move_frame_counter = 0
                ready_agents.append(agent)

        if ready_agents:
            self.move_agents(ready_agents)
    
    def move_agents(self, agents):
        """Move a subset of agents one step with collision avoidance"""
        commands = []

        for agent in agents:
            cmd = MoveAgentCommand(agent, self.grid_graph)
            commands.append(cmd)

        executed, waiting = self.invoker.execute_commands_with_collision_avoidance(commands)

        if executed or waiting:
            print(f"Moved {len(executed)} agents, {len(waiting)} waiting (expanded detection + smart blocking)")

    def move_all_agents(self, agents):
        """Move all agents one step with collision avoidance"""
        self.move_agents(agents)
    
    def reset_all_agents(self, agents):
        """Reset all agents to start positions"""
        for agent in agents:
            reset_cmd = ResetAgentCommand(agent)
            self.invoker.execute_command(reset_cmd)
            if hasattr(agent, 'move_frame_counter'):
                agent.move_frame_counter = 0
    
    def play(self):
        """Start automatic movement"""
        self.is_playing = True
        print("▶ Movement started (smart collision avoidance enabled)")
    
    def pause(self):
        """Pause automatic movement"""
        self.is_playing = False
        print("⏸ Movement paused")
    
    def toggle_play_pause(self):
        """Toggle between play and pause"""
        if self.is_playing:
            self.pause()
        else:
            self.play()
    
    def set_speed(self, speed):
        """Set movement speed (lower = faster)"""
        self.movement_speed = max(1, speed)
        if self.agents_ref:
            for agent in self.agents_ref:
                if hasattr(agent, 'set_base_move_interval'):
                    agent.set_base_move_interval(self.movement_speed)
        print(f"Speed set to: {60 // self.movement_speed} moves/second")
    
    def step_forward(self, agents):
        """Move all agents one step (manual control)"""
        self.move_all_agents(agents)
    
    def step_backward(self):
        """Undo last movement"""
        self.invoker.undo_last_command()