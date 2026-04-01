import random
import constants as c
#python main.py -a RandomAgent -n 10
class RandomAgent:

    def __init__(self, world, turret_group):
        self.world = world
        self.turret_group = turret_group

    def select_action(self, state):
        # Randomly select an action
        action_type = random.choice(["create_turret", "upgrade_turret"])
        if action_type == "create_turret":
            tile_x, tile_y = self.select_valid_tile()
            action = {"type": "create_turret", "position": (tile_x, tile_y)}
        else:
            turrets = self.turret_group.sprites()
            if turrets:
                turret = random.choice(turrets)
                action = {"type": "upgrade_turret", "position": (turret.tile_x, turret.tile_y)}
            else:
                tile_x, tile_y = self.select_valid_tile()
                action = {"type": "create_turret", "position": (tile_x, tile_y)}
        return action

    def select_valid_tile(self):
        # Randomly select a valid tile position for placing a turret
        valid_tiles = []
        for y in range(c.ROWS):
            for x in range(c.COLUMNS):
                if self.is_valid_tile(x, y) and not self.is_tile_occupied(x, y):
                    valid_tiles.append((x, y))
        if valid_tiles:
            return random.choice(valid_tiles)
        else:
            return (0, 0)  # Default position if no valid tiles found

    def is_valid_tile(self, tile_x, tile_y):
        # Check if the tile is a valid position for placing a turret
        return 0 <= tile_x < c.COLUMNS and 0 <= tile_y < c.ROWS and self.world.tile_map[(tile_y * c.COLUMNS) + tile_x] == 7 #checks if its the green tile

    def is_tile_occupied(self, tile_x, tile_y):
        # Check if the tile is already occupied by a turret
        for turret in self.turret_group:
            if (turret.tile_x, turret.tile_y) == (tile_x, tile_y):
                return True
        return False