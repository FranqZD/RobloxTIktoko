"""Mundos: la ambientación de cada video (cielo, niebla, luz, color, partículas). fabrica.py escoge uno por video.

Cada mundo cambia el "look" que el motor ya acepta en cada escena, y lo que se agrega al terminar (viñeta, grano...).
`va_con`: familias de lugares con las que combina mejor. `tono`: en qué tipo de historia se usa.
"""
import copy
import os
import shutil
import subprocess
import wave

import cv2
import numpy as np

INTERIORES = {"bedroom", "dining_room", "school_hall", "school_hall_night", "cafeteria", "doctor_office", "map_room"}


def _mundo(tono, frase, cielo, nubes, niebla, luna, sombra, dentro, particulas=None, va_con=(), exposicion=0.0, sat=0.9,
           contraste=0.06, vineta=0.6, grano=0.022, parpadeo=0.0, lejos=(12.0, 45.0, 0.95), brillo=0.6):
    """luna = (color, fuerza, altura, dirección); sombra = (color, fuerza); dentro = (color, fuerza, focos)."""
    base = dict(name="mundo", exposure=exposicion, sat=sat, contrast=contraste, bloom=brillo, bloom_threshold=0.8,
                bloom_size=0.65)
    fuera = dict(base, night=False, sky=cielo, clouds=nubes,
                 haze=dict(color=niebla, start=lejos[0], scale=lejos[1], max=lejos[2]),
                 sun=dict(color=luna[0], energy=luna[1], elev=luna[2], az=luna[3], angle=1.5),
                 ambient=dict(color=sombra[0], strength=sombra[1]), lights=0.3)
    adentro = dict(base, night=True, lights=dentro[2], ambient=dict(color=dentro[0], strength=dentro[1]))
    return dict(tono=tono, frase=frase, fuera=fuera, dentro=adentro, particulas=particulas, va_con=va_con,
                vineta=vineta, grano=grano, parpadeo=parpadeo)


MUNDOS = {
    "niebla_verde": _mundo("terror", "una niebla verde enfermiza que se traga las casas",
        [(0.0, "#3d5a3c"), (0.1, "#25402c"), (0.4, "#0f2018"), (1.0, "#050b08")], [(0.5, "#1c2f22"), (0.75, "#4c6b48")],
        "#2f4a34", ("#b9e8a8", 1.5, 38, 35), ("#4a7a5a", 0.32), ("#4f8a68", 0.34, 0.12), "polvo", ("calle", "casa")),
    "luna_roja": _mundo("terror", "una luna roja que tiñe todo y sombras larguísimas",
        [(0.0, "#8a1a12"), (0.08, "#4d0d10"), (0.35, "#1d060c"), (1.0, "#070205")], [(0.5, "#2a080c"), (0.75, "#8a2018")],
        "#3a0a0c", ("#ff6a4a", 2.3, 16, -55), ("#5a2838", 0.34), ("#8a3030", 0.36, 0.1), "ceniza", ("laberinto", "parque")),
    "ventisca": _mundo("terror", "una ventisca helada que borra todo a pocos pasos",
        [(0.0, "#8fa6b8"), (0.2, "#5f7688"), (0.6, "#2f4252"), (1.0, "#18242f")], [(0.5, "#54687a"), (0.75, "#a9bac6")],
        "#7c92a3", ("#d8ecff", 1.5, 50, 25), ("#7f9cb8", 0.45), ("#5a7c9c", 0.38, 0.15), "nieve", ("nieve",), sat=0.7,
        lejos=(9.0, 30.0, 0.97)),
    "velas": _mundo("terror", "un pueblo antiguo, casi sin color, alumbrado como con velas",
        [(0.0, "#5a3d1e"), (0.12, "#33210f"), (0.45, "#150d07"), (1.0, "#050302")], [(0.5, "#20150b"), (0.75, "#5c4224")],
        "#2a1b0d", ("#ffc27a", 1.7, 20, 60), ("#5c4630", 0.28), ("#a8703c", 0.34, 0.1), "polvo", ("mapas", "casa"), sat=0.62,
        parpadeo=0.10),
    "eclipse": _mundo("terror", "un eclipse que dejó el mundo casi en blanco y negro, con un borde violeta",
        [(0.0, "#b9a6d8"), (0.04, "#5c4a80"), (0.2, "#1b1428"), (1.0, "#030206")], [(0.5, "#15101f"), (0.75, "#4a3d66")],
        "#1a1426", ("#e6dcff", 1.9, 12, 150), ("#5a5070", 0.40), ("#5d5478", 0.36, 0.1), "ceniza", ("escuela", "parque"),
        sat=0.35, contraste=0.1),
    "hora_muerta": _mundo("terror", "la hora en que no hay luna: todo negro azulado y la luz falla",
        [(0.0, "#1d3a40"), (0.1, "#0e2127"), (0.5, "#060f13"), (1.0, "#020406")], [(0.5, "#0a161a"), (0.75, "#1f3a40")],
        "#0c1c21", ("#9ad8dc", 1.9, 34, 20), ("#3d6c74", 0.45), ("#4a828a", 0.42, 0.1), "lluvia", ("escuela", "doctor", "calle"),
        sat=0.75, parpadeo=0.28),
    "dia_normal": dict(tono="comedia", frase="un día soleado y colorido", fuera=None, dentro=None, particulas=None, va_con=(),
                       vineta=0, grano=0, parpadeo=0),
    "atardecer": _mundo("comedia", "un atardecer rosa y naranja interminable",
        [(0.0, "#ffcf8a"), (0.05, "#ff9a62"), (0.2, "#e2607a"), (0.55, "#6a4aa8"), (1.0, "#2d2a6e")],
        [(0.5, "#d9879a"), (0.75, "#ffd2a8")], "#f2a37a", ("#ffb070", 3.2, 16, -60), ("#b48ad8", 0.55), ("#f6d8d0", 0.6, 1.0),
        None, ("calle", "parque", "laberinto"), sat=1.12, vineta=0.15, grano=0, lejos=(50.0, 140.0, 0.7), brillo=0.4),
    "dulce": _mundo("comedia", "un mundo color pastel, como de caramelo",
        [(0.0, "#ffe3f1"), (0.1, "#ffc2e2"), (0.4, "#b9b4ff"), (1.0, "#86c8ff")], [(0.5, "#ffd6ec"), (0.75, "#ffffff")],
        "#ffd9ee", ("#fff0e0", 2.7, 50, -35), ("#d8b4f0", 0.75), ("#ffe4f2", 0.65, 1.0), None, ("escuela", "nieve", "casa"),
        sat=1.1, vineta=0, grano=0, lejos=(45.0, 130.0, 0.75), brillo=0.4),
    "lluvioso": _mundo("comedia", "un día gris de lluvia que no para",
        [(0.0, "#c3ced6"), (0.2, "#9fb0bd"), (1.0, "#6c8296")], [(0.5, "#8fa0ad"), (0.75, "#d0d9df")],
        "#b4c2cc", ("#eef4ff", 1.7, 60, 20), ("#a9bccc", 0.75), ("#d8e4ee", 0.5, 0.8), "lluvia", ("doctor", "mapas", "calle"),
        sat=0.95, vineta=0.2, grano=0, lejos=(30.0, 110.0, 0.8), brillo=0.3),
}
# en comedia adentro queda con luz normal, no de noche
for _m in MUNDOS.values():
    if _m["tono"] == "comedia" and _m["dentro"]:
        _m["dentro"]["night"] = False


def look(mundo, escenario):
    """Ajustes del motor para ese escenario, o None si el mundo es el normal."""
    m = MUNDOS[mundo]
    base = m["dentro"] if escenario in INTERIORES else m["fuera"]
    if not base:
        return None
    k = copy.deepcopy(base)
    if m["tono"] == "terror":
        if escenario in ("maze_hall", "maze_deadend"):     # muros de 36 studs: tapan la luna
            k["sun"]["elev"] = 68
            k["sun"]["energy"] *= 1.3
            k["ambient"]["strength"] = min(1.1, k["ambient"]["strength"] * 2.6)
        if escenario.startswith("school_hall") or escenario == "cafeteria":   # sin focos: que las caras se lean en un celular
            k["exposure"] += 0.1
            k["ambient"]["strength"] *= 0.95
        if escenario == "bedroom":                         # su lámpara es muy fuerte para un cuarto a oscuras
            k["exposure"] -= 0.9
            k["ambient"]["strength"] *= 1.8
    return k


# ------------------------------------------------------------------ acabado: partículas, viñeta, grano, sustos y sonido

def sonido_susto(sr):
    """Golpe disonante de cuerdas + caída grave, 1.1 s."""
    n = int(1.1 * sr)
    t = np.arange(n) / sr
    a = np.zeros(n)
    for hz in (587, 622, 659, 932, 988, 1397, 1480):
        a += np.sign(np.sin(2 * np.pi * hz * t * (1 + 0.012 * np.sin(2 * np.pi * 7 * t)))) * 0.06
    a = np.convolve(a, np.hanning(9) / np.hanning(9).sum(), "same") * np.exp(-t * 5.5)
    a += 0.75 * np.sin(2 * np.pi * (34 * t + 46 * (1 - np.exp(-t * 7)) / 7)) * np.exp(-t * 3.2)
    return (a * np.minimum(1, t * 400)).astype(np.float32)


def sonido_remate(sr):
    """Golpe muy grave con eco, para la entrada del final."""
    t = np.arange(int(2.0 * sr)) / sr
    a = np.sin(2 * np.pi * (31 * t + 30 * (1 - np.exp(-t * 9)) / 9)) * np.exp(-t * 2.4)
    return (a * np.minimum(1, t * 200) * 0.8).astype(np.float32)


def acabado(origen, destino, mundo, sustos=(), remate=None, tramos=(), semilla=3):
    """Aplica el acabado del mundo. sustos: segundos; remate: segundo del final; tramos: [(desde, hasta, escenario)].
    Sin estrobos: los parpadeos son suaves y espaciados."""
    m = MUNDOS[mundo]
    if not (m["particulas"] or m["vineta"] or m["grano"] or m["parpadeo"] or len(sustos)):
        shutil.copyfile(origen, destino)
        return
    cap = cv2.VideoCapture(origen)
    W, H = int(cap.get(3)), int(cap.get(4))
    fps, total = cap.get(5) or 24.0, int(cap.get(7))
    rng = np.random.default_rng(semilla)
    sr = 48000
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", origen, "-f", "f32le", "-ar", str(sr), "-ac", "2", "-"],
                       capture_output=True, check=True)
    au = np.frombuffer(r.stdout, np.float32).reshape(-1, 2).copy()
    for t0, onda, g in [(x, sonido_susto(sr), 0.42) for x in sustos] + ([(remate, sonido_remate(sr), 0.55)] if
                                                                       remate and m["tono"] == "terror" else []):
        i = int(t0 * sr)
        n = max(0, min(len(onda), len(au) - i))
        au[i:i + n] += onda[:n, None] * g
    fuerte = np.abs(au) > 0.8                              # límite suave, sin tronar
    au[fuerte] = np.sign(au[fuerte]) * (0.8 + 0.18 * np.tanh((np.abs(au[fuerte]) - 0.8) / 0.18))
    tmp = destino + ".wav"
    with wave.open(tmp, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((au * 32767).astype(np.int16).tobytes())
    sal = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "%dx%d" % (W, H),
                            "-r", "%g" % fps, "-i", "-", "-i", tmp, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "21",
                            "-maxrate", "14M", "-bufsize", "28M", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest",
                            "-f", "mp4", destino], stdin=subprocess.PIPE)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    rad = np.sqrt(((xx - W / 2) / (W * 0.72)) ** 2 + ((yy - H * 0.5) / (H * 0.62)) ** 2)
    vin = (1 - m["vineta"] * np.clip(rad - 0.45, 0, 1) ** 1.5)[..., None].astype(np.float32)
    granos = [cv2.resize(rng.normal(size=(H // 2, W // 2)).astype(np.float32), (W, H))[..., None] * m["grano"]
              for _ in range(6)] if m["grano"] else []
    luz = np.ones(total + 2, np.float32)                   # bajones de luz de 0.25-0.6 s, separados por más de 1.5 s
    t = 1.5
    while m["parpadeo"] and t < total / fps:
        a, b = int(t * fps), int((t + rng.uniform(0.25, 0.6)) * fps)
        luz[a:b] -= m["parpadeo"] * rng.uniform(0.5, 1.0)
        t += rng.uniform(1.8, 4.5)
    luz = np.convolve(luz, np.ones(3) / 3, "same")
    luz[[0, -1]] = 1
    clase = m["particulas"]
    N = dict(nieve=230, ceniza=90, polvo=70, lluvia=170).get(clase, 0)
    px, py, pz = rng.uniform(0, 1, N), rng.uniform(0, 1, N), rng.uniform(0.25, 1, N)
    fase = rng.uniform(0, 6.28, N)
    vx, vy = dict(nieve=(-0.22, 0.34), ceniza=(0.04, 0.07), polvo=(0.01, -0.015), lluvia=(-0.06, 1.5)).get(clase, (0, 0))
    tinte = dict(nieve=(1, .97, .93), ceniza=(.45, .55, .9), polvo=(.6, .8, .9), lluvia=(.75, .68, .6)).get(clase)
    k = 0
    while True:
        ok, im = cap.read()
        if not ok:
            break
        s = k / fps
        f = im.astype(np.float32) / 255
        dentro = any(a <= s < b and e in INTERIORES for a, b, e in tramos)
        if N and not (dentro and clase in ("nieve", "lluvia")):
            capa = np.zeros((H // 2, W // 2), np.float32)
            X = ((px + vx * pz * s + 0.012 * np.sin(s * 1.3 + fase)) % 1.06 - 0.03) * W / 2
            Y = ((py + vy * pz * s) % 1.06 - 0.03) * H / 2
            esc = W / 1080
            for x, y, z in zip(X, Y, pz):
                if clase == "lluvia":
                    cv2.line(capa, (int(x), int(y)), (int(x + 2 * esc), int(y - 34 * z * esc)), float(0.3 * z), 1, cv2.LINE_AA)
                else:
                    tam = dict(nieve=5.0, ceniza=3.0, polvo=2.2)[clase] * z * esc
                    cv2.circle(capa, (int(x), int(y)), max(1, int(round(tam))), float((0.85 if clase == "nieve" else 0.55) * z),
                               -1, cv2.LINE_AA)
            capa = cv2.resize(cv2.GaussianBlur(capa, (0, 0), max(0.6, 1.1 * esc)), (W, H))[..., None]
            f = f + (np.array(tinte, np.float32) - f) * np.clip(capa, 0, 0.9)
        if m["vineta"]:
            f *= vin
        f *= luz[min(k, total)]
        for t0 in sustos:                                  # sacudida + acercamiento de golpe, 0.5 s
            u = (s - t0) / 0.5
            if 0 <= u < 1:
                g = (1 - u) ** 2
                z = 1 + 0.13 * g
                M = cv2.getRotationMatrix2D((W / 2, H * 0.45), 1.6 * g * np.sin(s * 70), z)
                M[:, 2] += (0.016 * W * g * np.sin(s * 95), 0.012 * W * g * np.cos(s * 83))
                f = cv2.warpAffine(f, M, (W, H), borderMode=cv2.BORDER_REFLECT)
        if granos:
            f = f + np.roll(granos[k % 6], (k * 37 % H, k * 53 % W), (0, 1))
        sal.stdin.write((np.clip(f, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
        k += 1
    cap.release()
    sal.stdin.close()
    mal = sal.wait()
    os.remove(tmp)
    if mal or k < total - 2:
        raise RuntimeError("no se pudo aplicar el acabado del mundo")
