add_library("minim")

from ddf.minim import Minim
from java.awt.event import KeyEvent as AwtKeyEvent
from java.io import File
from javax.sound.sampled import AudioSystem


READY, PLAYING, CRASHED, STAGE_CLEAR = range(4)

# Stages 1 and 2 each last this many points.
# Stage 3 is endless.
POINTS_PER_STAGE = 5

PLAYER_SPEED = 7.0
OBSTACLE_SPEEDS = (10.0, 13.0, 16.0)

# Background movement
BACKGROUND_SPEED = 3.0

# Fraction of the image used to blend the repeating edges.
BACKGROUND_BLEND = 0.25
BACKGROUND_BLEND_STRIPS = 24

GOLD = (255, 224, 152)
NAVY = (19, 51, 78)

state = READY
score = 0
stage = 1

player_x = 0
player_y = 0

next_obstacle = 0
next_hail = 180

sky_scroll = 0.0

obstacles = []
hailstones = []
held_keys = set()

stage_images = {}

player_image = None
enemy_image = None
cloud_image = None

minim = None
music = None
pass_sound = None
crash_sound = None


def find_game_file(filename):
    # Look in the data folder first.
    data_file = File(this.dataPath(filename))
    if data_file.exists():
        return data_file.getAbsolutePath()

    # Then look in the main game folder.
    sketch_file = File(this.sketchPath(filename))
    if sketch_file.exists():
        return sketch_file.getAbsolutePath()

    return None


def load_game_image(filename):
    path = find_game_file(filename)

    if path is None:
        print("Could not find image: " + filename)
        return None

    picture = loadImage(path)

    if picture is None:
        print("Could not load image: " + filename)

    return picture


def setup():
    global minim, music, pass_sound, crash_sound
    global player_image, enemy_image, cloud_image

    size(900, 520)
    frameRate(60)
    textFont(createFont("SansSerif", 24))

    reset_flight()

    # Load your plane, the enemy plane, and the cloud.
    player_image = load_game_image("driver_plane.png")
    enemy_image = load_game_image("obstacle_plane.png")
    cloud_image = load_game_image("cloud.png")

    # Load the music using Minim.
    try:
        minim = Minim(this)
        audio_path = find_game_file("audio.mpeg")

        if audio_path is not None:
            music = minim.loadFile(audio_path)
        else:
            print("Could not find audio.mpeg")

    except Exception as error:
        print("Could not load music: " + str(error))

    # Optional sound effects.
    pass_sound = load_sound("pass.wav")
    crash_sound = load_sound("crash.wav")


def load_sound(filename):
    path = find_game_file(filename)

    if path is None:
        return None

    try:
        stream = AudioSystem.getAudioInputStream(File(path))
        clip = AudioSystem.getClip()
        clip.open(stream)
        stream.close()
        return clip

    except Exception as error:
        print("Could not load sound " + filename + ": " + str(error))
        return None


def play_effect(clip):
    if clip is not None:
        clip.stop()
        clip.setFramePosition(0)
        clip.start()


def start_music():
    if music is not None:
        music.loop()


def pause_music():
    if music is not None:
        music.pause()


def player_scale():
    # Your plane stays normal-sized in stages 1 and 2.
    if stage < 3:
        return 1.0

    # Stage 3 begins after stages 1 and 2 are completed.
    stage_3_start_score = POINTS_PER_STAGE * 2
    points_in_stage_3 = max(0, score - stage_3_start_score)

    # Grow by 10% for each point in stage 3.
    # Maximum size is three times the original size.
    return min(3.0, 1.0 + points_in_stage_3 * 0.10)


def draw():
    if not focused:
        held_keys.clear()

    if state == PLAYING:
        update_flight()

    draw_sky()

    for obstacle in obstacles:
        obstacle.display()

    for hail in hailstones:
        hail.display()

    draw_player()
    draw_score()

    if state == READY:
        draw_panel(
            "Sky Dodge",
            "Fly with the arrow keys or WASD",
            "Press Space to take off"
        )

    elif state == CRASHED:
        draw_panel(
            "You crashed!",
            "Final score  " + str(score),
            "Press Space to fly again"
        )

    elif state == STAGE_CLEAR:
        draw_panel(
            "Stage " + str(stage) + " complete!",
            "Score  " + str(score),
            "Press Space to continue"
        )


def reset_flight():
    global score, stage, player_x, player_y
    global next_obstacle, next_hail, sky_scroll

    del obstacles[:]
    del hailstones[:]

    stage = 1
    score = 0
    sky_scroll = 0.0

    player_x = width * 0.24
    player_y = height * 0.54

    next_obstacle = 26
    next_hail = 180


def update_flight():
    global player_x, player_y
    global next_obstacle, next_hail
    global score, state

    horizontal = int(
        RIGHT in held_keys or AwtKeyEvent.VK_D in held_keys
    )
    horizontal -= int(
        LEFT in held_keys or AwtKeyEvent.VK_A in held_keys
    )

    vertical = int(
        DOWN in held_keys or AwtKeyEvent.VK_S in held_keys
    )
    vertical -= int(
        UP in held_keys or AwtKeyEvent.VK_W in held_keys
    )

    speed = PLAYER_SPEED

    if horizontal and vertical:
        speed *= 0.7071

    # Keep the plane within the screen as it grows.
    scale_amount = player_scale()
    half_width = 45 * scale_amount
    half_height = 19 * scale_amount

    player_x = constrain(
        player_x + horizontal * speed,
        half_width,
        width - half_width
    )

    player_y = constrain(
        player_y + vertical * speed,
        max(72, half_height),
        height - half_height
    )

    # Create a cloud or enemy plane.
    next_obstacle -= 1

    if next_obstacle <= 0:
        obstacles.append(
            Obstacle(
                width + 130,
                random(68, height - 40),
                random(1) < 0.55
            )
        )

        next_obstacle = 92 + int(random(15))

    obstacle_speed = OBSTACLE_SPEEDS[stage - 1]

    for obstacle in obstacles:
        obstacle.x -= obstacle_speed

    # Hail starts in stage 2.
    if stage >= 2:
        next_hail -= 1

        if next_hail <= 0:
            # Two hailstones in stage 2, three in stage 3.
            number_of_hailstones = 2 if stage == 2 else 3

            for i in range(number_of_hailstones):
                hailstones.append(
                    Hailstone(
                        random(20, width - 20),
                        stage
                    )
                )

            if stage == 2:
                next_hail = 45 + int(random(20))
            else:
                next_hail = 30 + int(random(15))

        for hail in hailstones:
            hail.y += hail.speed

        hailstones[:] = [
            hail for hail in hailstones
            if hail.y < height + 20
        ]

    # Check for crashes before awarding points.
    for obstacle in obstacles:
        if obstacle.hits_player():
            state = CRASHED
            pause_music()
            play_effect(crash_sound)
            return

    for hail in hailstones:
        if overlaps_player(
            hail.x,
            hail.y,
            hail.radius,
            hail.radius
        ):
            state = CRASHED
            pause_music()
            play_effect(crash_sound)
            return

    # Award one point for each obstacle passed.
    for obstacle in obstacles:
        if (
            not obstacle.passed
            and obstacle.right_edge() < player_x - 35 * player_scale()
        ):
            obstacle.passed = True
            score += 1
            play_effect(pass_sound)

            # Only stages 1 and 2 end.
            # Stage 3 continues until the player crashes.
            if stage < 3 and score >= stage * POINTS_PER_STAGE:
                state = STAGE_CLEAR
                pause_music()
                return

    obstacles[:] = [
        obstacle for obstacle in obstacles
        if obstacle.right_edge() >= 0
    ]


def advance_stage():
    global state, stage, next_obstacle, next_hail, sky_scroll

    if state == STAGE_CLEAR:
        stage += 1

        del obstacles[:]
        del hailstones[:]

        next_obstacle = 90
        next_hail = 180
        sky_scroll = 0.0

        held_keys.clear()
        state = PLAYING
        start_music()


def keyPressed(event):
    global state

    button = event.getKeyCode()

    if button not in held_keys:
        if (
            button == AwtKeyEvent.VK_SPACE
            and state in (READY, CRASHED)
        ):
            reset_flight()
            state = PLAYING

            if music is not None:
                music.rewind()

            start_music()

        elif (
            button == AwtKeyEvent.VK_SPACE
            and state == STAGE_CLEAR
        ):
            advance_stage()

    held_keys.add(button)


def keyReleased(event):
    held_keys.discard(event.getKeyCode())


def load_stage_image(stage_number):
    # Windows may hide the .jpg or .jpeg extension.
    for extension in (".jpg", ".jpeg"):
        filename = "stage_" + str(stage_number) + extension
        path = find_game_file(filename)

        if path is not None:
            picture = loadImage(path)

            if picture is not None:
                return picture

    print("Could not find image for stage " + str(stage_number))
    return None


def draw_background_tile(picture, tile_x, image_y,
                         image_width, image_height, blend_width):
    """
    Draw one background image.

    The left edge is drawn in gradually brighter strips so
    that it blends into the image immediately before it.
    """
    source_blend = int(picture.width * BACKGROUND_BLEND)
    source_blend = max(1, source_blend)

    # Fade in the left part of this tile.
    for i in range(BACKGROUND_BLEND_STRIPS):
        source_x1 = int(
            source_blend * i / float(BACKGROUND_BLEND_STRIPS)
        )
        source_x2 = int(
            source_blend * (i + 1) / float(BACKGROUND_BLEND_STRIPS)
        )

        if source_x2 <= source_x1:
            continue

        destination_x1 = tile_x + image_width * source_x1 / float(picture.width)
        destination_x2 = tile_x + image_width * source_x2 / float(picture.width)

        alpha = 255.0 * (i + 0.5) / BACKGROUND_BLEND_STRIPS
        tint(255, alpha)

        image(
            picture,
            destination_x1,
            image_y,
            destination_x2 - destination_x1,
            image_height,
            source_x1,
            0,
            source_x2,
            picture.height
        )

    # Draw the rest of the tile normally.
    noTint()

    image(
        picture,
        tile_x + blend_width,
        image_y,
        image_width - blend_width,
        image_height,
        source_blend,
        0,
        picture.width,
        picture.height
    )


def draw_sky():
    global sky_scroll

    if stage not in stage_images:
        stage_images[stage] = load_stage_image(stage)

    picture = stage_images[stage]

    if picture is None or picture.width <= 0 or picture.height <= 0:
        background(100, 180, 220)
        return

    # Make the image large enough to cover the screen.
    image_scale = max(
        width / float(picture.width),
        height / float(picture.height)
    )

    image_width = picture.width * image_scale
    image_height = picture.height * image_scale
    image_y = (height - image_height) / 2.0

    # The full repeating pattern consists of the original image
    # followed by its mirror.
    pattern_width = image_width * 2.0

    if state == PLAYING:
        sky_scroll = (sky_scroll + BACKGROUND_SPEED) % pattern_width

    imageMode(CORNER)
    noTint()

    # Draw enough copies to cover the screen as they move.
    for tile_number in range(4):
        tile_x = tile_number * image_width - sky_scroll

        if tile_x >= width or tile_x + image_width <= 0:
            continue

        pushMatrix()

        if tile_number % 2 == 0:
            # Original image.
            translate(tile_x, image_y)
            image(picture, 0, 0, image_width, image_height)
        else:
            # Mirrored image: its edge matches the previous tile.
            translate(tile_x + image_width, image_y)
            scale(-1, 1)
            image(picture, 0, 0, image_width, image_height)

        popMatrix()


def draw_player():
    scale_amount = player_scale()

    plane_width = 90 * scale_amount
    plane_height = 38 * scale_amount

    if player_image is not None:
        imageMode(CENTER)
        image(
            player_image,
            player_x,
            player_y,
            plane_width,
            plane_height
        )
        imageMode(CORNER)

    else:
        # Fallback if driver_plane.png cannot be found.
        noStroke()
        fill(*GOLD)
        ellipse(
            player_x,
            player_y,
            plane_width,
            plane_height
        )


def draw_score():
    noStroke()
    fill(*NAVY)
    rect(20, 18, 340, 42, 12)

    fill(255)
    textAlign(LEFT, CENTER)
    textSize(19)

    label = "Score  " + str(score) + "    Stage  " + str(stage)

    if stage == 3:
        label += "    Size  " + str(round(player_scale(), 1)) + "x"

    text(label, 34, 38)


def draw_panel(title, detail, prompt):
    center_x = width / 2.0
    center_y = height / 2.0

    noStroke()
    fill(16, 44, 67, 115)
    rect(0, 0, width, height)

    fill(*NAVY)
    rect(center_x - 218, center_y - 96, 436, 192, 22)

    textAlign(CENTER, CENTER)

    fill(255)
    textSize(48)
    text(title, center_x, center_y - 44)

    fill(213, 234, 244)
    textSize(19)
    text(detail, center_x, center_y + 7)

    fill(*GOLD)
    textSize(18)
    text(prompt, center_x, center_y + 53)


def ellipse_overlaps_box(x, y, rx, ry, left, top, right, bottom):
    dx = (x - constrain(x, left, right)) / float(rx)
    dy = (y - constrain(y, top, bottom)) / float(ry)

    return dx * dx + dy * dy <= 1


def overlaps_player(x, y, rx, ry):
    # The collision area grows along with your plane.
    scale_amount = player_scale()

    return ellipse_overlaps_box(
        x, y, rx, ry,
        player_x - 35 * scale_amount,
        player_y - 10 * scale_amount,
        player_x + 35 * scale_amount,
        player_y + 10 * scale_amount
    )


class Obstacle(object):
    def __init__(self, x, y, cloud):
        self.x = x
        self.y = y
        self.cloud = cloud

        # Enemy planes remain the same size.
        self.half_width = 55 if cloud else 45
        self.passed = False

    def right_edge(self):
        return self.x + self.half_width

    def hits_player(self):
        if self.cloud:
            return overlaps_player(
                self.x,
                self.y,
                48,
                17
            )

        return overlaps_player(
            self.x,
            self.y,
            38,
            12
        )

    def display(self):
        imageMode(CENTER)

        if self.cloud:
            if cloud_image is not None:
                image(
                    cloud_image,
                    self.x,
                    self.y,
                    110,
                    48
                )
            else:
                noStroke()
                fill(225, 235, 245)
                ellipse(self.x, self.y, 100, 36)

        else:
            if enemy_image is not None:
                image(
                    enemy_image,
                    self.x,
                    self.y,
                    90,
                    38
                )
            else:
                noStroke()
                fill(255, 141, 130)
                ellipse(self.x, self.y, 80, 20)

        imageMode(CORNER)


class Hailstone(object):
    def __init__(self, x, current_stage):
        self.x = x

        # Hailstones begin at slightly different heights.
        self.y = random(-90, -20)
        self.radius = 9

        # Each hailstone has its own falling speed.
        if current_stage == 2:
            self.speed = random(6.0, 10.0)
        else:
            self.speed = random(8.0, 13.0)

    def display(self):
        noStroke()

        fill(110, 165, 190)
        ellipse(
            self.x,
            self.y,
            self.radius * 2,
            self.radius * 2
        )

        fill(225, 248, 255)
        ellipse(
            self.x - 2,
            self.y - 2,
            self.radius * 1.2,
            self.radius * 1.2
        )
