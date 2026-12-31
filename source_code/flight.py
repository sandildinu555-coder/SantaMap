import math
import pygame as pg
from .database import ROOT, load
from .routes import selecting_rout

navy, cream, gold, red, green = "#092f3b", "#fff8e6", "#ffcc65", "#c7353f", "#146755"


def asset(file, size):
    raw = pg.image.load(ROOT / "game_images" / file).convert_alpha()
    return pg.transform.smoothscale(raw, size)


def initialize(data=ROOT / "data"):
    global rows, ids, matrix, source, points, countries, window, canvas, clock, fonts
    global world, right, left, speeds, speed, select_mode, panel, chosen, query, scroll, route_scroll, buttons, trail
    rows, ids, matrix, source = load(data)
    pins = {
        c: (float(x) * 1200 / 1774, 65 + float(y) * 600 / 887)
        for c, x, y in map(
            str.split, (ROOT / "game_images" / "pins.txt").read_text().splitlines()
        )
    }
    points = [pg.Vector2(pins[r[0]]) for r in rows]
    countries = sorted(range(1, len(rows)), key=lambda i: rows[i][1])
    pg.display.init()
    pg.font.init()
    fonts = {s: pg.font.Font(None, s) for s in (18, 21, 24, 28, 36, 42)}
    window = pg.display.set_mode((1200, 740), pg.RESIZABLE)
    pg.display.set_caption("SantaMap | Winter flight")
    canvas = pg.Surface((1200, 740))
    clock = pg.time.Clock()
    world = asset("world_map.png", (1200, 600))
    right = asset("santa.png", (112, 57))
    left = pg.transform.flip(right, True, False)
    speeds = [0.5, 1, 2, 4, 8]
    speed = 1
    select_mode = False
    panel = False
    chosen = []
    query = ""
    scroll = route_scroll = 0
    buttons = []
    trail = pg.Surface((1200, 600), pg.SRCALPHA)

    reset()


def text(label, x, y, size=24, color=cream, center=False, width=500):
    font = fonts[size]
    label = str(label)
    if font.size(label)[0] > width:
        while font.size(label + "...")[0] > width:
            label = label[:-1]
        label += "..."
    img = font.render(label, True, color)
    rect = img.get_rect()
    if center:
        rect.center = x, y
    else:
        rect.midleft = x, y
    canvas.blit(img, rect)


def button(action, label, x, y, w, h, color=green, size=24):
    box = pg.Rect(x, y, w, h)
    pg.draw.rect(canvas, color, box, border_radius=min(13, h // 2))
    text(label, *box.center, size, cream, True, w - 6)
    buttons.append((box, action))


def delivery_route(matrix, selection=None):
    """Return original matrix IDs. None means all countries, [] means no stops."""
    if selection is None:
        return selecting_rout(matrix, [])
    if not selection:
        return [0]

    # A stable order makes equal distances independent of click order.
    countries = sorted(selection)
    indices = [0] + countries
    local_route = selecting_rout(matrix, countries)
    return [indices[i] for i in local_route]


def reset():
    global route, leg, elapsed, km, state
    route = delivery_route(matrix, chosen if select_mode else None)
    leg, elapsed, km, state = 0, 0, 0, "Ready"
    trail.fill((0, 0, 0, 0))


def segment(i):
    a, b = route[i : i + 2]
    p, q = points[a], points[b]
    dx = (q.x - p.x + 600) % 1200 - 600
    return p, pg.Vector2(dx, q.y - p.y), matrix[a, b]


def dots(surface, p, delta, fraction, offset):
    steps = max(1, math.ceil(delta.length() / 10))
    for k in range(1, int(steps * fraction) + 1):
        pt = p + delta * (k / steps)
        xy = round(pt.x) % 1200, round(pt.y) - offset
        pg.draw.circle(surface, navy, xy, 3)
        pg.draw.circle(surface, gold, xy, 2)


def map_view(dt, now):
    global leg, elapsed, km, state
    canvas.blit(world, (0, 65))
    if state == "Flying":
        elapsed += dt * speeds[speed]
    pos = points[0]
    sprite = right
    distance = km
    if leg + 1 < len(route):
        p, delta, length = segment(leg)
        duration = 0.48 + min(length / 2000, 2.8)
        t = min(1, elapsed / duration)
        pos = p + delta * t
        pos.x %= 1200
        sprite = left if delta.x < 0 else right
        distance += length * t
        if t >= 1 and state == "Flying":
            dots(trail, p, delta, 1, 65)
            if elapsed >= duration + 0.32:
                km += length
                leg += 1
                elapsed = 0
                if leg == len(route) - 1:
                    state = "Home"
    canvas.blit(trail, (0, 65))
    if leg + 1 < len(route) and elapsed:
        dots(canvas, p, delta, t, 0)
    for i in route[1 : leg + 1]:
        pg.draw.circle(canvas, cream, points[i], 5)
        pg.draw.circle(canvas, green, points[i], 3)
    if state == "Ready" and select_mode:
        for k, i in enumerate(route[1:-1], 1):
            pg.draw.circle(canvas, red, points[i], 11)
            text(k, *points[i], 18, cream, True)
    x, y = round(pos.x), round(pos.y)
    if elapsed and t == 1 and leg + 1 < len(route) and route[leg + 1] != 0:
        gy = y - round(28 * max(0, 1 - (elapsed - duration) / 0.3))
        pg.draw.rect(canvas, red, (x - 9, gy - 8, 18, 16), border_radius=3)
        pg.draw.rect(canvas, gold, (x - 2, gy - 9, 4, 18))
        pg.draw.rect(canvas, gold, (x - 10, gy - 5, 20, 3))
    sx = max(56, min(1144, x))
    sy = max(96, y - 39 + 4 * math.sin(now * 3))
    canvas.blit(sprite, sprite.get_rect(center=(sx, sy)))
    pg.draw.circle(canvas, cream, (x, y), 5)
    pg.draw.circle(canvas, red, (x, y), 3)
    return distance


VISIBLE = 4
SEARCH_BOX = pg.Rect(800, 143, 374, 38)


def matches():
    term = query.strip().casefold()
    names = [(i, rows[i][1].casefold()) for i in countries]
    # Show names beginning with the query before partial matches.
    return [i for i, name in names if name.startswith(term)] + [
        i for i, name in names if term in name and not name.startswith(term)
    ]


def move_results(delta):
    global scroll
    scroll = max(0, min(scroll + delta, len(matches()) - VISIBLE))


def type_name(value):
    global query, scroll
    query = (query + value)[:64]
    scroll = 0


def search_key(event):
    global query, scroll
    if event.key == pg.K_BACKSPACE:
        query = query[:-1]
        scroll = 0
    elif event.key in (pg.K_RETURN, pg.K_KP_ENTER):
        results = matches()
        if scroll < len(results):
            handle(("add", results[scroll]))
    elif event.key in (pg.K_DOWN, pg.K_UP):
        move_results(1 if event.key == pg.K_DOWN else -1)
    elif not (getattr(event, "mod", 0) & (pg.KMOD_CTRL | pg.KMOD_ALT)):
        char = getattr(event, "unicode", "")
        if not char and pg.K_a <= event.key <= pg.K_z:
            char = chr(event.key)
        if not char and event.key == pg.K_SPACE:
            char = " "
        if char and char.isprintable():
            type_name(char)


def menu():
    pg.draw.rect(canvas, navy, (784, 72, 406, 580), border_radius=18)
    button("all", "All countries", 800, 90, 177, 40, green if select_mode else red)
    button("select", "Select countries", 986, 90, 188, 40, red if select_mode else green)
    if not select_mode:
        text("North Pole  /  195 deliveries", 805, 177, 28, gold)
        text("Each stop is the closest unvisited country.", 805, 213, 21)
        for j, i in enumerate(route[:7]):
            text(f"{j:02}    {rows[i][1]}", 812, 262 + j * 38)
    else:
        pg.draw.rect(canvas, cream, SEARCH_BOX, border_radius=9)
        pg.draw.rect(canvas, gold, SEARCH_BOX, 2, border_radius=9)
        buttons.append((SEARCH_BOX, "focus"))
        shown = query
        while fonts[24].size(shown)[0] > 315:
            shown = shown[1:]
        text(shown or "Type a country name", 814, 162, 24, navy if shown else "#537077")
        if pg.time.get_ticks() % 1000 < 600:
            x = 811 + fonts[24].size(shown)[0] + (5 if shown else 0)
            pg.draw.line(canvas, navy, (x, 152), (x, 172), 2)
        if query:
            button("erase", "X", 1138, 149, 29, 26, green, 18)
        results = matches()
        for j, i in enumerate(results[scroll : scroll + VISIBLE]):
            label = ("+  " if i not in chosen else "Selected    ") + rows[i][1]
            button(
                ("add", i),
                label,
                800,
                188 + 39 * j,
                374,
                34,
                green if i not in chosen else "#476674",
                24,
            )
        if not results:
            text("No matching country", 987, 250, 24, cream, True)
        else:
            text(
                f"{scroll+1} - {min(scroll+VISIBLE,len(results))} of {len(results)}",
                805,
                362,
                21,
            )
            if len(results) > VISIBLE:
                button(
                    "prev", "Up", 1010, 348, 75, 28, green if scroll else "#476674", 21
                )
                button(
                    "next",
                    "Down",
                    1092,
                    348,
                    81,
                    28,
                    green if scroll + VISIBLE < len(results) else "#476674",
                    21,
                )
        text(f"Nearest first   /   {len(chosen)} stops", 805, 401, 24, gold)
        button("clear", "Clear", 1107, 388, 65, 26, red, 18)
        stops = route[1:-1]
        if not stops:
            text("Add a country to plan your route", 987, 482, 24, cream, True)
        for j, i in enumerate(stops[route_scroll : route_scroll + 5]):
            k = route_scroll + j
            y = 422 + 33 * j
            text(f"{k+1}.  {rows[i][1]}", 808, y + 14, 21, width=275)
            button(("del", i), "Remove", 1090, y, 83, 28, red, 18)
        text("Scroll each list with the mouse wheel", 807, 594, 18)
    button("done", "Done", 800, 609, 374, 33)


music_status = "Unavailable"


def start_music():
    global music_status
    try:
        pg.mixer.init()
        pg.mixer.music.load(str(ROOT / "music" / "Snowflight.ogg"))
        pg.mixer.music.set_volume(0.48)
        pg.mixer.music.play(-1)
        music_status = "On"
    except (pg.error, OSError) as error:
        music_status = "Unavailable"
        print("Music unavailable", error)


def handle(action):
    global panel, select_mode, query, scroll, route_scroll, state, speed
    global music_status
    if action in ("prev", "next"):
        move_results(1 if action == "next" else -1)
        return
    if action in ("focus", "erase", "select"):
        pg.key.start_text_input()
        if action == "erase":
            query = ""
            scroll = 0
        if action != "select":
            return
    if action == "music":
        if music_status == "On":
            pg.mixer.music.pause()
            music_status = "Off"
        elif music_status == "Off":
            pg.mixer.music.unpause()
            music_status = "On"
        else:
            start_music()
        return
    if action == "menu":
        panel = not panel
        if panel and state == "Flying":
            state = "Paused"
    elif action == "done":
        panel = False
    elif action == "speed":
        speed = (speed + 1) % len(speeds)
    elif action == "reset":
        reset()
    elif action == "run":
        if select_mode and not chosen:
            panel = True
            return
        panel = False
        if state == "Home":
            reset()
        state = "Paused" if state == "Flying" else "Flying"
    else:
        if action in ("select", "all"):
            select_mode = action == "select"
            query = ""
            scroll = 0
        elif action == "clear":
            chosen.clear()
            route_scroll = 0
        else:
            cmd, k = action
            if cmd == "add":
                if k in chosen:
                    return
                chosen.append(k)
                route_scroll = 0
                query = ""
                scroll = 0
            elif cmd == "del" and k in chosen:
                # The visible order differs from the order of clicks.
                chosen.remove(k)
                route_scroll = min(route_scroll, max(0, len(chosen) - 5))
        reset()


def draw(dt, now):
    buttons.clear()
    canvas.fill(navy)
    distance = map_view(dt, now)
    text("SantaMap", 24, 33, 42)
    button("music", "Music  " + music_status, 792, 11, 185, 42, green, 24)
    text("WINTER FLIGHT   /   " + source, 214, 34, 21, gold)
    button(
        "menu", "Countries   " + ("-" if panel else "+"), 993, 11, 185, 42, green, 28
    )
    total = max(0, len(route) - 2)
    next_name = rows[route[min(leg + 1, len(route) - 1)]][1]
    text(state.upper(), 25, 688, 18, gold)
    text(
        (
            "Welcome home!"
            if state == "Home"
            else ("Next   " + next_name if total else "Choose countries")
        ),
        25,
        716,
        28,
        width=385,
    )
    text("DELIVERIES", 440, 688, 18, gold)
    text(f"{min(leg,total)} / {total}", 440, 716, 28)
    text("DISTANCE", 610, 688, 18, gold)
    text(f"{distance:,.1f} km", 610, 716, 28)
    button("speed", f"{speeds[speed]}x", 839, 680, 81, 45)
    button("reset", "Reset", 930, 680, 102, 45)
    button(
        "run",
        {"Flying": "Pause", "Paused": "Resume", "Home": "Replay"}.get(state, "Run"),
        1042,
        680,
        136,
        45,
        red,
        28,
    )
    if panel:
        menu()


def game_loop():
    global query, scroll, route_scroll, panel
    reset()
    pg.key.start_text_input()
    while True:
        dt = min(0.1, clock.tick(60) / 1000)
        draw(dt, pg.time.get_ticks() / 1000)
        w, h = window.get_size()
        scale = min(w / 1200, h / 740)
        size = round(1200 * scale), round(740 * scale)
        ox, oy = (w - size[0]) // 2, (h - size[1]) // 2
        window.fill(navy)
        window.blit(pg.transform.scale(canvas, size), (ox, oy))
        pg.display.flip()
        events = pg.event.get()
        # Use SDL text when supplied, with a physical key fallback.
        has_text = any(e.type == pg.TEXTINPUT and e.text for e in events)
        for event in events:
            if event.type == pg.QUIT:
                return
            if event.type == pg.KEYDOWN:
                if event.key == pg.K_m and not panel:
                    handle("music")
                if event.key == pg.K_ESCAPE:
                    panel = False
                if panel and select_mode:
                    if not has_text or event.key in (
                        pg.K_BACKSPACE,
                        pg.K_RETURN,
                        pg.K_KP_ENTER,
                        pg.K_UP,
                        pg.K_DOWN,
                    ):
                        search_key(event)
                elif event.key == pg.K_SPACE and not panel:
                    handle("run")
            if event.type == pg.TEXTINPUT and panel and select_mode:
                type_name(event.text)
            if event.type == pg.MOUSEWHEEL and panel and select_mode:
                if (pg.mouse.get_pos()[1] - oy) / scale < 390:
                    move_results(-event.y)
                else:
                    route_scroll = max(0, min(route_scroll - event.y, len(chosen) - 5))
            if event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
                point = ((event.pos[0] - ox) / scale, (event.pos[1] - oy) / scale)
                for rect, action in reversed(buttons):
                    if rect.collidepoint(point):
                        handle(action)
                        break


def main():
    try:
        initialize()
        start_music()
        game_loop()
    finally:
        pg.quit()
