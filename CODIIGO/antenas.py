import math
import random
import os
USUARIOS_BASE = {
    1: (1, 1), 2: (2, 2), 3: (3, 1), 4: (4, 3),
    5: (7, 2), 6: (8, 3), 7: (9, 1), 8: (7, 7),
    9: (8, 8), 10: (9, 7), 11: (3, 8), 12: (4, 9),
}
usuarios = dict(USUARIOS_BASE)
antenas = {
    1: (1, 2, 1500), 2: (3, 2, 1600), 3: (5, 3, 1700),
    4: (8, 2, 1500), 5: (8, 5, 1800), 6: (8, 8, 1600),
    7: (3, 7, 1500), 8: (5, 8, 1700), 9: (2, 5, 1800),
    10: (6, 6, 1600),
}
RADIO_COBERTURA = 3.5
ALPHA = 0.30
ITERACIONES = 100
TAMANO_MAPA = 10
SEMILLA = 42
PRESUPUESTO = 6500
NUM_SECTORES = 4
os.system("")
VERDE = "\033[92m"
ROJO = "\033[91m"
AZUL = "\033[94m"
AMARILLO = "\033[93m"
CELESTE = "\033[96m"
MAGENTA = "\033[95m"
RESET = "\033[0m"

def pedir_numero(mensaje, actual, tipo=float, minimo=None, maximo=None):
    while True:
        texto = input(f"{mensaje} [{actual}]: ").strip()
        if texto == "":
            return actual
        try:
            valor = tipo(texto)
        except ValueError:
            print(ROJO + "  Valor no valido, intenta de nuevo." + RESET)
            continue
        if minimo is not None and valor < minimo:
            print(ROJO + f"  Debe ser mayor o igual a {minimo}." + RESET)
        elif maximo is not None and valor > maximo:
            print(ROJO + f"  Debe ser menor o igual a {maximo}." + RESET)
        else:
            return valor

def generar_usuarios(cantidad):
    if cantidad == len(USUARIOS_BASE):
        return dict(USUARIOS_BASE)
    generador = random.Random(SEMILLA)
    puntos = [(x, y) for x in range(1, TAMANO_MAPA + 1) for y in range(1, TAMANO_MAPA + 1)]
    elegidos = generador.sample(puntos, cantidad)
    return {i: pos for i, pos in enumerate(elegidos, start=1)}

def pedir_parametros():
    global usuarios, PRESUPUESTO, NUM_SECTORES
    print("\nPARAMETROS (presiona Enter para usar el valor entre corchetes)")
    print("-" * 55)
    max_usuarios = TAMANO_MAPA * TAMANO_MAPA
    cantidad = pedir_numero("Cantidad de usuarios", len(usuarios), int, 1, max_usuarios)
    NUM_SECTORES = pedir_numero("Cantidad de sectores", min(NUM_SECTORES, cantidad), int, 1, cantidad)
    PRESUPUESTO = pedir_numero("Presupuesto (S/)", PRESUPUESTO, int, 0)
    usuarios = generar_usuarios(cantidad)

def distancia(p1, p2):
    return math.dist(p1, p2)

def cubiertos_por(seleccionadas, cobertura):
    cubiertos = set()
    for a in seleccionadas:
        cubiertos |= cobertura[a]
    return cubiertos

def costo_de(seleccionadas):
    return sum(antenas[a][2] for a in seleccionadas)

def calcular_cobertura():
    cobertura = {}
    for id_antena, (x, y, _) in antenas.items():
        cobertura[id_antena] = {
            u for u, pos in usuarios.items()
            if distancia((x, y), pos) <= RADIO_COBERTURA
        }
    return cobertura

def dividir_usuarios(lista, k):
    if k <= 1 or len(lista) <= 1:
        return [lista]
    xs = [usuarios[u][0] for u in lista]
    ys = [usuarios[u][1] for u in lista]
    eje = 0 if max(xs) - min(xs) >= max(ys) - min(ys) else 1
    ordenados = sorted(lista, key=lambda u: usuarios[u][eje])
    k_izq = k // 2
    corte = len(ordenados) * k_izq // k
    return dividir_usuarios(ordenados[:corte], k_izq) + dividir_usuarios(ordenados[corte:], k - k_izq)

def construir_solucion_grasp(sector, cobertura, ya_cubiertos, presupuesto):
    seleccionadas = []
    cubiertos = set(ya_cubiertos)
    costo_total = 0
    while True:
        candidatos = []
        for id_antena, usuarios_antena in cobertura.items():
            costo = antenas[id_antena][2]
            nuevos = (usuarios_antena & sector) - cubiertos
            if id_antena in seleccionadas or not nuevos:
                continue
            if costo_total + costo > presupuesto:
                continue
            candidatos.append((id_antena, len(nuevos) / costo))
        if not candidatos:
            break
        mejor = max(b for _, b in candidatos)
        peor = min(b for _, b in candidatos)
        limite = mejor - ALPHA * (mejor - peor)
        rcl = [a for a, b in candidatos if b >= limite]
        elegido = random.choice(rcl)
        seleccionadas.append(elegido)
        costo_total += antenas[elegido][2]
        cubiertos |= cobertura[elegido]
    return seleccionadas, cubiertos, costo_total

def ejecutar_grasp(sector, cobertura, ya_cubiertos, presupuesto):
    mejor_sol, mejor_cub, mejor_costo = [], set(ya_cubiertos), 0
    for _ in range(ITERACIONES):
        sol, cub, costo = construir_solucion_grasp(sector, cobertura, ya_cubiertos, presupuesto)
        n_actual = len(cub & sector)
        n_mejor = len(mejor_cub & sector)
        empate_mas_barato = n_actual == n_mejor and sol and (not mejor_sol or costo < mejor_costo)
        if n_actual > n_mejor or empate_mas_barato:
            mejor_sol, mejor_cub, mejor_costo = sol, cub, costo
    return mejor_sol, mejor_cub, mejor_costo

def busqueda_local(seleccionadas, cobertura):
    sel = seleccionadas.copy()
    mejora = True
    while mejora:
        mejora = False
        actual = cubiertos_por(sel, cobertura)
        for a in sorted(sel, key=lambda a: -antenas[a][2]):
            resto = [x for x in sel if x != a]
            if cubiertos_por(resto, cobertura) >= actual:
                sel, mejora = resto, True
                break
        if mejora:
            continue
        for a in sel:
            for b in antenas:
                if b in sel or antenas[b][2] >= antenas[a][2]:
                    continue
                nueva = [x for x in sel if x != a] + [b]
                if cubiertos_por(nueva, cobertura) >= actual:
                    sel, mejora = nueva, True
                    break
            if mejora:
                break
    return sel

def grasp_divide_venceras(cobertura, mostrar=True):
    sectores = dividir_usuarios(list(usuarios), NUM_SECTORES)
    seleccionadas, cubiertos, costo_total = [], set(), 0
    for i, sector in enumerate(sectores, start=1):
        sol, cub, costo = ejecutar_grasp(set(sector), cobertura, cubiertos, PRESUPUESTO - costo_total)
        seleccionadas += sol
        cubiertos |= cub
        costo_total += costo
        if mostrar:
            print(f"\n--- SECTOR {i} ---")
            print("Usuarios:", sector)
            print("Antenas elegidas:", sol)
            print("Costo del sector: S/", costo)
    antes = seleccionadas.copy()
    seleccionadas = busqueda_local(seleccionadas, cobertura)
    if mostrar and sorted(antes) != sorted(seleccionadas):
        print(f"\nBusqueda local: {antes} -> {seleccionadas}")
        print(f"Ahorro: S/ {costo_de(antes) - costo_de(seleccionadas)}")
    return seleccionadas, len(sectores)

def mostrar_mapa(seleccionadas, cobertura):
    cubiertos = cubiertos_por(seleccionadas, cobertura)
    xs = [p[0] for p in usuarios.values()] + [a[0] for a in antenas.values()]
    ys = [p[1] for p in usuarios.values()] + [a[1] for a in antenas.values()]
    min_x, max_x = min(xs) - 1, max(xs) + 1
    min_y, max_y = min(ys) - 1, max(ys) + 1
    mapa = {}
    for y in range(min_y, max_y + 1):
        for x in range(min_x, max_x + 1):
            dentro = any(distancia((x, y), antenas[a][:2]) <= RADIO_COBERTURA for a in seleccionadas)
            mapa[(x, y)] = "·" if dentro else " "
    for id_antena, (x, y, _) in antenas.items():
        if id_antena not in seleccionadas:
            mapa[(x, y)] = "+"
    for id_usuario, pos in usuarios.items():
        mapa[pos] = "U" if id_usuario in cubiertos else "X"
    pos_usuarios = set(usuarios.values())
    for a in seleccionadas:
        pos = antenas[a][:2]
        mapa[pos] = "◆" if pos in pos_usuarios else "*"
    estilos = {
        "*": AZUL + " ★ " + RESET,
        "◆": MAGENTA + " ◆ " + RESET,
        "U": VERDE + " U " + RESET,
        "X": ROJO + " X " + RESET,
        "+": AMARILLO + " + " + RESET,
        "·": CELESTE + " · " + RESET,
        " ": "   ",
    }
    print("\n" + AZUL + "=" * 55)
    print("        MAPA DE POSICIONAMIENTO DE ANTENAS")
    print("=" * 55 + RESET)
    for y in range(max_y, min_y - 1, -1):
        fila = "".join(estilos[mapa[(x, y)]] for x in range(min_x, max_x + 1))
        print(f"{y:3} | {fila}")
    print("    +" + "---" * (max_x - min_x + 1))
    print("      " + "".join(f"{x:^3}" for x in range(min_x, max_x + 1)))
    print("\nLEYENDA:")
    print(estilos["*"] + " Antena instalada")
    print(estilos["◆"] + " Antena instalada sobre un usuario")
    print(estilos["U"] + " Usuario cubierto")
    print(estilos["X"] + " Usuario sin cobertura")
    print(estilos["+"] + " Antena candidata")
    print(estilos["·"] + " Zona de cobertura")

def resolver_problema():
    cobertura = calcular_cobertura()
    print("\nDATOS DEL PROBLEMA")
    print("-" * 55)
    print("Usuarios registrados:", len(usuarios))
    print("Antenas candidatas:", len(antenas))
    print("Sectores:", NUM_SECTORES)
    print("Presupuesto: S/", PRESUPUESTO)
    print("Radio de cobertura:", RADIO_COBERTURA, "km")
    random.seed(SEMILLA)
    seleccionadas, n_sectores = grasp_divide_venceras(cobertura)
    cubiertos = cubiertos_por(seleccionadas, cobertura)
    sin_cobertura = set(usuarios) - cubiertos
    costo_total = costo_de(seleccionadas)
    porcentaje = len(cubiertos) / len(usuarios) * 100
    print("\n" + "=" * 55)
    print("                 RESULTADOS FINALES")
    print("=" * 55)
    print("\nANTENAS INSTALADAS:")
    for a in seleccionadas:
        x, y, costo = antenas[a]
        print(f"Antena {a} | Posicion: ({x}, {y}) | Costo: S/ {costo}")
    print("\nUSUARIOS CUBIERTOS:", sorted(cubiertos))
    print("USUARIOS SIN COBERTURA:", sorted(sin_cobertura))
    print("\nRESUMEN GENERAL")
    print("-" * 55)
    print("Sectores generados:", n_sectores)
    print("Antenas instaladas:", len(seleccionadas))
    print(f"Usuarios cubiertos: {len(cubiertos)} de {len(usuarios)}")
    print(f"Porcentaje de cobertura: {porcentaje:.2f}%")
    print("Costo total: S/", costo_total)
    print("Presupuesto restante: S/", PRESUPUESTO - costo_total)
    mostrar_mapa(seleccionadas, cobertura)

def main():
    print("\n" + "=" * 55)
    print("    POSICIONAMIENTO DE ANTENAS DE INTERNET")
    print("           GRASP + DIVIDE Y VENCERAS")
    print("=" * 55)
    while True:
        pedir_parametros()
        resolver_problema()
        otra = input("\n¿Probar con otros valores? (s/n): ").strip().lower()
        if otra != "s":
            break
    print("\n" + "=" * 55)
    print("              FIN DEL PROGRAMA")
    print("=" * 55)

if __name__ == "__main__":
    main()
