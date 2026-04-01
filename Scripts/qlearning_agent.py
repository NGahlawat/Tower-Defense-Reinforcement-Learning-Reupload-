import numpy as np
import random
import constants as c
import pickle
#python main.py -a QLearningAgent -n 20 -t 10

class QLearningAgent:
    def __init__(self, world, turret_group, learning_rate=0.1, discount_factor=0.9, exploration_rate= 1, exploration_decay_rate=0.995, min_exploration_rate=0.1, trace_decay=0.9):
        self.world = world
        self.turret_group = turret_group
        self.learning_rate = learning_rate
        self.discount_factor = discount_factor
        self.exploration_rate = exploration_rate
        self.exploration_decay_rate = exploration_decay_rate
        self.min_exploration_rate = min_exploration_rate
        self.trace_decay = trace_decay
        self.q_table = {}
        self.e_table = {}

    # Decay the exploration rate but stops at the min threshold
    def decay_exploration_rate(self):
        if (self.exploration_rate * self.exploration_decay_rate) > self.min_exploration_rate:
            self.exploration_rate *= self.exploration_decay_rate
            return self.exploration_rate
        else:
            self.exploration_rate = self.min_exploration_rate
            return self.min_exploration_rate

    # select valid action, either best or random
    def select_action(self, state):
        state_key = self.get_state_key(state)

        if state_key not in self.q_table:
            self.q_table[state_key] = self.initialise_action_values(state)
            self.e_table[state_key] = self.initialise_action_values(state)

        if np.random.rand() < self.exploration_rate:
            action = self.get_random_action(state)
        else:
            valid_actions = self.get_valid_actions(state)
            action_keys = [self.get_action_key(action) for action in valid_actions]
            q_values = [self.q_table[state_key].get(action_key, 0) for action_key in action_keys]
            max_q_value = max(q_values)
            best_actions = [valid_actions[i] for i in range(len(valid_actions)) if q_values[i] == max_q_value]
            action = random.choice(best_actions)

        return action

    # Give a Q-value for a state key not in the Q-table
    def initialise_action_values(self, state):
        action_values = {}
        valid_actions = self.get_valid_actions(state)

        for action in valid_actions:
            action_key = self.get_action_key(action)
            if action_key not in action_values:
                action_values[action_key] = 0

        return action_values

    def get_valid_actions(self, state):
        valid_actions = []

        # Check for valid "create_turret" actions
        for y in range(c.ROWS):
            for x in range(c.COLUMNS):
                if self.is_valid_tile(x, y) and not self.is_tile_occupied(x, y) and state.money > c.BUY_COST:
                    action = {"type": "create_turret", "position": (x, y)}
                    valid_actions.append(action)


        # Check for valid "upgrade_turret" actions
        for turret in self.turret_group:
            if turret.upgrade_level < c.TURRET_LEVELS:
                action = {"type": "upgrade_turret", "position": (turret.tile_x, turret.tile_y)}
                valid_actions.append(action)

        # Add the "do_nothing" action
        valid_actions.append({"type": "do_nothing"})
        return valid_actions

    # makes sure tile is on the map and is green
    def is_valid_tile(self, tile_x, tile_y):
        return 0 <= tile_x < c.COLUMNS and 0 <= tile_y < c.ROWS and self.world.tile_map[(tile_y * c.COLUMNS) + tile_x] == 7

    # checks if turret occupies the tile
    def is_tile_occupied(self, tile_x, tile_y):
        for turret in self.turret_group:
            if (turret.tile_x, turret.tile_y) == (tile_x, tile_y):
                return True
        return False

    def get_random_action(self, state):
        valid_actions = self.get_valid_actions(state)
        return random.choice(valid_actions)

    def learn(self, state, action, reward, next_state, next_action):
        state_key = self.get_state_key(state)
        next_state_key = self.get_state_key(next_state)
        action_key = self.get_action_key(action)
        next_action_key = self.get_action_key(next_action)

        #initialise next state keys in both q and e table
        if next_state_key not in self.q_table:
            self.q_table[next_state_key] = self.initialise_action_values(next_state)
            self.e_table[next_state_key] = self.initialise_action_values(next_state)

        #calculate temporal difference
        temporal_difference = reward + self.discount_factor * self.q_table[next_state_key].get(next_action_key, 0) - self.q_table[state_key].get(action_key, 0)

        if action_key not in self.e_table[state_key]:
            self.e_table[state_key][action_key] = 0

        self.e_table[state_key][action_key] += 1

        #bellman equation with temporal difference
        for s in self.q_table:
            for a in self.q_table[s]:
                self.q_table[s][a] += self.learning_rate * temporal_difference * self.e_table[s][a]
                self.e_table[s][a] *= self.discount_factor * self.trace_decay

    def get_state_key(self, state):
        return (
            state.score,
            state.level,
            state.health,
            state.money,
            state.spawned_enemies,
            state.turret_positions,
            state.turret_levels
        )

    def get_action_key(self, action):
        if action["type"] == "do_nothing":
            return (action["type"],)
        else:
            return (action["type"], action["position"])

    #save q learn agent with q and e table
    def save(self, filename):
        data = {
            'q_table': self.q_table,
            'e_table': self.e_table,
            'learning_rate': self.learning_rate,
            'discount_factor': self.discount_factor,
            'exploration_rate': self.exploration_rate,
            'trace_decay': self.trace_decay
        }
        with open(filename, 'wb') as file:
            pickle.dump(data, file)

    #load q learn agent with q and e table
    def load(self, filename):
        with open(filename, 'rb') as file:
            data = pickle.load(file)
        self.q_table = data['q_table']
        self.e_table = data['e_table']
        self.learning_rate = data['learning_rate']
        self.discount_factor = data['discount_factor']
        self.exploration_rate = data['exploration_rate']
        self.trace_decay = data['trace_decay']