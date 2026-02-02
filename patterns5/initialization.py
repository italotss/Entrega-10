import pygame
from grid_system import GridConfig, GridGraph, RectangularGrid, HexagonalGrid
from agents import AgentAggregator


# Chain of Responsibility Pattern - each handler decides if it processes the request

class InitializationRequest:
    """Request object passed through the chain"""
    def __init__(self, request_type, data=None):
        self.type = request_type
        self.data = data or {}
        self.context = {}  # Stores initialization results
        self.completed = []  # Track which handlers completed
        self.stopped = False  # Flag to stop chain


class InitializationHandler:
    """Base handler in the chain"""
    def __init__(self, handler_name):
        self.handler_name = handler_name
        self._next_handler = None
    
    def set_next(self, handler):
        """Set the next handler in the chain"""
        self._next_handler = handler
        return handler
    
    def handle(self, request):
        """
        Decide if this handler should process the request.
        If yes, process it. Then decide if chain should continue.
        """
        if self.can_handle(request):
            print(f"[{self.handler_name}] Processing request...")
            self.process(request)
            request.completed.append(self.handler_name)
            
            # Handler can stop the chain by setting request.stopped = True
            if request.stopped:
                print(f"[{self.handler_name}] Chain stopped.")
                return request
        else:
            print(f"[{self.handler_name}] Skipping (cannot handle this request)")
        
        # Pass to next handler if exists and chain not stopped
        if self._next_handler and not request.stopped:
            return self._next_handler.handle(request)
        
        return request
    
    def can_handle(self, request):
        """Override: decide if this handler should process the request"""
        raise NotImplementedError
    
    def process(self, request):
        """Override: actual processing logic"""
        raise NotImplementedError


class PygameInitHandler(InitializationHandler):
    def __init__(self):
        super().__init__("PygameInit")
    
    def can_handle(self, request):
        # Only handle if pygame not already initialized
        return request.type == "full_init" and not request.context.get('pygame_initialized')
    
    def process(self, request):
        pygame.init()
        request.context['pygame_initialized'] = True
        print(f"✓ Pygame initialized")


class ConfigInitHandler(InitializationHandler):
    def __init__(self):
        super().__init__("ConfigInit")
    
    def can_handle(self, request):
        # Only handle if pygame is initialized and config not loaded
        return (request.type == "full_init" and 
                request.context.get('pygame_initialized') and 
                not request.context.get('grid_config'))
    
    def process(self, request):
        grid_config = GridConfig.get_instance()
        request.context['grid_config'] = grid_config
        print(f"✓ Config loaded: {grid_config.width}x{grid_config.height}")


class DisplayInitHandler(InitializationHandler):
    def __init__(self):
        super().__init__("DisplayInit")
    
    def can_handle(self, request):
        # Only handle if config exists and display not created
        return (request.type == "full_init" and 
                request.context.get('grid_config') and 
                not request.context.get('screen'))
    
    def process(self, request):
        grid_config = request.context['grid_config']
        screen = pygame.display.set_mode((grid_config.width, grid_config.height))
        pygame.display.set_caption("Pathfinding Visualization")
        request.context['screen'] = screen
        request.context['clock'] = pygame.time.Clock()
        print(f"✓ Display created: {grid_config.width}x{grid_config.height}")


class GridGraphInitHandler(InitializationHandler):
    def __init__(self):
        super().__init__("GridGraphInit")
    
    def can_handle(self, request):
        # Only handle if config exists and graph not built
        return (request.type == "full_init" and 
                request.context.get('grid_config') and 
                not request.context.get('grid_graph'))
    
    def process(self, request):
        grid_config = request.context['grid_config']
        grid_graph = GridGraph(grid_config.rows, grid_config.cols)
        request.context['grid_graph'] = grid_graph
        print(f"✓ Graph built: {len(grid_graph.nodes)} nodes")


class GridAdapterInitHandler(InitializationHandler):
    def __init__(self):
        super().__init__("GridAdapterInit")
    
    def can_handle(self, request):
        # Handle if graph exists and adapter type matches request
        has_dependencies = (request.context.get('grid_config') and 
                          request.context.get('grid_graph'))
        
        # Check if specific adapter requested
        if request.type == "change_grid":
            return has_dependencies
        
        # For full init, only if adapter not set
        return (request.type == "full_init" and 
                has_dependencies and 
                not request.context.get('grid_adapter'))
    
    def process(self, request):
        grid_config = request.context['grid_config']
        grid_graph = request.context['grid_graph']
        
        # Get adapter type from request or default to rectangular
        adapter_type = request.data.get('adapter_type', 'rectangular')
        
        if adapter_type == 'hexagonal':
            grid_adapter = HexagonalGrid()
            print("✓ Hexagonal grid adapter configured")
        else:
            grid_adapter = RectangularGrid()
            print("✓ Rectangular grid adapter configured")
        
        grid_graph.update_positions(grid_adapter, grid_config.step_size)
        grid_graph.build_neighbors(grid_adapter)
        request.context['grid_adapter'] = grid_adapter
        
        # If this was a grid change request, stop the chain here
        if request.type == "change_grid":
            request.stopped = True


class AgentSystemInitHandler(InitializationHandler):
    def __init__(self):
        super().__init__("AgentSystemInit")
    
    def can_handle(self, request):
        # Only for full init, not for grid changes
        return (request.type == "full_init" and 
                not request.context.get('agent_aggregator'))
    
    def process(self, request):
        agent_aggregator = AgentAggregator()
        request.context['agent_aggregator'] = agent_aggregator
        request.context['decorated_agents'] = []
        request.context['next_start_node'] = None
        print("✓ Agent system ready")


class InitializationChain:
    """Manages the chain of initialization handlers"""
    def __init__(self):
        # Build the chain
        self.chain = PygameInitHandler()
        self.chain.set_next(ConfigInitHandler()) \
                  .set_next(DisplayInitHandler()) \
                  .set_next(GridGraphInitHandler()) \
                  .set_next(GridAdapterInitHandler()) \
                  .set_next(AgentSystemInitHandler())
    
    def execute(self, request):
        """Send a request through the chain"""
        print("\n" + "="*50)
        print(f"PROCESSING REQUEST: {request.type}")
        print("="*50 + "\n")
        
        result = self.chain.handle(request)
        
        print("\n" + "="*50)
        print(f"REQUEST COMPLETE")
        print(f"Handlers executed: {', '.join(result.completed)}")
        print("="*50 + "\n")
        
        return result
    
    def initialize_full_system(self):
        """Initialize entire system"""
        request = InitializationRequest("full_init")
        return self.execute(request)
    
    def change_grid_type(self, context, adapter_type):
        """Change grid adapter (only runs relevant handlers)"""
        request = InitializationRequest("change_grid", {'adapter_type': adapter_type})
        request.context = context  # Pass existing context
        return self.execute(request)