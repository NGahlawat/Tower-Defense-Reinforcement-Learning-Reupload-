import numpy as np
import constants as c
import random
import pickle


class MonteCarloAgent:
    def __init__(self, world, turret_group, discount_factor=0.9, exploration_rate=1, exploration_decay=0.995, min_exploration_rate=0.1):
        self.world = world
        self.turret_group = turret_group
        self.discount_factor = discount_factor
        self.exploration_rate = exploration_rate
        self.exploration_decay = exploration_decay
        self.min_exploration_rate = min_exploration_rate
        self.q_table = {}
        self.returns = {}
        self.episode_buffer = []

    #select valid action, either best or random
    def select_action(self, state):
        state_key = self.get_state_key(state)

        if state_key not in self.q_table:
            self.q_table[state_key] = self.initialise_action_values(state)

        if np.random.rand() < self.exploration_rate:
            action = self.get_random_action(state)
        else:
            valid_actions = self.get_valid_actions(state)
            action_keys = [self.get_action_key(action) for action in valid_actions]
            q_values = [self.q_table[state_key].get(action_key, 0) for action_key in action_keys]
            max_q_value = max(q_values)
            #get the action state with the highest q value
            best_actions = [valid_actions[i] for i in range(len(valid_actions)) if q_values[i] == max_q_value]
            #if they are all 0 or more than 1
            action = random.choice(best_actions)

        return action

    #adds state-action pair and reward values into a buffer to be used at the end of the episode.
    def update(self, state, action, reward):
        self.episode_buffer.append((state, action, reward))

    #Function does the policy evaluation and improvement
    def improve_policy(self):

        #cumulative reward
        G = 0

        #Set used to only visit once
        visited_state_action_pairs = set()

        for state, action, reward in reversed(self.episode_buffer):
            state_key = self.get_state_key(state)
            action_key = self.get_action_key(action)
            sa_pair = (state_key, action_key)

            #add reward per state-action pair
            G = (self.discount_factor * G) + reward

            if sa_pair not in visited_state_action_pairs:
                if state_key not in self.returns:
                    self.returns[state_key] = {action_key: [G]}
                else:
                    if action_key not in self.returns[state_key]:
                        self.returns[state_key][action_key] = [G]
                    else:
                        self.returns[state_key][action_key].append(G)

                #find mean returns of certain state-action pairs and add them to Q-table
                self.q_table[state_key][action_key] = np.mean(self.returns[state_key][action_key])
                visited_state_action_pairs.add(sa_pair)

        # Reset episode buffer
        self.episode_buffer = []

    def get_random_action(self, state):
        valid_actions = self.get_valid_actions(state)
        return random.choice(valid_actions)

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

    #makes sure tile is on the map and is green
    def is_valid_tile(self, tile_x, tile_y):
        return 0 <= tile_x < c.COLUMNS and 0 <= tile_y < c.ROWS and self.world.tile_map[(tile_y * c.COLUMNS) + tile_x] == 7

    #checks if turret occupies the tile
    def is_tile_occupied(self, tile_x, tile_y):
        for turret in self.turret_group:
            if (turret.tile_x, turret.tile_y) == (tile_x, tile_y):
                return True
        return False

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
            return (action["type"], None)
        else:
            return (action["type"], action["position"])


    #Give a Q-value for a state key not in the Q-table
    def initialise_action_values(self, state):
        action_values = {}
        valid_actions = self.get_valid_actions(state)

        for action in valid_actions:
            action_key = self.get_action_key(action)
            if action_key not in action_values:
                action_values[action_key] = 0

        return action_values

    #Decay the exploration rate but stops at the min threshold
    def decay_exploration_rate(self):
        if (self.exploration_rate * self.exploration_decay) > self.min_exploration_rate:
            self.exploration_rate *= self.exploration_decay
            return self.exploration_rate
        else:
            self.exploration_rate = self.min_exploration_rate
            return self.min_exploration_rate

    #save agent
    def save(self, filename):
        with open(filename, 'wb') as file:
            pickle.dump(self.q_table, file)

    #load agent
    def load(self, filename):
        with open(filename, 'rb') as file:
            self.q_table = pickle.load(file)