import pygame
import random
from grid_system import GridConfig, GridGraph, RectangularGrid, HexagonalGrid
from agents import AgentAggregator, BFSStrategy, DFSStrategy, EndpointFactory
from decorators import (AgentDecorator, AnimatedPathDecorator, DashedPathDecorator, 
                       PriorityPathDecorator, ArrowPathDecorator, GlowingPathDecorator)
from initialization import InitializationChain
from commands import MovementController


# Use Chain of Responsibility to initialize the system
init_chain = InitializationChain()
init_request = init_chain.initialize_full_system()

# Extract initialized components from context
context = init_request.context
screen = context['screen']
clock = context['clock']
grid_config = context['grid_config']
grid_graph = context['grid_graph']
grid_adapter = context['grid_adapter']
agent_aggregator = context['agent_aggregator']
agent_aggregator.grid_graph = grid_graph  # NEW: Pass grid_graph to aggregator
decorated_agents = context['decorated_agents']
next_start_node = context['next_start_node']

# Initialize Movement Controller (Command Pattern)
movement_controller = MovementController(grid_graph)

running = True


def add_obstacle_at_mouse(mouse_pos):
    node = grid_graph.get_node_at_position(mouse_pos, grid_adapter, grid_config.step_size)
    if node and not node.is_start and not node.is_goal:
        node.is_obstacle = True
        agent_aggregator.recompute_all_paths()


def add_endpoint_at_mouse(mouse_pos):
    global next_start_node, decorated_agents
    
    node = grid_graph.get_node_at_position(mouse_pos, grid_adapter, grid_config.step_size)
    endpoint = EndpointFactory.create_endpoint(node, 'start' if not next_start_node else 'goal')
    
    if endpoint:
        if not next_start_node:
            endpoint.node.is_start = True
            next_start_node = endpoint.node
        else:
            endpoint.node.is_goal = True
            agent = agent_aggregator.add_agent(next_start_node, endpoint.node)
            decorated_agents.append(AgentDecorator(agent))
            movement_controller.initialize_agents([agent])  # Initialize new agent
            next_start_node = None


def generate_random_pairs():
    global decorated_agents
    num_pairs = random.randint(2, 5)
    
    available_nodes = [n for n in grid_graph.nodes.values() 
                      if not n.is_obstacle and not n.is_start and not n.is_goal]
    
    new_agents = []
    for _ in range(min(num_pairs, len(available_nodes) // 2)):
        start_node = random.choice(available_nodes)
        start_node.is_start = True
        available_nodes.remove(start_node)
        
        goal_node = random.choice(available_nodes)
        goal_node.is_goal = True
        available_nodes.remove(goal_node)
        
        agent = agent_aggregator.add_agent(start_node, goal_node)
        decorated_agents.append(AgentDecorator(agent))
        new_agents.append(agent)
    
    movement_controller.initialize_agents(new_agents)


def switch_grid_adapter(adapter_type):
    global grid_adapter, context
    change_request = init_chain.change_grid_type(context, adapter_type)
    grid_adapter = change_request.context['grid_adapter']
    agent_aggregator.recompute_all_paths()


def apply_decorator_to_all(decorator_class, *args):
    global decorated_agents
    decorated_agents = [decorator_class(agent, *args) for agent in agent_aggregator.agents]


while running:
    grid = GridConfig.get_instance()
    
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                add_obstacle_at_mouse(event.pos)
            elif event.button == 3:
                add_endpoint_at_mouse(event.pos)
            elif event.button == 2:
                generate_random_pairs()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_h:
                switch_grid_adapter('hexagonal')
                print("Switched to Hexagonal Grid")
            elif event.key == pygame.K_r:
                switch_grid_adapter('rectangular')
                print("Switched to Rectangular Grid")
            elif event.key == pygame.K_b:
                agent_aggregator.apply_strategy_to_all(BFSStrategy())
                print("Applied BFS to all agents")
            elif event.key == pygame.K_d:
                agent_aggregator.apply_strategy_to_all(DFSStrategy())
                print("Applied DFS to all agents")
            elif event.key == pygame.K_c:
                agent_aggregator.clear_all_agents()
                decorated_agents = []
                movement_controller.invoker.undo_all()  # NEW: Clear command history too
                print("Cleared all agents and reset state")
            
            # Movement controls (Command Pattern)
            elif event.key == pygame.K_SPACE:
                movement_controller.toggle_play_pause()
            elif event.key == pygame.K_RIGHT:
                movement_controller.step_forward(agent_aggregator.agents)
                print("Step forward")
            elif event.key == pygame.K_LEFT:
                movement_controller.step_backward()
                print("Step backward")
            elif event.key == pygame.K_BACKSPACE:
                movement_controller.reset_all_agents(agent_aggregator.agents)
                print("Reset all agents to start")
            elif event.key == pygame.K_EQUALS:  # + key
                movement_controller.set_speed(movement_controller.movement_speed - 5)
            elif event.key == pygame.K_MINUS:
                movement_controller.set_speed(movement_controller.movement_speed + 5)
            
            # Decorator controls
            elif event.key == pygame.K_1:
                apply_decorator_to_all(AnimatedPathDecorator)
                print("Applied Animated decoration to all agents")
            elif event.key == pygame.K_2:
                apply_decorator_to_all(DashedPathDecorator)
                print("Applied Dashed decoration to all agents")
            elif event.key == pygame.K_3:
                apply_decorator_to_all(PriorityPathDecorator, 0)
                print("Applied Low Priority decoration (green)")
            elif event.key == pygame.K_4:
                apply_decorator_to_all(PriorityPathDecorator, 1)
                print("Applied Medium Priority decoration (orange)")
            elif event.key == pygame.K_5:
                apply_decorator_to_all(PriorityPathDecorator, 2)
                print("Applied High Priority decoration (red)")
            elif event.key == pygame.K_6:
                apply_decorator_to_all(ArrowPathDecorator)
                print("Applied Arrow decoration to all agents")
            elif event.key == pygame.K_7:
                apply_decorator_to_all(GlowingPathDecorator)
                print("Applied Glowing decoration to all agents")
            elif event.key == pygame.K_0:
                decorated_agents = [AgentDecorator(agent) for agent in agent_aggregator.agents]
                print("Removed all decorations")
    
    # Update agent movements (Command Pattern)
    movement_controller.update(agent_aggregator.agents)
    
    screen.fill(grid.bg_color)

    grid_adapter.draw_grid(screen, grid.width, grid.height, grid.step_size, grid.grid_color)

    for node in grid_graph.nodes.values():
        if node.is_obstacle and node.position:
            grid_adapter.draw_obstacle(screen, node.position, grid.step_size)

    # Draw paths
    for decorated_agent in decorated_agents:
        decorated_agent.draw_path(screen, grid_adapter, grid.step_size)

    # Draw endpoints
    for decorated_agent in decorated_agents:
        decorated_agent.draw_endpoints(screen, grid_adapter, grid.step_size)
    
    # Draw agents at their current positions
    for decorated_agent in decorated_agents:
        decorated_agent.draw_agent(screen, grid_adapter, grid.step_size)

    pygame.display.flip()

    clock.tick(60)

pygame.quit()