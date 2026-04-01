import pygame as pg

class GameStateFeatures:
    def __init__(self, world, state):
        self.score = state["score"]
        self.world = world
        self.level = state["level"]
        self.health = state["health"]
        self.money = state["money"]
        self.spawned_enemies = state["spawned_enemies"]
        self.turret_positions = tuple(state["turret_positions"])
        self.turret_levels = tuple(state["turret_levels"])

    #allows comparison between two states
    def __eq__(self, other):
        if isinstance(other, GameStateFeatures):
            return (
                self.spawned_enemies == other.spawned_enemies and
                self.level == other.level and
                self.health == other.health and
                self.money == other.money and
                self.turret_positions == other.turret_positions and
                self.turret_levels == other.turret_levels
            )
        return False

    #state is hashed to be able to be used in disctionary
    def __hash__(self):
        return hash((
            self.score,
            self.level,
            self.health,
            self.money,
            self.turret_positions,
            self.turret_levels
        ))
