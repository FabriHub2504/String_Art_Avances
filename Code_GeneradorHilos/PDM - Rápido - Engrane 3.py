from PIL import Image, ImageDraw
import math
import numpy as np
import os

black = 0
white = 255
CACHE_DIR = "cache_lineas"


# ── Wu's line algorithm ──────────────────────────────────────────────────────
class wuzAlgorithm:
    def __init__(self, img, point1, point2):
        self.image = img
        self.colour = black
        self.x1, self.y1 = point1
        self.x2, self.y2 = point2
        self.dx, self.dy = self.x2 - self.x1, self.y2 - self.y1
        self.steep = abs(self.dy) > abs(self.dx)
        self.pixels = []
        self.calc_details()
        self.startX = int(round(self.x1))
        self.endX   = int(round(self.x2))

    def calc_points(self, xCoOrd, yCoOrd):
        return (yCoOrd, xCoOrd) if self.steep else (xCoOrd, yCoOrd)

    def fPart(self, x):  return x - int(x)
    def rfPart(self, x): return 1 - self.fPart(x)

    def calc_details(self):
        if self.steep:
            self.x1, self.y1 = self.y1, self.x1
            self.x2, self.y2 = self.y2, self.x2
        if self.x2 < self.x1:
            self.x1, self.x2 = self.x2, self.x1
            self.y1, self.y2 = self.y2, self.y1
        self.dx = self.x2 - self.x1
        self.dy = self.y2 - self.y1
        self.gradient = self.dy / self.dx if self.dx != 0 else 0

    def get_pixels(self):
        self.pixels = []
        yIntersection = self.y1 + self.gradient * (round(self.x1) - self.x1)

        for x in range(self.startX, self.endX + 1):
            y = int(yIntersection)
            p1 = self.calc_points(x, y)
            p2 = self.calc_points(x, y + 1)
            alpha1 = self.rfPart(yIntersection)
            alpha2 = self.fPart(yIntersection)

            x1, y1 = p1
            x2, y2 = p2

            if 0 <= x1 < self.image.width and 0 <= y1 < self.image.height:
                self.pixels.append((x1, y1, alpha1))
            if 0 <= x2 < self.image.width and 0 <= y2 < self.image.height:
                self.pixels.append((x2, y2, alpha2))

            yIntersection += self.gradient

        return self.pixels

    def draw_lines(self):
        if not self.pixels:
            self.get_pixels()
        img_arr = np.array(self.image, dtype=np.float32)
        for x, y, alpha in self.pixels:
            bg = img_arr[y, x]
            img_arr[y, x] = round(alpha * self.colour + (1 - alpha) * bg)
        result = Image.fromarray(img_arr.astype(np.uint8))
        self.image.paste(result)


# ── Puntos de anclaje ────────────────────────────────────────────────────────
class CircleAlgorithm:
    def __init__(self, img, center, radius, color, samples):
        self.image   = img
        self.xc, self.yc = center
        self.r       = radius
        self.color   = color
        self.samples = samples
        self.draw_sampled_pixels()

    def draw_colored_circle(self, img, xc, yc, r, color):
        draw = ImageDraw.Draw(img)
        draw.ellipse([xc - r, yc - r, xc + r, yc + r], fill=color)
        return img

    def put_pixel_safe(self, x, y):
        if 0 <= x < self.image.width and 0 <= y < self.image.height:
            self.image.putpixel((x, y), self.color)

    def draw_dot(self, x, y):
        self.put_pixel_safe(x, y)
        self.draw_colored_circle(self.image, x, y, 2, 0)

    def get_circle_pixels(self):
        points = set()
        x, y = 0, self.r
        d = 1 - self.r
        while x <= y:
            for px, py in [
                (self.xc + x, self.yc + y), (self.xc - x, self.yc + y),
                (self.xc + x, self.yc - y), (self.xc - x, self.yc - y),
                (self.xc + y, self.yc + x), (self.xc - y, self.yc + x),
                (self.xc + y, self.yc - x), (self.xc - y, self.yc - x),
            ]:
                points.add((px, py))
            d += 2 * x + 3 if d < 0 else 2 * (x - y) + 5
            if d >= 0:
                y -= 1
            x += 1
        return list(points)

    def sort_points_circular(self, points):
        return sorted(
            points,
            key=lambda p: (math.atan2(p[1] - self.yc, p[0] - self.xc) + 2 * math.pi) % (2 * math.pi)
        )

    def sample_uniform_pixels(self):
        points  = self.get_circle_pixels()
        ordered = self.sort_points_circular(points)
        total   = len(ordered)
        if self.samples >= total:
            return ordered
        step = total / self.samples
        return [ordered[int(i * step)] for i in range(self.samples)]

    def draw_sampled_pixels(self):
        sampled = self.sample_uniform_pixels()
        for x, y in sampled:
            self.draw_dot(x, y)
        return sampled


# ── Imagen objetivo ──────────────────────────────────────────────────────────
class TargetImage:
    def __init__(self, background, ruta, background_size, centro, radio):
        self.background      = background.copy()
        self.ruta            = ruta
        self.background_size = background_size
        self.centro          = centro
        self.radio           = radio
        self.img_original    = None
        self.img_final       = None
        self.array           = None
        self.residual        = None
        self.load_and_prepare()

    def load_and_prepare(self):
        self.img_original = Image.open(self.ruta).convert("L")
        img = self.c_cuadrado(self.img_original)
        img = self.reescalar(img)
        img = self.poner_en_fondo(img)
        img = self.aplicar_mascara(img)
        self.img_final = img
        self.array    = 255 - np.array(self.img_final, dtype=np.float32)
        self.residual = self.array.copy()

    def c_cuadrado(self, img):
        w, h  = img.size
        lado  = min(w, h)
        left  = (w - lado) // 2
        top   = (h - lado) // 2
        return img.crop((left, top, left + lado, top + lado))

    def reescalar(self, img):
        return img.resize((self.radio * 2, self.radio * 2))

    def poner_en_fondo(self, img):
        bg = self.background.copy()
        x0 = self.centro[0] - self.radio
        y0 = self.centro[1] - self.radio
        bg.paste(img, (x0, y0))
        return bg

    def aplicar_mascara(self, img, fondo=255):
        mask = Image.new("L", img.size, 0)
        draw = ImageDraw.Draw(mask)
        x, y = self.centro
        draw.ellipse((x - self.radio, y - self.radio, x + self.radio, y + self.radio), fill=255)
        fondo_img = Image.new("L", img.size, fondo)
        return Image.composite(img, fondo_img, mask)

    def show(self):
        self.img_final.show()


# ── Caché de líneas precalculadas (.npz) ─────────────────────────────────────
def cache_path(n_puntos, diametro):
    os.makedirs(CACHE_DIR, exist_ok=True)
    return os.path.join(CACHE_DIR, f"p{n_puntos}_d{diametro}.npz")

def guardar_cache(path, lineas_precalculadas):
    """
    Serializa el dict (i,j) -> {xs, ys, alphas} en un .npz.
    Las claves del dict se guardan como arrays paralelos de índices.
    """
    keys   = list(lineas_precalculadas.keys())
    is_arr = np.array([(i, j) for i, j in keys], dtype=np.int32)

    arrays = {}
    arrays['keys'] = is_arr
    for idx, (i, j) in enumerate(keys):
        d = lineas_precalculadas[(i, j)]
        arrays[f'xs_{idx}']     = d['xs']
        arrays[f'ys_{idx}']     = d['ys']
        arrays[f'alphas_{idx}'] = d['alphas']

    np.savez_compressed(path, **arrays)
    print(f"Caché guardada: {path}")

def cargar_cache(path):
    """Reconstruye el dict desde el .npz."""
    data  = np.load(path)
    keys  = data['keys']
    lineas = {}
    for idx, (i, j) in enumerate(keys):
        xs     = data[f'xs_{idx}']
        ys     = data[f'ys_{idx}']
        alphas = data[f'alphas_{idx}']
        raw    = list(zip(xs.tolist(), ys.tolist(), alphas.tolist()))
        lineas[(int(i), int(j))] = {
            'raw':    raw,
            'xs':     xs,
            'ys':     ys,
            'alphas': alphas,
        }
    print(f"Caché cargada: {path}  ({len(lineas)} líneas)")
    return lineas

def precalcular_o_cargar(img, puntos_anclaje, n_puntos, diametro):
    path = cache_path(n_puntos, diametro)
    if os.path.exists(path):
        return cargar_cache(path)

    print("Precalculando líneas...")
    lineas = precalcular_lineas(img, puntos_anclaje)
    guardar_cache(path, lineas)
    return lineas


# ── Precálculo de líneas ─────────────────────────────────────────────────────
def precalcular_lineas(img, puntos_anclaje):
    lineas_precalculadas = {}
    n = len(puntos_anclaje)

    for i in range(n):
        for j in range(i + 1, n):
            p1 = puntos_anclaje[i]
            p2 = puntos_anclaje[j]
            linea   = wuzAlgorithm(img, p1, p2)
            pixeles = linea.get_pixels()

            if pixeles:
                xs     = np.array([p[0] for p in pixeles], dtype=np.int32)
                ys     = np.array([p[1] for p in pixeles], dtype=np.int32)
                alphas = np.array([p[2] for p in pixeles], dtype=np.float32)
            else:
                xs = ys = alphas = np.array([], dtype=np.float32)

            lineas_precalculadas[(i, j)] = {
                'raw':    pixeles,
                'xs':     xs,
                'ys':     ys,
                'alphas': alphas,
            }

    return lineas_precalculadas


# ── Score con penalización por zonas claras y normalización por longitud ─────
def score_linea_np(residual, datos_linea, penalizacion=0.5):
    xs, ys, alphas = datos_linea['xs'], datos_linea['ys'], datos_linea['alphas']
    if xs.size == 0:
        return 0.0

    valores          = residual[ys, xs]
    aporte_positivo  = np.dot(np.maximum(valores, 0), alphas)
    zona_clara       = np.maximum(-valores, 0)
    penalizacion_total = penalizacion * np.dot(zona_clara, alphas)
    score_bruto      = aporte_positivo - penalizacion_total
    longitud         = np.sum(alphas)
    return float(score_bruto / longitud) if longitud > 0 else 0.0


# ── Secuencia de líneas ──────────────────────────────────────────────────────
def secuencia_lineas(
    img, target, puntos_anclaje, n_lineas,
    secuencia_puntos, lineas_usadas,
    score_minimo=0.5,    # bajar si para demasiado pronto, subir si satura
    penalizacion=0.05,    # subir (hasta 1.5) si la imagen sigue saturada
):
    i1 = 0
    n  = len(puntos_anclaje)
    secuencia_puntos.append(i1)
    ultima_key = None

    for step in range(1, n_lineas + 1):
        score_max = -float('inf')
        i_mejor   = -1

        for i2 in range(n):
            if i1 == i2:
                continue
            key = (min(i1, i2), max(i1, i2))
            if key == ultima_key:
                continue

            score_actual = score_linea_np(
                target.residual,
                lineas_precalculadas[key],
                penalizacion=penalizacion,
            )
            if score_actual > score_max:
                score_max = score_actual
                i_mejor   = i2

        if i_mejor == -1 or score_max < score_minimo:
            print(f"Detenido en línea {step}: score = {score_max:.4f} < umbral {score_minimo}")
            break

        key_elegido = (min(i1, i_mejor), max(i1, i_mejor))
        datos_linea = lineas_precalculadas[key_elegido]

        p1    = puntos_anclaje[i1]
        p2    = puntos_anclaje[i_mejor]
        linea = wuzAlgorithm(img, p1, p2)
        linea.pixels = datos_linea['raw']
        linea.draw_lines()

        xs, ys, alphas = datos_linea['xs'], datos_linea['ys'], datos_linea['alphas']
        if xs.size > 0:
            target.residual[ys, xs] -= 255 * alphas

        secuencia_puntos.append(i_mejor)

        salto = 3
        nuevo_i1 = (i_mejor + salto) % n

        # solo guardar si habrá otra iteración
        if step < n_lineas:
            secuencia_puntos.append(nuevo_i1)

        i1 = nuevo_i1
        ultima_key = key_elegido

        if step % 10 == 0:
            print(f"Línea {step}/{n_lineas}  |  score = {score_max:.4f}")

    print(f"Total líneas dibujadas: {len(lineas_usadas)}")


# ── Main ─────────────────────────────────────────────────────────────────────
dim_x = 2500
dim_y = 2500
background_size = (dim_x, dim_y)
img = Image.new("L", background_size, white)

lineas_usadas        = []
secuencia_puntos     = []
lineas_precalculadas = {}

diametro = 200
n_puntos = 120
n_lineas = 900
escala   = 4

centro = (dim_x // 2, dim_y // 2)
radio  = diametro * escala // 2

target = TargetImage(img, "hola.png", background_size, centro, radio)
CirAl          = CircleAlgorithm(img, centro, radio, black, n_puntos)
puntos_anclaje = CirAl.sample_uniform_pixels()

lineas_precalculadas = precalcular_o_cargar(img, puntos_anclaje, n_puntos, diametro)

secuencia_lineas(
    img, target, puntos_anclaje, n_lineas,
    secuencia_puntos, lineas_usadas,
)

print(secuencia_puntos)
img.show()