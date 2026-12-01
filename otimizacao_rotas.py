import math
import random
import sys
import time
from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple


RAIO_TERRA_KM = 6371.0088

RUSSAS_LAT_MIN = -4.9620
RUSSAS_LAT_MAX = -4.9220
RUSSAS_LON_MIN = -37.9980
RUSSAS_LON_MAX = -37.9550


@dataclass
class PontoUrbano:
    indice: int
    nome: str
    latitude: float
    longitude: float


PONTOS_BASE_RUSSAS: Tuple[Tuple[str, float, float], ...] = (
    ("Depósito / UFC Campus Russas (Campo Federal)", -4.9462, -37.9746),
    ("Centro / Praça do Estudante", -4.9393, -37.9786),
    ("Igreja Matriz Nossa Sra. do Rosário", -4.9381, -37.9769),
    ("Mercado Público Municipal", -4.9368, -37.9794),
    ("Hospital e Casa de Saúde de Russas", -4.9415, -37.9812),
    ("Terminal Rodoviário de Russas", -4.9488, -37.9845),
    ("Bairro Catumbela", -4.9315, -37.9718),
    ("Bairro Planalto da Bela Vista", -4.9525, -37.9685),
    ("Bairro Mutirão", -4.9334, -37.9875),
    ("Bairro Várzea Alegre", -4.9542, -37.9890),
)


def distancia_haversine_km(p1: PontoUrbano, p2: PontoUrbano):
    if p1.indice == p2.indice:
        return 0.0

    lat1 = math.radians(p1.latitude)
    lon1 = math.radians(p1.longitude)
    lat2 = math.radians(p2.latitude)
    lon2 = math.radians(p2.longitude)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2.0) ** 2
        + math.cos(lat1) * math.cos(lat2) * (math.sin(dlon / 2.0) ** 2)
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return RAIO_TERRA_KM * c


def construir_matriz_distancias(pontos: Sequence[PontoUrbano]):
    n = len(pontos)
    matriz = [[0.0] * n for _ in range(n)]

    for i in range(n):
        for j in range(i + 1, n):
            dist = distancia_haversine_km(pontos[i], pontos[j])
            matriz[i][j] = dist
            matriz[j][i] = dist

    return matriz


def gerar_instancia_russas(n: int, seed: int = 2026):
    if n < 2:
        raise ValueError("Uma instância do PCV precisa de pelo menos n >= 2 pontos.")

    pontos: List[PontoUrbano] = []
    qtd_base = min(n, len(PONTOS_BASE_RUSSAS))

    for idx in range(qtd_base):
        nome, lat, lon = PONTOS_BASE_RUSSAS[idx]
        pontos.append(PontoUrbano(indice=idx, nome=nome, latitude=lat, longitude=lon))

    if n > len(PONTOS_BASE_RUSSAS):
        rng = random.Random(seed + n)
        bairros = (
            "Centro",
            "Campo Federal",
            "Catumbela",
            "Planalto",
            "Mutirão",
            "Várzea Alegre",
            "Lagoa do Toco",
            "Guanabara",
            "Nossa Sra. de Fátima",
            "Ypiranga",
        )
        for idx in range(len(PONTOS_BASE_RUSSAS), n):
            lat = rng.uniform(RUSSAS_LAT_MIN, RUSSAS_LAT_MAX)
            lon = rng.uniform(RUSSAS_LON_MIN, RUSSAS_LON_MAX)
            bairro = bairros[idx % len(bairros)]
            nome = f"Ponto de Entrega #{idx:03d} ({bairro})"
            pontos.append(PontoUrbano(indice=idx, nome=nome, latitude=lat, longitude=lon))

    matriz = construir_matriz_distancias(pontos)
    return pontos, matriz



def calcular_distancia_total(rota: Sequence[int], matriz: Sequence[Sequence[float]]):
    n = len(rota)
    if n < 2:
        return 0.0

    total = 0.0
    for i in range(n - 1):
        total += matriz[rota[i]][rota[i + 1]]
    total += matriz[rota[-1]][rota[0]]
    return total


def validar_rota(rota: Sequence[int], n: int, origem: int = 0):
    if len(rota) != n:
        return False
    if rota[0] != origem:
        return False
    return set(rota) == set(range(n))


#Algoritmo Guloso
def vizinho_mais_proximo(matriz: Sequence[Sequence[float]], origem: int = 0):
    n = len(matriz)
    visitado = [False] * n
    rota = [origem]
    visitado[origem] = True
    atual = origem

    for _ in range(n - 1):
        proximo = -1
        menor_dist = math.inf
        linha_atual = matriz[atual]

        for candidato in range(n):
            if not visitado[candidato] and linha_atual[candidato] < menor_dist:
                menor_dist = linha_atual[candidato]
                proximo = candidato

        rota.append(proximo)
        visitado[proximo] = True
        atual = proximo

    custo_total = calcular_distancia_total(rota, matriz)
    return rota, custo_total

def construcao_gulosa_aleatorizada(matriz: Sequence[Sequence[float]], alpha: float, rng: random.Random, origem: int = 0,):
    n = len(matriz)
    rota = [origem]
    nao_visitados = [v for v in range(n) if v != origem]
    atual = origem

    while nao_visitados:
        linha_atual = matriz[atual]

        c_min = math.inf
        c_max = -math.inf
        for v in nao_visitados:
            dist = linha_atual[v]
            if dist < c_min:
                c_min = dist
            if dist > c_max:
                c_max = dist

        limiar = c_min + alpha * (c_max - c_min)
        rcl = [v for v in nao_visitados if linha_atual[v] <= limiar]

        escolhido = rng.choice(rcl)
        rota.append(escolhido)
        nao_visitados.remove(escolhido)
        atual = escolhido

    return rota


def busca_local_2opt(rota_inicial: Sequence[int], matriz: Sequence[Sequence[float]]):
    rota = list(rota_inicial)
    n = len(rota)
    if n < 4:
        return rota, calcular_distancia_total(rota, matriz)

    melhorou = True
    while melhorou:
        melhorou = False
        for i in range(n - 2):
            a = rota[i]
            b = rota[i + 1]
            d_ab = matriz[a][b]
            linha_a = matriz[a]
            linha_b = matriz[b]

            # Evita arestas adjacentes no ciclo: quando i == 0, j não pode ser n - 1
            limite_j = n - 1 if i == 0 else n
            for j in range(i + 2, limite_j):
                c = rota[j]
                prox_j = j + 1 if j + 1 < n else 0
                d = rota[prox_j]

                delta = (linha_a[c] + linha_b[d]) - (d_ab + matriz[c][d])
                if delta < -0.001:
                    # Inversão in-place do trecho [i + 1, j]
                    rota[i + 1 : j + 1] = reversed(rota[i + 1 : j + 1])
                    b = rota[i + 1]
                    d_ab = matriz[a][b]
                    linha_b = matriz[b]
                    melhorou = True

    custo_final = calcular_distancia_total(rota, matriz)
    return rota, custo_final


def grasp_PCV(matriz: Sequence[Sequence[float]], num_iteracoes: int = 50, alpha: float = 0.25, seed: int = 2026, origem: int = 0):
    rng = random.Random(seed)
    melhor_rota: List[int] = []
    melhor_custo = math.inf

    for _ in range(num_iteracoes):
        rota_inicial = construcao_gulosa_aleatorizada(
            matriz=matriz,
            alpha=alpha,
            rng=rng,
            origem=origem,
        )
        rota_refinada, custo_refinado = busca_local_2opt(rota_inicial, matriz)

        if custo_refinado < melhor_custo:
            melhor_custo = custo_refinado
            melhor_rota = rota_refinada

    return melhor_rota, melhor_custo



@dataclass
class ResultadoExperimento:
    n: int
    dist_guloso_km: float
    tempo_guloso_ms: float
    dist_grasp_km: float
    tempo_grasp_ms: float
    reducao_percentual: float
    rota_guloso: List[int]
    rota_grasp: List[int]
    pontos: List[PontoUrbano]


def executar_experimento_instancia(pontos: List[PontoUrbano], matriz: List[List[float]], num_iteracoes: int = 50, alpha: float = 0.25, seed: int = 2026,):
    n = len(pontos)

    t0 = time.perf_counter()
    rota_guloso, dist_guloso = vizinho_mais_proximo(matriz, origem=0)
    t1 = time.perf_counter()

    t2 = time.perf_counter()
    rota_grasp, dist_grasp = grasp_PCV(
        matriz,
        num_iteracoes=num_iteracoes,
        alpha=alpha,
        seed=seed,
        origem=0,
    )
    t3 = time.perf_counter()

    reducao = ((dist_guloso - dist_grasp) / dist_guloso * 100.0) if dist_guloso > 0 else 0.0

    return ResultadoExperimento(
        n=n,
        dist_guloso_km=dist_guloso,
        tempo_guloso_ms=(t1 - t0) * 1000.0,
        dist_grasp_km=dist_grasp,
        tempo_grasp_ms=(t3 - t2) * 1000.0,
        reducao_percentual=reducao,
        rota_guloso=rota_guloso,
        rota_grasp=rota_grasp,
        pontos=pontos,
    )


def formatar_sequencia_rota(rota: Sequence[int], pontos: Sequence[PontoUrbano]):
    linhas = []
    ciclo = list(rota) + [rota[0]]
    for ordem, idx in enumerate(ciclo):
        marcador = "Início/Fim" if ordem in (0, len(ciclo) - 1) else f"Parada {ordem:02d}"
        linhas.append(f"      [{marcador}] ({idx:02d}) {pontos[idx].nome}")
    return "\n".join(linhas)



def imprimir_relatorio(resultados: Sequence[ResultadoExperimento]):
    print(f"{'n':>5} | {'Guloso (km)':>12} | {'T. Guloso (ms)':>14} | {'GRASP+2opt (km)':>15} | {'T. GRASP (ms)':>13} | {'Redução (%)':>11}")
    for res in resultados:
        print(
            f"{res.n:>5d} | "
            f"{res.dist_guloso_km:>12.4f} | "
            f"{res.tempo_guloso_ms:>14.3f} | "
            f"{res.dist_grasp_km:>15.4f} | "
            f"{res.tempo_grasp_ms:>13.3f} | "
            f"{res.reducao_percentual:>10.2f}%"
        )
    if resultados:
        media_reducao = sum(r.reducao_percentual for r in resultados) / len(resultados)
        print(f"Redução percentual média: {media_reducao:.2f}%")

def main(argv: Optional[Sequence[str]] = None):
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    resultados = []
    for n in [10, 25, 50, 100]:
        pontos, matriz = gerar_instancia_russas(n=n)
        resultados.append(
            executar_experimento_instancia(
                pontos=pontos,
                matriz=matriz
            )
        )

    imprimir_relatorio(resultados)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
