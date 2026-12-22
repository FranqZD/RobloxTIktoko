"""Fábrica de videos "En este pueblo..." en español mexicano.

    .venv/bin/python fabrica.py lote 5 [--tema "..."] [--tono terror] [--formato duelo] [--mundo luna_roja]   hace 5 borradores gratis (voz Jorge) + videos/REVISAR.md
    .venv/bin/python fabrica.py rehacer <video> [--nota "..."] rehace un borrador (si editaste guion.txt, usa tu texto)
    .venv/bin/python fabrica.py miniatura <video> [--nota ".."] hace otra miniatura (sale sola con cada borrador)
    .venv/bin/python fabrica.py costo <video>                  cuántos créditos costaría el final (no gasta nada)
    .venv/bin/python fabrica.py approve <video>                dice el costo, pide tu "si" y hace final.mp4 (ElevenLabs)
    .venv/bin/python fabrica.py revisar                        vuelve a escribir videos/REVISAR.md

Todo queda en videos/<video>/. Nada se sube a ningún lado. El motor (make_video.py) no se modifica.
"""
import argparse
import asyncio
import contextlib
import difflib
import glob
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.request
import wave

ROOT = os.path.dirname(os.path.abspath(__file__))
CLIPS = os.path.join(ROOT, "bounce", "clips")
VIDEOS = os.path.join(ROOT, "videos")
sys.path[:0] = [ROOT, os.path.join(ROOT, "audio_tools"), os.path.join(ROOT, "bounce", "tools"),
                os.path.join(ROOT, "bounce", "core"), os.path.join(ROOT, "bounce", "moves")]

VOZ_BORRADOR = "es-MX-JorgeNeural"
RITMO_BORRADOR = "+8%"
MODELO_ELEVEN = "eleven_multilingual_v2"
AJUSTES_ELEVEN = dict(stability=0.45, similarity_boost=0.8)
WHISPER = "small"
MIN_SEG = 61.0                 # ningún video dura menos (el pedido: más de 60 s)
MIN_BORRADOR = 64.0            # margen, porque la voz final puede hablar más rápido
PAUSA_MAX = 0.22               # la misma que usa el motor
PAUSA_ANTES, PAUSA_DESPUES = 0.35, 0.85       # alrededor de "excepto yo"
RONDAS_GUION, RONDAS_PLAN = 4, 3
SR = 48000
API = "https://api.elevenlabs.io/v1/"


class Falla(Exception):
    """Un problema que se le explica a la persona en una frase."""


# ------------------------------------------------------------------ utilidades

def leer(p):
    with open(p, encoding="utf8") as f:
        return f.read()


def escribir(p, texto):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w", encoding="utf8") as f:
        f.write(texto)
    os.replace(p + ".tmp", p)


def guardar_json(p, d):
    escribir(p, json.dumps(d, ensure_ascii=False, indent=1))


def huella(*partes):
    return hashlib.sha256("\0".join(partes).encode()).hexdigest()[:16]


def clip(v):
    return os.path.join(CLIPS, v)


def carpeta(v):
    return os.path.join(VIDEOS, v)


def estado(v):
    p = os.path.join(clip(v), "fabrica.json")
    if not re.fullmatch(r"[a-z0-9_]+", v) or not os.path.exists(p):
        raise Falla("no encuentro el video %r. Los que hay: %s" % (v, ", ".join(todos()) or "ninguno"))
    return json.loads(leer(p))


def guardar(v, e):
    guardar_json(os.path.join(clip(v), "fabrica.json"), e)


def estado_suave(v):
    """El estado de fabrica si el video se hizo con fabrica; si se hizo a mano con make_video.py, lo mínimo que se
    sabe de él (título de videos/<v>/descripcion.txt o guion.txt, tono comedia)."""
    if os.path.exists(os.path.join(clip(v), "fabrica.json")):
        return estado(v)
    titulo = v.replace("_", " ")
    for f in ("descripcion.txt", "guion.txt"):
        q = os.path.join(carpeta(v), f)
        if os.path.exists(q):
            primera = next((x.strip() for x in leer(q).splitlines() if x.strip()), "")
            if primera:
                titulo = primera
                break
    e = {"titulo": titulo, "tono": "comedia"}
    q = os.path.join(clip(v), "miniatura.json")
    if os.path.exists(q):
        e["miniatura"] = json.loads(leer(q))
    return e


def todos():
    return sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(CLIPS, "*", "fabrica.json")))


def entorno():
    """Entorno para los programas hijos: sin claves."""
    e = {k: x for k, x in os.environ.items() if not re.search(r"ELEVENLABS|ROBLOX", k)}
    return dict(e, PYTHONUTF8="1")


def motor(*args):
    return subprocess.run([sys.executable, "make_video.py", *args], cwd=ROOT, env=entorno(), text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def duracion(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                       capture_output=True, text=True)
    try:
        return float(r.stdout)
    except ValueError:
        return 0.0


# ------------------------------------------------------------------ claude -p

def claude(prompt, herramientas, permitir=(), esquema=None, minutos=30):
    """Claude sin supervisión. dontAsk: lo que no esté en `permitir` se niega solo. No carga los permisos personales
    del usuario (--setting-sources project) ni conectores (--strict-mcp-config)."""
    permisos = {"permissions": {"allow": list(permitir), "deny": [
        "Read(/%s)" % os.path.join(ROOT, "keys.env"), "Edit(/%s)" % os.path.join(ROOT, "keys.env")]}}
    cmd = ["claude", "-p", "--output-format", "json", "--permission-mode", "dontAsk", "--setting-sources", "project",
           "--strict-mcp-config", "--tools", herramientas, "--settings", json.dumps(permisos)]
    if esquema:
        cmd += ["--json-schema", json.dumps(esquema)]
    try:
        r = subprocess.run(cmd, input=prompt, cwd=ROOT, env=entorno(), text=True, capture_output=True,
                           timeout=minutos * 60)
    except subprocess.TimeoutExpired:
        raise Falla("Claude tardó más de %d minutos" % minutos)
    try:
        d = json.loads(r.stdout)
    except ValueError:
        raise Falla("Claude no respondió bien: " + (r.stderr or r.stdout)[-300:])
    if d.get("is_error"):
        raise Falla("Claude no pudo: " + str(d.get("result"))[:300])
    for n in d.get("permission_denials") or []:
        print("    (permiso negado a Claude: %s %s)" % (n.get("tool_name"), str(n.get("tool_input"))[:120]))
    return d


# ------------------------------------------------------------------ 1. guion

TONOS = {
    "comedia": dict(
        guion="""Escribe el guion de un video vertical de comedia absurda estilo "En este pueblo..." con muñecos tipo Roblox.""",
        extra="", plan=""),
    "terror": dict(
        guion="""Escribe el guion de un video vertical de TERROR estilo "En este pueblo..." con muñecos tipo Roblox: una leyenda
contada en voz baja, que dé escalofríos de verdad. Nada de chistes: donde abajo dice "chiste" o "comedia", pon un
detalle inquietante.""",
        extra="""
Tono de terror, apto para todo público (miedo por suspenso; sin sangre, heridas, muertes ni armas):
- La regla es una prohibición extraña y concreta, y romperla tiene una consecuencia que se ve. Empieza con la regla y su amenaza.
- El miedo manda en cada frase. Si una frase no inquieta, avisa de un peligro o empeora algo, quítala. Cero chistes, cero
  ternura, cero finales felices.
- El mundo de este video es: %(mundo)s. Úsalo en la historia: lo que esconde, cómo se oye, por qué llegó. Que no pudiera
  pasar en otro ambiente.
- Escalera del miedo: algo no cuadra; se confirma; ya no hay salida; y lo peor estaba más cerca de lo que creíamos.
- Usa miedos que todos entienden: alguien que conoces pero no es él, contar y que sobre uno, una voz que imita a otra,
  que te miren todos a la vez, algo detrás de quien narra. Detalles concretos: cuántos, dónde, qué mano, qué ruido.
- Frases cortas, en presente o pasado cercano. Muestra lo raro sin explicarlo ni nombrar al monstruo.
- Incluye dos o tres sustos: una frase tranquila y enseguida la imagen que la rompe.
- La frase de pausa da un alivio falso y el remate lo voltea: un giro escalofriante que toca a quien narra o a quien ve
  el video. Corto, sin explicarlo. Debe dar ganas de verlo otra vez.
""",
        plan="""
Este video es de TERROR:
- No pongas "look": la luz, el cielo y la niebla los pone el programa. El mundo será: %(mundo)s. Aprovéchalo: siluetas a
  lo lejos, algo que sale de la niebla, gente quieta al fondo que no estaba en la toma anterior.
- SUSTOS: marca de 2 a 4 escenas con "susto": "wN" (la palabra donde golpea). Ahí el programa pone silencio, un golpe de
  sonido y una sacudida. Justo en esa palabra cambia la toma: de plano abierto y quieto a una cara o criatura que llena
  el cuadro. Separados por 10 segundos o más; nunca en la frase de pausa. No pongas "susto" en otras escenas.
- Dale identidad a cada lugar: objetos fuera de sitio (muebles tirados, una silla sola, huellas, letreros con
  advertencias cortas), distintos en cada escena. Que no se vea vacío ni genérico.
- Caras: blank, evil, terror, shock, worried, cry. Los que dan miedo, inmóviles, con cara blank o evil, viendo a cámara.
- Sin extras ("life": [0, 0]) salvo multitudes inquietantes. Nada de "sparkle", "ding" ni "boing". Sonidos útiles en "sfx": wood_knock, door_open, door_close, metal_heavy, ui_glitch, rise, thud.
- La criatura es "gatekeeper" ("gatekeeper:red", "gatekeeper:reach:red") en "turkeys"; lee en STORY_PIPELINE la sección
  del Gatekeeper (escala, encuadre). Muéstrala poco al inicio: lejos o detrás de alguien. Completa, solo hacia el final.
- Planos bajos, cercanos y quietos para el suspenso; movimiento brusco solo en los sustos. El gancho sí se mueve.
"""),
}
# Cómo se cuenta la historia. El programa elige el menos usado, para que dos videos seguidos no se parezcan.
FORMATOS = {
    "clasico": """Tres casos que ESCALAN (de algo chiquito a algo enorme), cada uno con personaje y detalle propio. Luego una
frase que dice que le pasa a todos, la frase "Excepto yo." y un remate seco que explica por qué yo no.
La frase de pausa es exactamente "Excepto yo.\"""",
    "una_historia": """UNA sola historia continua, con un protagonista y un problema que empeora sin parar, en tiempo casi real.
Nada de lista de ejemplos: cada frase es consecuencia de la anterior. Quiere algo concreto, lo intenta, la regla se lo
complica dos veces y al final resuelve (o no) de una forma que no se veía venir.""",
    "dias": """Como diario: lunes, martes, miércoles... Cada día el narrador intenta vencer o aprovechar la regla con un plan
distinto, y cada día sale peor o más raro. El último día cambia todo.""",
    "duelo": """Dos rivales compiten usando la regla: quién aguanta más, quién hace la trampa más lista. Se turnan, cada jugada
supera a la anterior, y gana quien menos parecía, por un detalle que ya estaba plantado al principio.""",
    "misterio": """Algo raro pasa en el pueblo y nadie lo explica. El narrador investiga: pista uno, pista dos, una pista falsa.
La regla NO se dice al principio completa; se descubre al 75 % del video y cambia el sentido de lo que ya vimos.""",
    "reglamento": """Una lista numerada de reglas cortas del pueblo, contadas como a un recién llegado: regla uno, regla dos...
Cada una más rara que la anterior y con su imagen rápida. Las últimas se conectan entre sí y revelan qué está pasando
de verdad. Es el formato más rápido: frases muy cortas.""",
    "recien_llegado": """Alguien nuevo llega al pueblo y rompe la regla sin saberlo. Lo seguimos en su primer día: todos reaccionan
raro y nadie le dice por qué. El narrador es quien lo observa, y al final sabemos qué papel tenía.""",
    "al_reves": """Empieza por el desastre final en plena acción, luego "todo empezó por..." y regresa paso a paso mostrando cómo
una cosa mínima causó una cadena absurda. Al final volvemos a la primera escena, ahora entendiéndola distinta.""",
    "villano": """Quien narra es el que causó todo, y lo cuenta muy tranquilo, como si tuviera la razón. Va confesando poco a
poco; cada confesión es peor. Termina con él saliéndose con la suya o cayendo en su propia regla.""",
}
# nombre: (familia, escenarios del motor). Nunca dos de la misma familia en un video.
LUGARES = {
    "una recámara": ("casa", ["bedroom"]), "un comedor familiar": ("casa", ["dining_room"]),
    "una calle de casas con cocheras": ("calle", ["driveway"]), "la calle frente a la escuela": ("escuela", ["school_front"]),
    "el pasillo de la escuela": ("escuela", ["school_hall", "school_hall_night"]), "la cafetería": ("escuela", ["cafeteria"]),
    "el parque": ("parque", ["park"]), "los juegos infantiles con arenero": ("parque", ["playground"]),
    "el consultorio del doctor": ("doctor", ["doctor_office"]),
    "un laberinto de piedra gigante junto al pueblo": ("laberinto", ["maze_gate", "maze_hall", "maze_deadend", "maze_exit",
                                                                   "maze_aerial"]),
    "un cuarto lleno de mapas": ("mapas", ["map_room"]), "un taller en la nieve": ("nieve", ["north_pole"]),
}


# Lo que le pasa a la gente en la historia. También rota: si no, Claude siempre escoge el mismo chiste.
EFECTOS = {
    "volar": "salir volando o quedarse flotando", "hundirse": "hundirse en el piso y desaparecer",
    "pavo": "convertirse en pavo", "insecto": "convertirse poco a poco en insecto: manchas, antenas y alas",
    "inflarse": "inflarse y pesar tanto que el piso se hunde", "seguidores": "que una multitud te siga a todos lados y te copie",
    "caerse": "caerse al piso de golpe, todos en cadena", "dormirse": "quedarse dormido al instante donde estés",
    "del_cielo": "que caigan del cielo personas u objetos", "gigante": "que algo enorme te persiga (si el tema nombra a un monstruo o personaje, es ese)",
    "estatua": "quedarse inmóvil en la misma pose", "repetidos": "que aparezcan copias idénticas de la persona",
}


def elegir_mundo(existentes, tono, lugares):
    """El mundo menos usado; entre los empatados, el que mejor combina con los lugares."""
    import mundos
    fam = {LUGARES[n][0] for n in lugares}
    ops = [m for m, d in mundos.MUNDOS.items() if d["tono"] == tono]
    usos = {m: sum(0.75 ** k for k, e in enumerate(reversed(existentes)) if e.get("mundo") == m) for m in ops}
    return min(ops, key=lambda m: (usos[m], -len(fam & set(mundos.MUNDOS[m]["va_con"])), random.random()))


def elegir_efecto(existentes):
    usos = {f: sum(0.75 ** k for k, e in enumerate(reversed(existentes)) if e.get("efecto") == f) for f in EFECTOS}
    return min(usos, key=lambda f: (usos[f], random.random()))


def elegir(existentes, formato=None):
    """Formato y lugares menos usados (lo reciente pesa más). `existentes`: estados del más viejo al más nuevo."""
    peso = lambda pruebas: sum(0.75 ** k for k, si in enumerate(reversed(pruebas)) if si)
    if not formato:
        usos = {f: peso([e.get("formato", "clasico") == f for e in existentes]) for f in FORMATOS}
        formato = min(usos, key=lambda f: (usos[f], random.random()))
    usos = {n: peso([bool(set(sets) & set(e.get("sets", []))) for e in existentes]) for n, (_, sets) in LUGARES.items()}
    cuantos = {"una_historia": 2, "duelo": 2, "recien_llegado": 3, "villano": 2}.get(formato, 3)
    elegidos, familias = [], set()
    for n in sorted(usos, key=lambda n: (usos[n], random.random())):
        if LUGARES[n][0] not in familias and len(elegidos) < cuantos:
            elegidos.append(n)
            familias.add(LUGARES[n][0])
    return formato, elegidos


CAMPOS = ["slug", "titulo", "regla", "guion", "pausa", "descripcion"]
ESQUEMA = {"type": "object", "additionalProperties": False, "required": CAMPOS + ["hashtags"],
           "properties": dict({k: {"type": "string"} for k in CAMPOS},
                              hashtags={"type": "array", "items": {"type": "string"}})}


def vocabulario(nombres):
    import propinfo
    import setinfo
    lugares = "\n".join("- %s: %s" % (n, "; ".join(setinfo.SETS[x]["use"] for x in LUGARES[n][1])) for n in nombres)
    return ("Cómo son esos lugares:\n%s\n\nOBJETOS que existen: %s\n\nACCIONES: caminar, correr, caerse, "
            "deslizarse, saltar, posar, voltear, asentir, saludar, señalar, "
            "sentarse, acostarse, dormir, comer, andar en bici, dar algo, sostener algo, abrazar, chocar los cinco, "
            "cargar a alguien, tomar foto o selfie, "
            "multitudes que siguen a alguien, aparecen o se van. Caras: susto, risa, llanto, enojo, amor, mareo, pena."
            % (lugares, ", ".join(sorted(propinfo.PROPS))))


def limpiar(t):
    for a, b in (("…", "..."), ("“", ""), ("”", ""), ("«", ""), ("»", ""), ('"', ""), ("’", "'"), ("—", ", "),
                 ("–", ", "), ("*", "")):
        t = t.replace(a, b)
    t = re.sub(r"\s+([,.!?;:])", r"\1", t)
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", t)).strip()


def sin_acentos(w):
    w = unicodedata.normalize("NFD", w.lower())
    return re.sub(r"[^a-z0-9]", "", w)


def lugar_pausa(toks, frase):
    """(inicio, fin) de la frase de pausa dentro del guion; None si no está exactamente una vez."""
    n, f = [sin_acentos(t) for t in toks], [sin_acentos(t) for t in (frase or "").split()]
    hay = [i for i in range(len(n) - len(f) + 1) if f and n[i:i + len(f)] == f]
    return (hay[0], hay[0] + len(f)) if len(hay) == 1 else None


def errores_guion(texto, pausa, formato="clasico"):
    toks, e = texto.split(), []
    if not re.search(r"\bpueblo\b", " ".join(toks[:25]).lower()):
        e.append("el pueblo debe mencionarse en las primeras 25 palabras")
    lugar = lugar_pausa(toks, pausa)
    if lugar is None:
        e.append("la frase de pausa (%r) debe aparecer exactamente una vez en el guion" % pausa)
    else:
        a, b = lugar
        if toks[b - 1][-1] not in ".!?" or (a and toks[a - 1][-1] not in ".!?"):
            e.append("la frase de pausa debe ser una oración completa, con su punto")
        if not 3 <= len(toks) - b <= 40:
            e.append("después de la pausa deben quedar de 3 a 40 palabras (hay %d)" % (len(toks) - b))
        if b - a > 10:
            e.append("la frase de pausa debe tener máximo 10 palabras")
    tiene = lugar_pausa(toks, "excepto yo") is not None or "excepto yo" in texto.lower()
    if formato == "clasico" and sin_acentos(pausa) != "exceptoyo":
        e.append('en este formato la frase de pausa es "Excepto yo."')
    if formato != "clasico" and tiene:
        e.append('no uses "excepto yo" en este formato')
    if re.search(r"\d", texto):
        e.append("escribe los números con letra")
    if any(not re.search(r"\w", t) for t in toks):
        e.append("hay signos sueltos separados por espacios")
    return e


def escribir_guion(tema, tono, formato, lugares, efecto, mundo, existentes, anterior=None, queja=None, palabras=(215, 240)):
    import mundos
    p = TONOS[tono]["guion"] + """

Español mexicano natural, como lo contaría un chavo de México en voz alta: tú/ustedes, palabras cotidianas, sin
groserías, sin sonar a traducción. Apto para niños: nada de sangre, armas ni tragedias reales. Historia original, sin
marcas ni personas reales. El narrador habla en primera persona.

FORMATO de este video (síguelo de verdad; cambia el orden, el ritmo y la forma de contar):
%s

LUGARES de este video: %s. Ocurre solo ahí, y la trama nace de esos lugares. No menciones otros.

LO QUE PASA cuando actúa la regla: %s. Es el único efecto mágico del video; no uses ningún otro (ni pavos, ni vuelos, ni
transformaciones distintas). Inventa una causa cotidiana y original para él.

Siempre:
- La primera frase engancha sola en máximo 14 palabras: una regla absurda del pueblo, una amenaza, o algo rarísimo que ya
  está pasando. Menciona el pueblo en las primeras 25 palabras. No abras igual que los videos anteriores.
- Algo cambia cada 8 a 10 segundos. Sube de intensidad. Planta al inicio el detalle que explica el final.
- pausa: copia aquí, idéntica, la oración corta (1 a 10 palabras) justo antes del final, tras la que habrá un segundo de
  silencio. Aparece una sola vez en el guion. Después solo va el remate: 1 a 3 frases (5 a 30 palabras), inesperado y lógico.
- Sin moraleja. Nombres y oficios distintos a los de videos anteriores.

Total: entre %d y %d palabras; cuéntalas. Frases de 4 a 12 palabras. Números con letra. Sin guiones largos, comillas,
emojis ni puntos suspensivos. Cada frase debe poder actuarse con lo que sigue; si el motor no lo tiene, no lo
menciones. La consecuencia de la regla debe verse en el cuerpo o en el lugar y usar las acciones de la lista.

%s

Campos: guion (todo el texto que se lee, en un solo párrafo), pausa, slug (minúsculas, sin acentos, guion_bajo, 2 a 4 palabras), titulo (máximo 60 caracteres), regla (una
frase), descripcion (1 o 2 frases para TikTok que den curiosidad sin contar el final), hashtags (5 a 8, con #).
""" % (FORMATOS[formato], "; ".join(lugares), EFECTOS[efecto], palabras[0], palabras[1], vocabulario(lugares))
    p += TONOS[tono]["extra"].replace("%(mundo)s", mundos.MUNDOS[mundo]["frase"])
    if tono != "terror":
        p += "\nAmbiente del video: %s.\n" % mundos.MUNDOS[mundo]["frase"]
    notas = os.path.join(ROOT, "my-notes", "what-works.md")
    if os.path.exists(notas):
        p += "\nNotas de la persona sobre lo que le ha funcionado:\n" + leer(notas)[:3000]
    if tema:
        p += "\nTema pedido: " + tema
    if existentes:
        p += ("\nVideos anteriores. No repitas su regla, sus personajes, su tipo de consecuencia ni su forma de abrir y "
              "cerrar:\n" + "\n".join("- Regla: %s\n  Guion: %s" % (e["regla"], e["guion"]) for e in existentes[-8:]))
    if anterior:
        p += "\nTu versión anterior:\n%s\n\nConserva la idea y corrige esto: %s" % (
            json.dumps(anterior, ensure_ascii=False), queja)
    d = claude(p, "", esquema=ESQUEMA, minutos=10)
    g = d.get("structured_output")
    if not isinstance(g, dict):
        raise Falla("Claude no entregó el guion con el formato pedido")
    for k in ["guion", "pausa", "titulo", "regla", "descripcion"]:
        g[k] = limpiar(g[k])
    return g


# ------------------------------------------------------------------ 2. voz y tiempos

def voz_jorge(texto, destino):
    import edge_tts
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    for intento in range(3):
        try:
            asyncio.run(edge_tts.Communicate(texto, VOZ_BORRADOR, rate=RITMO_BORRADOR).save(destino))
            if duracion(destino) > 1:
                return
        except Exception as e:  # noqa: BLE001
            error = e
            time.sleep(3 * (intento + 1))
        else:
            error = "audio vacío"
    raise Falla("la voz gratis no respondió (%s)" % str(error)[:150])


def leer_audio(p, sr):
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ar", str(sr), "-ac", "1", "-"],
                       capture_output=True)
    if r.returncode or not r.stdout:
        raise Falla("no pude leer el audio " + p)
    return np.frombuffer(r.stdout, np.float32).copy()


def escribir_wav(p, a):
    import numpy as np
    with wave.open(p, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes())


_whisper = None


def palabras_whisper(wav):
    global _whisper
    from faster_whisper import WhisperModel
    if _whisper is None:
        _whisper = WhisperModel(WHISPER, device="cpu", compute_type="int8")
    segs, _ = _whisper.transcribe(leer_audio(wav, 16000), language="es", word_timestamps=True, beam_size=5,
                                  condition_on_previous_text=False)   # sin initial_prompt: lo hace inventar
    return [(w.word.strip(), w.start, w.end) for s in segs for w in s.words]


def alinear(toks, oidas, dur):
    """Tiempos de Whisper para cada palabra del guion. El texto siempre es el del guion (acentos y ñ intactos)."""
    T = [None] * len(toks)
    sm = difflib.SequenceMatcher(None, [sin_acentos(t) for t in toks], [sin_acentos(o[0]) for o in oidas],
                                 autojunk=False)
    bien = 0
    for que, i0, i1, j0, j1 in sm.get_opcodes():
        if que == "equal":
            bien += i1 - i0
            for k in range(i1 - i0):
                T[i0 + k] = [float(oidas[j0 + k][1]), float(oidas[j0 + k][2])]
        elif que == "replace":                 # "ya voy y" oído como "yaboyi": mismo tramo, repartido por largo
            a, b = float(oidas[j0][1]), float(oidas[j1 - 1][2])
            pesos = [len(sin_acentos(t)) + 1 for t in toks[i0:i1]]
            for k in range(i0, i1):
                d = (b - a) * pesos[k - i0] / sum(pesos)
                T[k] = [a, a + d]
                a += d
    bien /= max(1, len(toks))
    i = 0
    while i < len(T):                          # lo que Whisper escribió distinto: se reparte en su hueco por largo
        if T[i]:
            i += 1
            continue
        j = i
        while j < len(T) and not T[j]:
            j += 1
        a, b = (T[i - 1][1] if i else 0.0), (T[j][0] if j < len(T) else dur)
        if b - a < 0.06 * (j - i) and i:       # sin hueco: comparte el tiempo de la palabra anterior
            i -= 1
            a = T[i][0]
        pesos = [len(sin_acentos(t)) + 1 for t in toks[i:j]]
        b = max(b, a + 0.01)
        for k in range(i, j):
            d = (b - a) * pesos[k - i] / sum(pesos[k - i:])
            T[k] = [a, a + d]
            a += d
        i = j
    for k in range(1, len(T)):
        T[k][0] = max(T[k][0], T[k - 1][0] + 0.01)
        T[k][1] = max(T[k][1], T[k][0] + 0.01)
    return T, bien


def musica_terror(destino, dur, calla=None, vuelve=None, sustos=()):
    """Música de suspenso hecha aquí: zumbido grave y disonante que crece, latido que se acelera y un golpe grave cuando
    entra el remate. En la pausa de "excepto yo" se queda en silencio total."""
    import numpy as np
    n = int((dur + 1.5) * SR)
    t = np.arange(n) / SR
    sube = 0.45 + 0.55 * np.clip(t / dur, 0, 1)
    a = np.zeros(n)
    for hz, g, vel in ((55, .5, .07), (55.6, .45, .11), (110, .3, .09), (116.5, .16, .05), (164.8, .12, .13),
                       (233.1, .07, .08), (466.2, .025, .17)):
        a += g * np.sin(2 * np.pi * hz * t + 0.6 * np.sin(2 * np.pi * vel * t)) * (0.6 + 0.4 * np.sin(2 * np.pi * vel * t + hz))
    viento = np.random.default_rng(7).normal(size=n)
    k = np.hanning(240)
    viento = np.convolve(viento, k / k.sum(), "same")
    a = (a + 1.6 * viento * (0.5 + 0.5 * np.sin(2 * np.pi * 0.06 * t))) * sube

    def golpe(s0, g, hz=52, largo=0.5):
        i0, m = int(s0 * SR), int(largo * SR)
        u = np.arange(min(m, max(0, n - i0))) / SR
        a[i0:i0 + len(u)] += g * np.sin(2 * np.pi * hz * u * (1 + 0.5 * np.exp(-u * 30))) * np.exp(-u * 6 / largo) * np.minimum(1, u * 300)
    s0 = 0.4
    while s0 < dur:
        golpe(s0, 0.9 * (0.5 + 0.5 * s0 / dur))
        golpe(s0 + 0.24, 0.6 * (0.5 + 0.5 * s0 / dur))
        s0 += 1.35 - 0.6 * s0 / dur
    if calla and vuelve and vuelve > calla:
        a *= np.interp(t, [calla - 0.05, calla + 0.12, vuelve - 0.02, vuelve], [1, 0, 0, 1])
        golpe(vuelve, 2.2, 41, 1.6)
    for x in sustos:                           # medio segundo de silencio antes de cada susto
        a *= np.interp(t, [x - 0.75, x - 0.5, x - 0.02, x], [1, 0, 0, 1])
    escribir_wav(destino, (a / np.abs(a).max() * 0.8).astype(np.float32))


def preparar_voz(v, crudo, texto, estirar=False):
    """Recorta pausas como el motor, mide palabras con Whisper y pone la pausa dramática antes del final.
    Escribe audio/vo.wav y timings.json. -> (segundos, fracción de palabras reconocidas)"""
    import numpy as np
    import narrate
    d = clip(v)
    vo = os.path.join(d, "audio", "vo.wav")
    toks = texto.split()
    a = narrate.tidy(leer_audio(crudo, SR), SR, PAUSA_MAX)
    extra = PAUSA_ANTES + PAUSA_DESPUES
    if estirar and len(a) / SR + extra < MIN_SEG:      # voz final muy rápida: se frena un poco (máximo 12 %)
        k = (len(a) / SR) / (MIN_SEG - extra + 0.2)
        if k < 0.88:
            raise Falla("la voz final dura solo %.0f s; alarga el guion y rehaz el borrador" % (len(a) / SR + extra))
        tmp = os.path.join(d, "audio", "_lento.wav")
        escribir_wav(tmp, a)
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", tmp, "-af", "atempo=%.4f" % k, "-f", "f32le", "-ar",
                            str(SR), "-ac", "1", "-"], capture_output=True, check=True)
        os.remove(tmp)
        a = np.frombuffer(r.stdout, np.float32).copy()
    escribir_wav(vo, a)
    T, bien = alinear(toks, palabras_whisper(vo), len(a) / SR)
    lugar = lugar_pausa(toks, estado(v).get("pausa", "Excepto yo."))
    cortes = [] if lugar is None else [(lugar[0], PAUSA_ANTES), (lugar[1], PAUSA_DESPUES)]
    for k, seg in reversed(cortes):
        if not 0 < k < len(toks):
            continue
        # el punto más callado entre las dos palabras, para no cortar una sílaba
        c0, c1 = max(0, T[k - 1][1] - 0.12), T[k][0] + 0.10
        paso = int(0.01 * SR)
        ini = [x for x in range(int(c0 * SR), max(int(c0 * SR) + 1, int(c1 * SR)), paso) if x + paso <= len(a)]
        x = min(ini, key=lambda q: float((a[q:q + paso] ** 2).sum())) + paso // 2
        f = int(0.005 * SR)
        izq, der = a[:x].copy(), a[x:].copy()
        izq[-f:] *= np.linspace(1, 0, f)
        der[:f] *= np.linspace(0, 1, f)
        a = np.concatenate([izq, np.zeros(int(seg * SR), np.float32), der])
        for t in T[k:]:
            t[0] += seg
            t[1] += seg
    escribir_wav(vo, a)
    dur = len(a) / SR
    db = narrate.envelope_db(a, SR)            # un nivel cada 0.01 s
    suena = db > np.percentile(db, 95) - 32
    for k, t in enumerate(T):                  # la palabra empieza cuando se oye, no en el silencio previo
        i0, fin = int(t[0] * 100), int((T[k + 1][0] if k + 1 < len(T) else dur) * 100)
        if i0 < len(suena) and not suena[i0:i0 + 3].all():
            oye = next((x for x in range(i0, min(fin, i0 + 120, len(suena) - 3)) if suena[x:x + 3].all()), None)
            if oye is not None:
                t[0] = oye / 100
                t[1] = max(t[1], t[0] + 0.05)
    guardar_json(os.path.join(d, "timings.json"),
                 dict(words=toks, times=[[round(x, 3), round(y, 3)] for x, y in T], duration=round(dur, 3)))
    return dur, bien


# ------------------------------------------------------------------ 3. plan de escenas

def problemas_plan(v, texto):
    """Todos los problemas del plan: formato, texto, check del motor, y check de imagen con la traducción."""
    p = os.path.join(clip(v), "plan.json")
    try:
        plan = json.loads(leer(p))
        beats = plan["beats"]
        dicho = " ".join(b["text"] for b in beats).split()
    except (OSError, ValueError, KeyError, TypeError) as e:
        return ["plan.json no existe o está mal formado: %s" % e]
    malos = []
    if dicho != texto.split():
        k = next((i for i, (a, b) in enumerate(zip(dicho, texto.split())) if a != b), min(len(dicho), len(texto.split())))
        malos.append("los \"text\" unidos no son idénticos a script.txt (palabra %d: %r)" % (k, dicho[k:k + 4]))
    sin = [i for i, b in enumerate(beats) if not str(b.get("en", "")).strip()]
    if sin:
        malos.append("faltan traducciones \"en\" en las escenas %s" % sin)
    else:
        import picture_check
        ingles = dict(plan, beats=[dict(b, text=b["en"]) for b in beats])
        for i, faltan, _, _ in picture_check.check_plan(ingles):
            malos += ["beat %2d PICTURE (con la traducción \"en\"): dice %r y falta alguna de: %s" % (i, w, n)
                      for w, n in faltan]
    r = motor("check", v)
    m = re.search(r"(\d+) problem\(s\)", r.stdout)
    if r.returncode or not m:
        malos.append("check se detuvo con un error:\n" + r.stdout[-1500:])
    elif int(m.group(1)):
        malos += [x.strip() for x in re.findall(r"^(?:beat +\d+ PICTURE:.*|    - .*|beat +\d+ .*\d\s+\S+\s*)$",
                                               r.stdout, re.M)]
    return malos


def sets_de(v):
    if not tiene_plan(v):
        return []
    return sorted({b.get("set", "") for b in json.loads(leer(os.path.join(clip(v), "plan.json")))["beats"]})


def anteriores(v=None):
    """Estados de los otros videos, del más viejo al más nuevo, con su guion y los escenarios que usaron."""
    es = [dict(estado(x), sets=sets_de(x), video=x, guion=leer(os.path.join(clip(x), "script.txt")))
          for x in todos() if x != v]
    return sorted(es, key=lambda e: e.get("creado", ""))


def avatares_recientes(v):
    usados = set()
    for e in anteriores(v)[-2:]:
        if tiene_plan(e["video"]):
            usados |= set(json.loads(leer(os.path.join(clip(e["video"]), "plan.json")))["cast"].values())
    return ", ".join(sorted(usados)) or "ninguno"


def hacer_plan(v, texto, nota=None, desde_cero=True):
    d = clip(v)
    plan = os.path.join(d, "plan.json")
    if desde_cero:
        guardar_json(plan, {"cast": {}, "beats": []})
    orden = ".venv/bin/python make_video.py check " + v
    permitir = ["Edit(/%s)" % plan, "Bash(%s)" % orden]
    elenco = motor("cast").stdout
    tm = json.loads(leer(os.path.join(d, "timings.json")))
    base = """Eres el director de animación del Town Story Engine. Trabajas sin nadie que te conteste: no preguntes, hazlo.
Tu única tarea: dejar bien el archivo bounce/clips/%s/plan.json para este guion en español (dura %.0f s).

GUION (script.txt, ya narrado; no se cambia):
%s

Antes de escribir lee bounce/STORY_PIPELINE.md completo, las primeras 60 líneas de bounce/tools/plan_story.py (formato y
verbos), examples/demo/plan.json, bounce/core/setinfo.py, bounce/core/propinfo.py y bounce/core/picture_words.json.

Reglas:
- Una escena ("beat") por frase, o dos si la frase tiene dos acciones. Los "text" unidos con un espacio deben ser
  EXACTAMENTE el guion, palabra por palabra, con acentos y puntuación.
- Cada beat lleva además "en": traducción fiel al inglés de su "text". Se usa para comprobar que la imagen muestre lo
  que dice la frase (vocabulario en picture_words.json). No suavices la traducción para esquivar la revisión.
- El narrador ("yo") es siempre el mismo personaje. Cada personaje del guion tiene el suyo, coherente en edad y papel.
- El primer beat muestra la regla ocurriendo, con mucho movimiento desde "w0".
- La frase "%s" va en su propio beat, sostenida y quieta: después de ella hay un segundo de silencio. El remate que
  sigue es claro y seco, con un encuadre distinto.
- Escenarios: usa solo %s. Aprovecha rincones, objetos y ángulos distintos de cada uno; no repitas la misma toma.
- Para los papeles principales evita estos avatares, ya usados en videos recientes: %s.
- Solo lugares, objetos, verbos y caras que existen. Nada de personajes encimados ni de espaldas.
- Letreros ("signs") en español. Evita que se lea el letrero "MAPLE HILL SCHOOL" de school_front.
- El personaje debe parecer lo que dice el guion, también en género: mira assets/cast_lineup.jpg. "principal" y "teacher"
  parecen hombres; para una directora o maestra usa a una mujer adulta (rosa, mom, lunchlady, grandma, mrsclaus).
- Revisa las tomas de gente acostada o volteada: que se vea la cara, nunca la nuca.

Personajes:
%s

Solo puedes editar ese plan.json y ejecutar exactamente, desde la carpeta actual:
%s
Corrige hasta que diga 0 problem(s). Usa las herramientas Read, Grep y Glob para leer; otros comandos están negados.
""" % (v, tm["duration"], texto, estado(v).get("pausa", "Excepto yo."), ", ".join(
        x for n in estado(v).get("lugares", LUGARES) for x in LUGARES[n][1]), avatares_recientes(v), elenco, orden)
    import mundos
    base += TONOS[estado(v).get("tono", "comedia")]["plan"].replace(
        "%(mundo)s", mundos.MUNDOS[estado(v).get("mundo", "dia_normal")]["frase"])
    if nota:
        base += "\nLa persona vio el borrador y pidió: " + nota + "\n"
    malos = problemas_plan(v, texto)
    for ronda in range(RONDAS_PLAN):
        if not malos and not (nota and ronda == 0):
            break
        print("    Claude prepara las escenas (ronda %d de %d)..." % (ronda + 1, RONDAS_PLAN), flush=True)
        extra = "" if (desde_cero and ronda == 0) else (
            "\nEl plan ya existe. Léelo y corrige solo lo necesario. Problemas actuales:\n- " + "\n- ".join(malos or ["ninguno"]))
        claude(base + extra, "Read,Grep,Glob,Edit,Write,Bash", permitir)
        malos = problemas_plan(v, texto)
    return malos


# ------------------------------------------------------------------ 4. dibujo

def momentos(v):
    """-> (sustos, (calla, vuelve) del final, tramos [(desde, hasta, escenario)]) en segundos, con la voz actual."""
    beats = json.loads(leer(os.path.join(clip(v), "plan.json")))["beats"]
    tm = json.loads(leer(os.path.join(clip(v), "timings.json")))
    T, dur, k, ini, sustos = tm["times"], tm["duration"], 0, [], []
    for b in beats:
        n = len(b["text"].split())
        ini.append(T[k][0] if k else 0.0)
        m = re.match(r"w(\d+)", str(b.get("susto", "")))
        if m:
            t = T[k + min(int(m.group(1)), n - 1)][0]
            if t > 1.0 and (not sustos or t - sustos[-1] > 5) and len(sustos) < 4:
                sustos.append(t)
        k += n
    tramos = [(a, b, x["set"]) for a, b, x in zip(ini, ini[1:] + [dur], beats)]
    lugar = lugar_pausa(tm["words"], estado(v).get("pausa", "Excepto yo."))
    fin = (T[lugar[1] - 1][1], T[lugar[1]][0]) if lugar and lugar[1] < len(T) else None
    return sustos, fin, tramos


@contextlib.contextmanager
def con_mundo(v):
    """Pone la luz del mundo en cada escena mientras se dibuja; después deja plan.json como estaba."""
    import mundos
    p, mundo = os.path.join(clip(v), "plan.json"), estado_suave(v).get("mundo", "dia_normal")
    antes = leer(p)
    if mundos.MUNDOS[mundo]["fuera"]:
        plan = json.loads(antes)
        for b in plan["beats"]:
            b["look"] = mundos.look(mundo, b.get("set", ""))
        guardar_json(p, plan)
    try:
        yield mundo
    finally:
        escribir(p, antes)


def dibujar(v, modo, destino):
    import mundos
    d = clip(v)
    sustos, fin, tramos = momentos(v)
    terror = estado(v).get("tono") == "terror"
    if terror:
        musica_terror(os.path.join(d, "audio", "music.wav"), tramos[-1][1], *(fin or (None, None)), sustos=sustos)
    out = os.path.join(d, "out.mp4")
    if os.path.exists(out):
        os.remove(out)
    t = time.time()
    with con_mundo(v) as mundo:
        r = motor(modo, v)
    escribir(os.path.join(d, modo + ".log"), r.stdout)
    if r.returncode or not os.path.exists(out):
        raise Falla("el dibujo falló; detalles en %s" % os.path.join(d, modo + ".log"))
    esperado = json.loads(leer(os.path.join(d, "timings.json")))["duration"]
    if abs(duracion(out) - esperado) > 0.5:
        raise Falla("el video dura %.1f s y la voz %.1f s" % (duracion(out), esperado))
    mundos.acabado(out, destino + ".tmp", mundo, sustos if terror else (), fin[1] if fin else None, tramos)
    os.replace(destino + ".tmp", destino)
    os.remove(out)
    for x in ("segs", "frames"):               # cuadros temporales que acaba de hacer el motor (varios GB)
        shutil.rmtree(os.path.join(d, x), ignore_errors=True)
    if os.path.exists(os.path.join(d, "silent.mp4")):
        os.remove(os.path.join(d, "silent.mp4"))
    avisos = re.findall(r"^FRAME .*$", r.stdout, re.M)
    return time.time() - t, avisos


# ------------------------------------------------------------------ miniatura

FUENTE = os.path.join(ROOT, "assets", "fonts", "Montserrat-900.ttf")


def idea_miniatura(v, nota=None):
    """Claude elige texto, personaje, pose, cara y momento del video (sin herramientas: solo responde)."""
    import act
    e = estado_suave(v)
    plan = json.loads(leer(os.path.join(clip(v), "plan.json")))
    caras = sorted(f[:-4] for f in os.listdir(os.path.join(ROOT, "assets", "generated", "faces")) if f.endswith(".png"))
    enum = lambda xs: {"type": "string", "enum": list(xs)}
    esquema = {"type": "object", "additionalProperties": False,
               "required": ["texto", "destacada", "personaje", "pose", "cara", "escena", "palabra", "color"],
               "properties": dict(texto={"type": "string"}, destacada={"type": "string"},
                                  personaje=enum(sorted(set(plan["cast"].values()))), pose=enum(act.POSES),
                                  cara=enum(caras), escena={"type": "integer"}, palabra={"type": "integer"},
                                  color=enum(["amarillo", "rojo", "verde", "celeste"]))}
    p = """Diseña la miniatura vertical de este video corto (%s). Debe dar curiosidad en medio segundo, en un celular.

- texto: 2 a 4 palabras en español mexicano, máximo 22 letras, con acentos. Que intrigue sin contar el final. No
  repitas el título completo. destacada: la palabra de ese texto que va en color, escrita igual.
- personaje, pose, cara: quien más ayude a la idea, con emoción exagerada y congruente con el tono.
- escena y palabra: el momento del video que va de fondo. Número de escena y número de palabra dentro de ella (desde 0).
  Elige uno donde se vea la consecuencia de la regla o la amenaza, no el final ni una toma cerrada de una cara.
- color: rojo si es de terror.

Título: %s
Personajes (papel: avatar): %s
Escenas:
%s
""" % (e.get("tono", "comedia"), e["titulo"], json.dumps(plan["cast"], ensure_ascii=False), "\n".join(
        "%d. [%s] %s  acciones: %s" % (i, b.get("set"), b["text"], json.dumps(
            [(d.get("who"), d.get("do"), d.get("at")) for d in b.get("do", [])]))
        for i, b in enumerate(plan["beats"])))
    if nota:
        p += "\nCambio pedido por la persona: " + nota
        if e.get("miniatura"):
            p += "\nLa anterior era: " + json.dumps(e["miniatura"], ensure_ascii=False)
    try:
        m = claude(p, "", esquema=esquema, minutos=8).get("structured_output")
    except (Falla, OSError) as x:            # sin Claude a mano: una portada sencilla con el título
        print("    (no pude pedirle la idea a Claude: %s; uso el título)" % x, flush=True)
        m = idea_simple(v, e, plan, caras)
    if not isinstance(m, dict) or not limpiar(m["texto"]):
        raise Falla("Claude no entregó la idea de la miniatura")
    m["texto"], m["destacada"] = limpiar(m["texto"]).upper(), limpiar(m["destacada"]).upper()
    m["escena"] = min(max(0, m["escena"]), len(plan["beats"]) - 1)
    return m


def idea_simple(v, e, plan, caras):
    """Portada sin Claude: el título (hasta 4 palabras), el primer personaje con cara de sorpresa, la escena 1."""
    palabras = limpiar(e["titulo"]).split()[:4]
    larga = max(palabras, key=len) if palabras else "PUEBLO"
    return dict(texto=" ".join(palabras) or v.replace("_", " "), destacada=larga,
                personaje=next(iter(plan["cast"].values())), pose="hands_on_head",
                cara="shock" if "shock" in caras else caras[0], escena=min(1, len(plan["beats"]) - 1), palabra=2,
                color="rojo" if e.get("tono") == "terror" else "amarillo")


def fondo_miniatura(v, m, tmp):
    """Dibuja un solo cuadro del video, limpio (sin subtítulos)."""
    from PIL import Image
    d = clip(v)
    beats = json.loads(leer(os.path.join(d, "plan.json")))["beats"]
    T = json.loads(leer(os.path.join(d, "timings.json")))["times"]
    antes = sum(len(b["text"].split()) for b in beats[:m["escena"]])
    n = len(beats[m["escena"]]["text"].split())
    t0 = T[antes][0] if m["escena"] else 0.0
    fin = T[antes + n][0] if antes + n < len(T) else T[-1][1]
    t = min(T[antes + min(max(0, m["palabra"]), n - 1)][0] + 0.3, fin - 0.15)
    k = max(1, int((t - t0) * 24) + 1)
    r = subprocess.run([sys.executable, os.path.join("bounce", "run.py"), os.path.join(d, "story.py"), "--fps", "24",
                        "--res", "1080x1920", "--samples", "16", "--frames", "%d-%d" % (k, k), "--sheet-only",
                        "--out", tmp], cwd=ROOT, env=dict(entorno(), SEG=str(m["escena"])), text=True, capture_output=True)
    cuadros = sorted(glob.glob(os.path.join(tmp, "frames", "*.png")))
    if not cuadros:
        raise Falla("no pude dibujar el fondo de la miniatura: " + (r.stderr or r.stdout)[-200:])
    return Image.open(cuadros[0]).convert("RGB").resize((1080, 1920))


def componer(fondo, heroe, m, terror):
    """Fondo suave + personaje recortado con brillo + texto grande. Lo importante queda dentro del recorte 3:4."""
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
    W, H = 1080, 1920
    color = dict(amarillo=(255, 222, 40), rojo=(255, 45, 45), verde=(90, 240, 90), celeste=(70, 215, 255))[m["color"]]
    im = fondo.filter(ImageFilter.GaussianBlur(3))
    im = ImageEnhance.Color(im).enhance(0.7 if terror else 1.35)
    im = ImageEnhance.Brightness(im).enhance(0.62 if terror else 1.08)
    sombra = Image.new("L", (1, H))            # oscurece arriba (texto) y abajo
    for y in range(H):
        sombra.putpixel((0, y), int((165 if terror else 95) * max(0, 1 - y / 900) + 120 * max(0, (y - 1400) / 520)))
    im.paste((0, 0, 0), (0, 0), sombra.resize((W, H)))
    heroe = heroe.crop(heroe.getchannel("A").getbbox())
    k = min(1010 / heroe.width, 1130 / heroe.height)
    heroe = heroe.resize((int(heroe.width * k), int(heroe.height * k)), Image.LANCZOS)
    alfa = heroe.getchannel("A")
    if terror:
        heroe = Image.merge("RGB", [c.point(lambda x, g=g: int(x * g)) for c, g in zip(heroe.split()[:3], (.82, .78, .95))])
    x, y = (W - heroe.width) // 2, H - heroe.height
    capa = Image.new("L", (W, H))
    capa.paste(alfa, (x, y))
    brillo = capa.filter(ImageFilter.GaussianBlur(45)).point(lambda q: int(q * 0.8))
    im.paste(color, (0, 0), brillo)
    borde = capa.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(1))
    im.paste((255, 255, 255) if not terror else (15, 5, 10), (0, 0), borde)
    im.paste(heroe.convert("RGB"), (x, y), alfa)
    dib = ImageDraw.Draw(im)
    palabras = m["texto"].split()
    mejor = None                               # el reparto en 1 a 3 renglones que deja la letra más grande
    for corte in range(1 << (len(palabras) - 1)):
        lineas = [[palabras[0]]]
        for i, w in enumerate(palabras[1:]):
            if corte >> i & 1:
                lineas.append([w])
            else:
                lineas[-1].append(w)
        if len(lineas) > 3:
            continue
        ancho = max(ImageFont.truetype(FUENTE, 100).getlength(" ".join(q)) for q in lineas)
        tam = int(min(230, 100 * 940 / ancho, 500 / (len(lineas) * 1.02)))
        if mejor is None or tam > mejor[0]:
            mejor = (tam, lineas)
    tam, lineas = mejor
    f = ImageFont.truetype(FUENTE, tam)
    clave = [sin_acentos(w) for w in m["destacada"].split()]
    for i, linea in enumerate(lineas):
        px = (W - f.getlength(" ".join(linea))) / 2
        py = 290 + tam * 0.85 + i * tam * 1.04
        for paso in (0, 1):                    # primero todos los contornos, luego las letras
            cx = px
            for w in linea:
                relleno = color if sin_acentos(w) in clave else (255, 255, 255)
                if paso == 0:
                    dib.text((cx + 5, py + 9), w, font=f, anchor="ls", fill=(0, 0, 0), stroke_width=tam // 9, stroke_fill=(0, 0, 0))
                else:
                    dib.text((cx, py), w, font=f, anchor="ls", fill=relleno)
                cx += f.getlength(w + " ")
    return im


def miniatura(v, nota=None):
    import tempfile
    from PIL import Image
    import thumb
    e = estado_suave(v)
    print("    haciendo la miniatura...", flush=True)
    m = idea_miniatura(v, nota)
    with tempfile.TemporaryDirectory(prefix="miniatura_", dir=clip(v)) as tmp, con_mundo(v):
        fondo = fondo_miniatura(v, m, os.path.join(tmp, "fondo"))
        thumb.OUT = tmp
        st, orden = thumb.bake({"heroe": dict(avatar=m["personaje"], pose=m["pose"], face=m["cara"], yaw=10)})
        try:
            thumb.run_blender(dict(mode="render", chars=st, joint_order=orden, out=tmp, res=1600, samples=48, engine="eevee"))
        except SystemExit as x:
            raise Falla("no pude dibujar al personaje de la miniatura (%s)" % x)
        heroe = Image.open(os.path.join(tmp, "heroe_close.png")).convert("RGBA")
        im = componer(fondo, heroe, m, e.get("tono") == "terror")
    os.makedirs(carpeta(v), exist_ok=True)
    im.save(os.path.join(carpeta(v), "miniatura.jpg"), quality=93)
    if os.path.exists(os.path.join(clip(v), "fabrica.json")):
        e = estado(v)
        e["miniatura"] = m
        guardar(v, e)
    else:                                      # hecho con make_video.py: la idea queda junto al plan
        guardar_json(os.path.join(clip(v), "miniatura.json"), m)


def cmd_miniatura(a):
    miniatura(a.video, a.nota)
    revisar()
    print("lista: videos/%s/miniatura.jpg" % a.video)


# ------------------------------------------------------------------ borradores

def nombre_libre(slug):
    s = re.sub(r"[^a-z0-9]+", "_", unicodedata.normalize("NFD", slug.lower()).encode("ascii", "ignore").decode())
    s = s.strip("_")[:40] or "video"
    n, k = s, 2
    while os.path.exists(clip(n)) or os.path.exists(carpeta(n)):
        n, k = "%s_%d" % (s, k), k + 1
    return n


def poner_guion(v, texto):
    import make_video
    escribir(os.path.join(clip(v), "script.txt"), texto)
    escribir(os.path.join(clip(v), "story.py"), make_video.STUB)
    os.makedirs(os.path.join(clip(v), "audio"), exist_ok=True)


def borrador(v, e, nota=None, desde_cero=True):
    """Voz + escenas + dibujo a partir de script.txt."""
    texto = leer(os.path.join(clip(v), "script.txt"))
    crudo = os.path.join(clip(v), "audio", "borrador.mp3")
    if e.get("voz") != huella(texto, VOZ_BORRADOR, RITMO_BORRADOR) or not os.path.exists(crudo):
        voz_jorge(texto, crudo)
        e["voz"] = huella(texto, VOZ_BORRADOR, RITMO_BORRADOR)
    dur, bien = preparar_voz(v, crudo, texto)
    e.update(estado="en proceso", segundos=round(dur, 1), whisper=round(bien, 3))
    guardar(v, e)
    e["problemas"] = hacer_plan(v, texto, nota, desde_cero)
    if dur < MIN_SEG:
        e["problemas"].append("dura %.0f s, menos de lo pedido" % dur)
    if bien < 0.85:
        e["problemas"].append("Whisper solo reconoció %d%% de las palabras: revisa los subtítulos" % (bien * 100))
    guardar(v, e)
    print("    dibujando el borrador...", flush=True)
    destino = os.path.join(carpeta(v), "borrador.mp4")
    seg, avisos = dibujar(v, "preview", destino)
    if avisos:                                 # cámara dentro de algo: se corrige y se dibuja otra vez (una vez)
        print("    hay cuadros vacíos; los corrijo y vuelvo a dibujar...", flush=True)
        propios = [p for p in e["problemas"] if p.startswith(("dura", "Whisper"))]
        e["problemas"] = propios + hacer_plan(v, texto, (
            "En estos segundos del video la pantalla sale de un solo color, porque la cámara quedó dentro de un "
            "objeto (árbol, pared, mueble) o apunta a la nada: %s. Mira las hojas de cuadros bounce/clips/%s/"
            "sheet_*.jpg (tienen el segundo de cada cuadro), ubica los beats con timings.json y cambia sus tomas o "
            "lugares. No toques los demás beats.") % ("; ".join(avisos), v), desde_cero=False)
        mas, avisos = dibujar(v, "preview", destino)
        seg += mas
    e["problemas"] += avisos
    e.update(estado="borrador", aprobado=huella(texto), minutos_borrador=round(seg / 60, 1))
    guardar(v, e)
    if nota is None or not os.path.exists(os.path.join(carpeta(v), "miniatura.jpg")):
        try:
            miniatura(v)
        except Exception as x:  # noqa: BLE001  (sin miniatura el video sigue sirviendo)
            e = estado(v)
            e["problemas"].append("la miniatura falló (%s); repite: fabrica.py miniatura %s" % (str(x)[:150], v))
            guardar(v, e)


def anotar_guion(v, g, texto, tono, formato, lugares, efecto, mundo):
    e = dict(efecto=efecto, mundo=mundo, tono=tono, formato=formato, lugares=lugares, pausa=g["pausa"], titulo=g["titulo"], regla=g["regla"], estado="en proceso", problemas=[],
             creado=time.strftime("%Y-%m-%d %H:%M"))
    guardar(v, e)
    escribir(os.path.join(carpeta(v), "guion.txt"), texto + "\n")
    tags = " ".join("#" + re.sub(r"[^\w]", "", h) for h in g["hashtags"])
    escribir(os.path.join(carpeta(v), "descripcion.txt"), "%s\n\n%s\n\n%s\n" % (g["titulo"], g["descripcion"], tags))
    return e


def nuevo_video(tema, tono, formato=None, mundo=None, efecto=None, lugares=None, base=None):
    """base: un guion anterior (dict) para reescribirlo; lo demás, si no se da, lo elige la rotación."""
    existentes = anteriores()
    formato, sorteo = elegir(existentes, formato)
    lugares = lugares or sorteo
    efecto = efecto or elegir_efecto(existentes)
    mundo = mundo or elegir_mundo(existentes, tono, lugares)
    print("  formato: %s; efecto: %s; mundo: %s; lugares: %s" % (formato, efecto, mundo, ", ".join(lugares)))
    print("  escribiendo el guion...", flush=True)
    g, v, rango = base, None, (215, 240)
    queja = "reescríbelo completo como versión definitiva, siguiendo todo lo pedido arriba" if base else None
    for _ in range(RONDAS_GUION):
        g = escribir_guion(tema, tono, formato, lugares, efecto, mundo, existentes, g, queja, rango)
        texto = g["guion"]
        malos = errores_guion(texto, g["pausa"], formato)
        if malos:
            queja = "; ".join(malos)
            print("    ajuste del guion:", queja)
            continue
        if v is None:
            v = nombre_libre(g["slug"])
        poner_guion(v, texto)
        e = anotar_guion(v, g, texto, tono, formato, lugares, efecto, mundo)
        crudo = os.path.join(clip(v), "audio", "borrador.mp3")
        try:
            voz_jorge(texto, crudo)
            dur, _ = preparar_voz(v, crudo, texto)
        except Exception as x:                 # el guion ya quedó guardado: se retoma con "rehacer"
            e.update(estado="falló", problemas=[str(x)[:400]])
            guardar(v, e)
            raise
        e["voz"] = huella(texto, VOZ_BORRADOR, RITMO_BORRADOR)
        guardar(v, e)
        if dur >= MIN_BORRADOR:
            break
        n = len(texto.split())
        meta = int(n * (MIN_BORRADOR + 4) / dur)
        rango = (meta, meta + 20)
        queja = "narrado dura %.0f s con %d palabras; alárgalo a %d-%d palabras con acción, sin relleno" % (
            dur, n, *rango)
        print("    quedó corto (%.0f s); lo alargo" % dur)
    else:
        raise Falla("no logré un guion correcto en %d intentos (%s)" % (RONDAS_GUION, queja))
    print("  %s: %d palabras, %.0f s" % (v, len(texto.split()), dur), flush=True)
    con_estado(v, e, lambda: borrador(v, e))
    return v


def con_estado(v, e, fn):
    """Si algo falla, queda anotado en el video para verlo en REVISAR.md."""
    try:
        fn()
    except (Falla, Exception) as x:
        e["estado"] = "falló"
        e["problemas"] = [str(x)[:400]]
        guardar(v, e)
        raise


def cmd_lote(a):
    hechos = fallas = 0
    for i in range(a.n):
        print("\nVideo %d de %d" % (i + 1, a.n), flush=True)
        try:
            v = nuevo_video(a.tema, a.tono, a.formato, a.mundo)
            hechos += 1
            print("  listo: videos/%s/borrador.mp4" % v)
        except Exception as x:  # noqa: BLE001  (un video malo no detiene el lote)
            fallas += 1
            print("  este video falló: %s" % x)
        revisar()
    print("\n%d borradores listos, %d fallaron. Abre videos/REVISAR.md" % (hechos, fallas))
    return 1 if fallas else 0


def tiene_plan(v):
    try:
        return bool(json.loads(leer(os.path.join(clip(v), "plan.json")))["beats"])
    except (OSError, ValueError, KeyError):
        return False


def guion_editado(v):
    return limpiar(leer(os.path.join(carpeta(v), "guion.txt")))


def cmd_rehacer(a):
    e = estado(a.video)
    nuevo, actual = guion_editado(a.video), leer(os.path.join(clip(a.video), "script.txt"))
    malos = errores_guion(nuevo, e.get("pausa", "Excepto yo."), e.get("formato", "clasico"))
    if malos:
        print("Ojo con tu guion: " + "; ".join(malos))
    cambio = nuevo != actual
    if cambio:
        poner_guion(a.video, nuevo)
    con_estado(a.video, e, lambda: borrador(a.video, e, a.nota, desde_cero=cambio or not tiene_plan(a.video)))
    revisar()
    print("listo: videos/%s/borrador.mp4" % a.video)


# ------------------------------------------------------------------ 5. final con ElevenLabs

def eleven(ruta, cuerpo=None):
    import settings
    clave = settings.key("ELEVENLABS_API_KEY")
    if not clave:
        raise Falla("falta tu clave: ponla en keys.env, después de ELEVENLABS_API_KEY=")
    req = urllib.request.Request(API + ruta, data=json.dumps(cuerpo).encode() if cuerpo else None,
                                 headers={"xi-api-key": clave, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.read(), r.headers
    except urllib.error.HTTPError as x:
        raise Falla("ElevenLabs respondió con error %d: %s" % (x.code, x.read()[:250].decode("utf8", "replace")))
    except OSError as x:
        raise Falla("no pude conectar con ElevenLabs (%s)" % x)


def cotizar(v):
    """Muestra el costo. No gasta nada. -> (texto, voice_id, ruta del audio, ¿ya está pagado?)"""
    import settings
    e = estado(v)
    texto = leer(os.path.join(clip(v), "script.txt"))
    if e["estado"] not in ("borrador", "final", "final falló") or e.get("aprobado") != huella(texto):
        raise Falla("ese video todavía no tiene un borrador terminado para aprobar")
    if guion_editado(v) != texto:
        raise Falla("cambiaste guion.txt después del borrador. Primero: fabrica.py rehacer " + v)
    voz = settings.key("ELEVENLABS_VOICE_ID")
    if not voz:
        raise Falla("falta la voz: agrega ELEVENLABS_VOICE_ID=... en keys.env")
    if not re.fullmatch(r"[A-Za-z0-9]+", voz):
        raise Falla("ELEVENLABS_VOICE_ID en keys.env no parece un ID de voz")
    crudo = os.path.join(clip(v), "audio", "final_%s.mp3" % huella(
        texto, voz, MODELO_ELEVEN, json.dumps(AJUSTES_ELEVEN, sort_keys=True)))
    if os.path.exists(crudo) and duracion(crudo) > 1:
        print("%s: la voz final ya está generada. Costo: 0 créditos." % v)
        return texto, voz, crudo, True
    print("%s: \"%s\"" % (v, e["titulo"]))
    if e["problemas"]:
        print("  Aviso: este borrador tiene %d detalle(s) anotado(s) en REVISAR.md" % len(e["problemas"]))
    try:
        print("  Voz: %s" % json.loads(eleven("voices/" + voz)[0]).get("name"))
    except Falla as x:
        print("  Voz: no pude confirmar el nombre (%s)" % x)
    costo = len(texto)                         # máximo: 1 por carácter; la API suele cobrar menos
    previos = [x["tarifa"] for x in map(estado, todos()) if x.get("tarifa")]
    print("  Costo: máximo %d créditos%s" % (costo, "; por tus videos anteriores, unos %d" % round(
        costo * max(previos)) if previos else ""))
    try:
        s = json.loads(eleven("user/subscription")[0])
        quedan = s["character_limit"] - s["character_count"]
    except (Falla, KeyError, ValueError) as x:
        print("  Saldo: no lo pude ver (%s)" % x)
    else:
        print("  Te quedan %d de %d. Después quedarían al menos %d." % (quedan, s["character_limit"], quedan - costo))
        if costo > quedan:
            raise Falla("no te alcanzan los créditos; no generé nada")
    return texto, voz, crudo, False


def cmd_approve(a):
    v = a.video
    texto, voz, crudo, pagado = cotizar(v)
    if not pagado:
        try:
            r = input("¿Gastar esos créditos y hacer el final? Escribe si: ")
        except EOFError:
            r = ""
        if sin_acentos(r) != "si":
            print("Cancelado. No se gastó nada.")
            return
        audio, cab = eleven("text-to-speech/%s?output_format=mp3_44100_128" % voz,
                            dict(text=texto, model_id=MODELO_ELEVEN, voice_settings=AJUSTES_ELEVEN))
        with open(crudo, "wb") as f:           # primero se guarda: ya está pagado
            f.write(audio)
        e = estado(v)
        real = cab.get("character-cost")
        e["creditos"] = e.get("creditos", 0) + int(real or len(texto))
        if real:
            e["tarifa"] = round(int(real) / len(texto), 4)
        guardar(v, e)
        print("  Voz lista. Costo real: %s créditos" % (real or "no informado, estimo %d" % len(texto)))
    e = estado(v)
    try:
        dur, bien = preparar_voz(v, crudo, texto, estirar=True)
        e["problemas"] = hacer_plan(v, texto, desde_cero=False)    # check con los tiempos nuevos
        if bien < 0.85:
            e["problemas"].append("Whisper solo reconoció %d%% de las palabras: revisa los subtítulos" % (bien * 100))
        print("  dibujando el final en 1080x1920 (es lo más tardado)...", flush=True)
        seg, _ = dibujar(v, "final", os.path.join(carpeta(v), "final.mp4"))
    except Exception as x:
        e["estado"], e["problemas"] = "final falló", [str(x)[:400]]
        guardar(v, e)
        revisar()
        print("  La voz quedó guardada: repetir approve no la vuelve a cobrar.")
        raise
    e.update(estado="final", segundos=round(dur, 1), whisper=round(bien, 3), minutos_final=round(seg / 60, 1))
    guardar(v, e)
    revisar()
    print("listo: videos/%s/final.mp4" % v)


# ------------------------------------------------------------------ REVISAR.md

def excepciones(v):
    if not tiene_plan(v):
        return []
    plan = json.loads(leer(os.path.join(clip(v), "plan.json")))
    return ["\"%s\": %s" % (b["text"], "; ".join(map(str, b["not_shown"].values())))
            for b in plan["beats"] if b.get("not_shown")]


def revisar():
    L = ["# Videos por revisar", "", "Nada se publica solo. Mira cada borrador con sonido y decide.", "",
         "| video | estado | dura | créditos | detalles |", "|---|---|---|---|---|"]
    es = [(v, estado(v)) for v in todos()]
    for v, e in es:
        c = str(e["creditos"]) + " gastados" if e.get("creditos") else "máx. %d si apruebas" % len(
            leer(os.path.join(clip(v), "script.txt")))
        L.append("| [%s](%s/) | %s | %s s | %s | %s |" % (v, v, e["estado"], e.get("segundos", "?"), c,
                                                        len(e["problemas"]) or "ninguno"))
    for v, e in es:
        L += ["", "## " + e["titulo"], "", "**Regla:** %s  " % e["regla"], "**Formato:** %s, %s, mundo: %s" % (
            e.get("formato", "clasico"), e.get("tono", "comedia"), e.get("mundo", "dia_normal")), ""]
        for f in ("borrador.mp4", "final.mp4", "miniatura.jpg", "guion.txt", "descripcion.txt"):
            if os.path.exists(os.path.join(carpeta(v), f)):
                L.append("- [%s](%s/%s)" % (f, v, f))
        if e["problemas"]:
            L += ["", "Detalles que no se corrigieron solos:"] + ["- " + " ".join(p.split()) for p in e["problemas"]]
        ex = excepciones(v)
        if ex:
            L += ["", "Excepciones que Claude pidió en la revisión de imagen (compruébalas):"] + ["- " + x for x in ex]
        L += ["", "- [ ] La voz se entiende y suena natural", "- [ ] La pausa antes del final funciona",
              "- [ ] Los subtítulos van a tiempo, con acentos y ñ", "- [ ] La imagen muestra lo que se dice",
              "- [ ] El remate da risa", "", "```", ".venv/bin/python fabrica.py approve " + v,
              ".venv/bin/python fabrica.py rehacer %s --nota \"qué cambiar\"" % v, "```"]
    escribir(os.path.join(VIDEOS, "REVISAR.md"), "\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest="cmd", required=True)
    p = s.add_parser("lote")
    p.add_argument("n", type=int)
    p.add_argument("--tema")
    p.add_argument("--tono", choices=list(TONOS), default="comedia")
    p.add_argument("--formato", choices=list(FORMATOS))
    p.add_argument("--mundo", help="ver mundos.py")
    p = s.add_parser("rehacer")
    p.add_argument("video")
    p.add_argument("--nota")
    p = s.add_parser("miniatura")
    p.add_argument("video")
    p.add_argument("--nota")
    for c in ("costo", "approve"):
        s.add_parser(c).add_argument("video")
    s.add_parser("revisar")
    a = ap.parse_args()
    if sys.prefix == sys.base_prefix:
        sys.exit("Usa el entorno del proyecto: .venv/bin/python fabrica.py ...")
    try:
        return {"lote": cmd_lote, "rehacer": cmd_rehacer, "miniatura": cmd_miniatura, "approve": cmd_approve, "costo": lambda a: cotizar(a.video) and None,
                "revisar": lambda a: revisar()}[a.cmd](a)
    except Falla as x:
        sys.exit("No se pudo: %s" % x)


if __name__ == "__main__":
    sys.exit(main())
