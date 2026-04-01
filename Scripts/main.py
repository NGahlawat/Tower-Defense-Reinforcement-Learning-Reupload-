import sys
import pygame as pg
import json
from enemy import Enemy
from world import World
from turret import Turret
from button import Button
import constants as c
import argparse
from agentLoader import load_agent
from gamestate import GameStateFeatures
import pickle
import matplotlib.pyplot as plt
import numpy as np


# Used in the command line to allow certain actions to happen
def parse_arguments():
    parser = argparse.ArgumentParser()
    parser.add_argument('-a', '--agent', help='Agent to use')
    parser.add_argument('-n', '--num_episodes', type=int, default=1, help='Number of episodes to run')
    parser.add_argument('-t', '--num_train_episodes', type=int, default=0, help='Number of episodes to train the agent')
    parser.add_argument('-l', '--load', help='File to load agent state from')
    parser.add_argument('-s', '--save', help='File to save agent state in')
    return parser.parse_args()


# initialise pygame
pg.init()

clock = pg.time.Clock()

# create game window
screen = pg.display.set_mode((c.SCREEN_WIDTH + c.SIDE_PANEL, c.SCREEN_HEIGHT))
pg.display.set_caption("Tower Defence")

# game variables
game_over = False
# -1 is a loss and 1 is a win
game_outcome = 0
level_started = False
last_enemy_spawn = pg.time.get_ticks()
placing_turrets = False
selected_turret = None

# load images
# map
map_image = pg.image.load('../Levels/level.png').convert_alpha()

# turret spritesheets
turret_spritesheets = []
for x in range(1, c.TURRET_LEVELS + 1):
    turret_sheet = pg.image.load(f'../Assets/images/turrets/turret_{x}.png').convert_alpha()
    turret_spritesheets.append(turret_sheet)
# turret image for mouse cursor
cursor_turret = pg.image.load('../Assets/images/turrets/cursor_turret.png').convert_alpha()

# enemy
enemy_images = {
    "weak": pg.image.load('../Assets/images/enemies/enemy_1.png').convert_alpha(),
    "medium": pg.image.load('../Assets/images/enemies/enemy_2.png').convert_alpha(),
    "strong": pg.image.load('../Assets/images/enemies/enemy_3.png').convert_alpha(),
    "elite": pg.image.load('../Assets/images/enemies/enemy_4.png').convert_alpha(),
}

# buttons
buy_turret_image = pg.image.load('../Assets/images/buttons/buy_turret.png').convert_alpha()
cancel_image = pg.image.load('../Assets/images/buttons/cancel.png').convert_alpha()
upgrade_turret_image = pg.image.load('../Assets/images/buttons/upgrade_turret.png').convert_alpha()
begin_image = pg.image.load('../Assets/images/buttons/begin.png').convert_alpha()
fast_forward_image = pg.image.load('../Assets/images/buttons/fast_forward.png').convert_alpha()

# gui
heart_image = pg.image.load('../Assets/images/gui/heart.png').convert_alpha()
coin_image = pg.image.load('../Assets/images/gui/coin.png').convert_alpha()

# load json data for level
with open('../Levels/level.tmj') as file:
    world_data = json.load(file)

# load fonts for displaying text on screen
text_font = pg.font.SysFont("Consolas", 24, bold=True)
Large_font = pg.font.SysFont("Consolas", 36)


# function for outputting text
def draw_text(text, font, text_col, x, y):
    img = font.render(text, True, text_col)
    screen.blit(img, (x, y))


def display_data():
    # draw panel
    pg.draw.rect(screen, "maroon", (c.SCREEN_WIDTH, 0, c.SIDE_PANEL, c.SCREEN_HEIGHT))
    pg.draw.rect(screen, "grey0", (c.SCREEN_WIDTH, 0, c.SIDE_PANEL, 400), 2)

    # display data
    draw_text("Level: " + str(world.level), text_font, "green", c.SCREEN_WIDTH + 10, 10)
    screen.blit(heart_image, (c.SCREEN_WIDTH + 10, 35))
    draw_text(str(world.health), text_font, "grey100", c.SCREEN_WIDTH + 50, 40)
    screen.blit(coin_image, (c.SCREEN_WIDTH + 10, 65))
    draw_text(str(world.money), text_font, "yellow", c.SCREEN_WIDTH + 50, 70)
    draw_text("Score: " + str(world.score), text_font, "black", c.SCREEN_WIDTH + 10, 100)


def create_turret(mouse_pos):
    mouse_tile_x = mouse_pos[0] // c.TILE_SIZE
    mouse_tile_y = mouse_pos[1] // c.TILE_SIZE
    # calculate the sequential number of the tile
    mouse_tile_num = (mouse_tile_y * c.COLUMNS) + mouse_tile_x
    # check if tile is grass
    if world.tile_map[mouse_tile_num] == 7:
        # check if there isn't already a turret there
        space_is_free = True
        for turret in turret_group:
            if (mouse_tile_x, mouse_tile_y) == (turret.tile_x, turret.tile_y):
                space_is_free = False
        if space_is_free == True:
            new_turret = Turret(turret_spritesheets, mouse_tile_x, mouse_tile_y)
            turret_group.add(new_turret)
            # deduct cost of turret
            world.money -= c.BUY_COST


def select_turret(mouse_pos):
    mouse_tile_x = mouse_pos[0] // c.TILE_SIZE
    mouse_tile_y = mouse_pos[1] // c.TILE_SIZE
    for turret in turret_group:
        if (mouse_tile_x, mouse_tile_y) == (turret.tile_x, turret.tile_y):
            return turret


def clear_selection():
    for turret in turret_group:
        turret.selected = False


# Get a state from
def get_state(world, turret_group):
    state = {
        "score": world.score,
        "level": world.level,
        "health": world.health,
        "money": world.money,
        "spawned_enemies": world.spawned_enemies,
        "turret_positions": [(turret.tile_x, turret.tile_y) for turret in turret_group],
        "turret_levels": [turret.upgrade_level for turret in turret_group]
    }
    return GameStateFeatures(world, state)


def compute_rewards(world, current_state, next_state):
    reward = next_state.score - current_state.score
    if reward == 0:
        return -1
    return reward


# create world
world = World(world_data, map_image)
world.process_data()
world.process_enemies()

# create groups
enemy_group = pg.sprite.Group()
turret_group = pg.sprite.Group()

# Parse command-line arguments
args = parse_arguments()
agentName = args.agent
num_episodes = args.num_episodes
num_train_episodes = args.num_train_episodes
load_file = args.load
save_file = args.save

# Load the specified agent if provided
agent = None
if agentName:
    Agent = load_agent(agentName)
    agent = Agent(world, turret_group)
    if load_file:
        try:
            agent.load(load_file)
            agent.exploration_rate = 0.0  # Set exploration rate to 0 to disable learning
            print(f"Loaded agent state from {load_file}")
        except (FileNotFoundError, AttributeError):
            print(f"Invalid file: {load_file}")
            sys.exit(1)

# create buttons
turret_button = Button(c.SCREEN_WIDTH + 30, 120, buy_turret_image, True)
cancel_button = Button(c.SCREEN_WIDTH + 50, 180, cancel_image, True)
upgrade_button = Button(c.SCREEN_WIDTH + 5, 180, upgrade_turret_image, True)
begin_button = Button(c.SCREEN_WIDTH + 60, 300, begin_image, True)
fast_forward_button = Button(c.SCREEN_WIDTH + 50, 300, fast_forward_image, False)

level_start = 0
game_num = 0
num_wins = 0
learning_mode = True

episodes = []
scores = []

#Used to initialise a graph. Uncomment these line and line 488 to use graph
#if agent:
 #plt.ion()  # Enable interactive mode
 #plt.figure(figsize=(8, 6))
 #plt.axis([0, num_episodes, -20000, 40000])
 #plt.xlabel("Episode")
 #plt.ylabel("Final Score")
 #plt.title("Agent Performance")
 #plt.grid(True)

# game loop
for episode in range(num_episodes):
    state_num = 0
    game_over = False
    world.score = c.SCORE
    world.money = c.MONEY
    world.health = c.HEALTH
    world.level = 1
    world.reset_level()
    world.process_enemies()
    enemy_group.empty()
    turret_group.empty()
    #set game speed
    if agent:
        level_started = True
        world.game_speed = 10
        spawn_cooldown = c.SPAWN_COOLDOWN // 10

        #decay exporation rate after each episode
        if episode < num_train_episodes:
            try:
                agent.decay_exploration_rate()
            except AttributeError:
                pass
            learning_mode = True
        else:
            learning_mode = False
            agent.exploration_rate = 0.0

    #normal game speed for normal game
    else:
        level_started = False
        world.game_speed = 1
        spawn_cooldown = c.SPAWN_COOLDOWN

    #get initial state
    current_state = get_state(world, turret_group)
    next_state = None

    last_action = 0
    action_executed = False

    run = True
    while run:
        clock.tick(c.FPS)

        ###########################
        # UPDATING SECTION
        ###########################

        if game_over == False:
            # check if player has lost
            if world.health == 0:
                game_outcome = -1
                world.score -= 10000
                game_num += 1
                print(f"Game {game_num}: You lost! Your final score was {world.score}")
                game_over = True
            if world.level > c.TOTAL_LEVELS:
                game_outcome = 1
                game_over = True

            # update groups
            enemy_group.update(world)
            turret_group.update(enemy_group, world)

            # higlight selected turret
            if selected_turret:
                selected_turret.selected = True

        ###########################
        # DRAWING SECTION
        ###########################

        # draw level
        world.draw(screen)
        # draw groups
        enemy_group.draw(screen)
        for turret in turret_group:
            turret.draw(screen)
        display_data()

        if game_over == False:
            # check if the level has been started or not
            if not agent:
                if level_started == False:
                    if begin_button.draw(screen):
                        level_started = True
            else:
                level_started = True
            if level_started:
                if agent:
                    if not action_executed:
                        action = agent.select_action(current_state)

                        # Execute the action
                        if action["type"] == "create_turret":
                            tile_x, tile_y = action["position"]
                            if world.money >= c.BUY_COST:
                                new_turret = Turret(turret_spritesheets, tile_x, tile_y)
                                turret_group.add(new_turret)
                                world.money -= c.BUY_COST
                        elif action["type"] == "upgrade_turret":
                            tile_x, tile_y = action["position"]
                            for turret in turret_group:
                                if (turret.tile_x, turret.tile_y) == (tile_x, tile_y):
                                    if world.money >= c.UPGRADE_COST and turret.upgrade_level < c.TURRET_LEVELS:
                                        turret.upgrade()
                                        world.money -= c.UPGRADE_COST
                        last_action = pg.time.get_ticks()
                        action_executed = True
                    else:
                        #Gets next state and reward to help agent learn and update
                        if pg.time.get_ticks() - last_action > 800:
                            next_state = get_state(world, turret_group)
                            next_action = agent.select_action(next_state)

                            if learning_mode:
                                #Q-Learn
                                try:
                                    #Compute rewards based on the game state
                                    reward = compute_rewards(world, current_state, next_state)
                                    agent.learn(current_state, action, reward, next_state, next_action)
                                except AttributeError:
                                    pass
                                #Monte-Carlo
                                try:
                                    reward = compute_rewards(world, current_state, next_state)
                                    agent.update(current_state, action, reward)
                                except AttributeError:
                                    pass

                            current_state = next_state
                            action_executed = False

                #fast forward option
                if not agent:
                    world.game_speed = 1
                    spawn_cooldown = c.SPAWN_COOLDOWN
                    if fast_forward_button.draw(screen):
                        world.game_speed = 10
                        spawn_cooldown = c.SPAWN_COOLDOWN // 10

                #spawn enemies
                if pg.time.get_ticks() - last_enemy_spawn > spawn_cooldown:
                    if world.spawned_enemies < len(world.enemy_list):
                        enemy_type = world.enemy_list[world.spawned_enemies]
                        enemy = Enemy(enemy_type, world.waypoints, enemy_images)
                        enemy_group.add(enemy)
                        world.spawned_enemies += 1
                        last_enemy_spawn = pg.time.get_ticks()
                #check if the wave is finished
                if agent:
                    if world.check_level_complete_agent(level_start) == True:
                        world.score += 15 * c.LEVEL_COMPLETE_REWARD
                        world.money += c.LEVEL_COMPLETE_REWARD
                        world.level += 1
                        level_start = pg.time.get_ticks()
                        if world.level > c.TOTAL_LEVELS:
                            game_outcome = 1
                            game_over = True
                            if not learning_mode:
                                num_wins += 1
                            game_num += 1
                            world.score += 10000
                            print(f"Game {game_num}: You Won! Your final score was {world.score}")
                            run = False
                        else:
                            level_started = False
                            world.reset_level()
                            world.process_enemies()
                else:
                    if world.check_level_complete() == True:
                        world.score += 5 * c.LEVEL_COMPLETE_REWARD
                        world.money += c.LEVEL_COMPLETE_REWARD
                        world.level += 1
                        level_start = pg.time.get_ticks()
                        if world.level > c.TOTAL_LEVELS:
                            game_outcome = 1
                            game_over = True
                            num_wins += 1
                            game_num += 1
                            world.score += 10000
                            print(f"Game {game_num}: You Won! Your final score was {world.score}")
                            run = False
                        else:
                            level_started = False
                            world.reset_level()
                            world.process_enemies()

            #draw buttons
            #button for placing turrets
            #for the turret button, show cost of turret and draw button
            if not agent:
                draw_text(str(c.BUY_COST), text_font, "yellow", c.SCREEN_WIDTH + 215, 135)
                screen.blit(coin_image, (c.SCREEN_WIDTH + 260, 130))
                if turret_button.draw(screen):
                    placing_turrets = True
                #if placing turrets then show the cancel button aswell
                if placing_turrets == True:
                    #show cursor as turret
                    cursor_rect = cursor_turret.get_rect()
                    cursor_pos = pg.mouse.get_pos()
                    cursor_rect.center = cursor_pos
                    if cursor_pos[0] <= c.SCREEN_WIDTH:
                        screen.blit(cursor_turret, cursor_rect)
                    if cancel_button.draw(screen):
                        placing_turrets = False
                #if a turret is selected, show the upgrade button
                if selected_turret:
                    #if a turret can be upgraded then show
                    if selected_turret.upgrade_level < c.TURRET_LEVELS:
                        draw_text(str(c.UPGRADE_COST), text_font, "yellow", c.SCREEN_WIDTH + 215, 195)
                        screen.blit(coin_image, (c.SCREEN_WIDTH + 260, 190))
                        if upgrade_button.draw(screen):
                            if world.money >= c.UPGRADE_COST:
                                selected_turret.upgrade()
                                world.money -= c.UPGRADE_COST
        else:
            run = False
        #event handler
        for event in pg.event.get():
            #quit program
            if event.type == pg.QUIT:
                run = False
            #mouse click
            if event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
                mouse_pos = pg.mouse.get_pos()
                #check if mouse is on the game area
                if mouse_pos[0] < c.SCREEN_WIDTH and mouse_pos[1] < c.SCREEN_HEIGHT:
                    #clear selected turrets
                    selected_turret = None
                    clear_selection()
                    if placing_turrets == True:
                        #check if there is enough money for our turret
                        if world.money >= c.BUY_COST:
                            create_turret(mouse_pos)
                    else:
                        selected_turret = select_turret(mouse_pos)
        # update display
        pg.display.flip()





    #Q-learn once more before game finishes, to get the final terminal state reward
    if agent and learning_mode:
        try:
            next_state = get_state(world, turret_group)
            reward = compute_rewards(world, current_state, next_state)
            next_action = agent.select_action(next_state)
            agent.learn(current_state, action, reward, next_state, next_action)
        except AttributeError:
            pass

    #Mnte-Carlo buffer update once more before game finishes, to get the final terminal state reward
    if agent and learning_mode:
        try:
            reward = compute_rewards(world, current_state, next_state)
            agent.update(current_state, action, reward)
            agent.improve_policy()
        except AttributeError:
            pass

    #save agent version at the end of episode
    if save_file:
        try:
            agent.save(save_file)
        except AttributeError:
            pass

    #update graph
    #if agent:
        #episodes.append(episode + 1)
        #scores.append(world.score)
        #plt.scatter(episodes, scores, s = 2)
        #plt.pause(0.05)

#Disable interactive mode
#if agent:
    #plt.ioff()
    #plt.show()
print(f"You won {num_wins}/{(num_episodes - num_train_episodes)} games")
