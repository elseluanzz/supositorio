#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
UNIVERSIDADE FEDERAL DO CEARÁ (UFC) — CAMPUS DE RUSSAS
Disciplina: Projeto e Análise de Algoritmos (PAA) — Semestre 2026.2
Professor: Caio César
Curso: Ciência da Computação

PROJETO FINAL: Otimização de Rotas Urbanas em Russas-CE
               (Problema do Caixeiro Viajante — TSP)

Integrantes do Grupo:
    - Raul Técio Bezerra Dantas       (Matrícula: 578393)
    - Luiz Gustavo Diogenes Raulino   (Matrícula: 585591)
    - Luanderson Xavier da Silva      (Matrícula: 580246)
================================================================================

1. CONTEXTUALIZAÇÃO DO PROBLEMA
-------------------------------
Em operações reais de logística urbana no município de Russas-CE (entregas de
encomendas, coleta seletiva, abastecimento de comércios ou rotas de serviços),
um veículo parte de um ponto central (depósito/origem), deve visitar exatamente
uma vez um conjunto de n pontos de atendimento espalhados pela malha urbana e
retornar ao ponto inicial minimizando a distância total percorrida.

Esse problema corresponde ao Problema do Caixeiro Viajante Simétrico (TSP —
Traveling Salesperson Problem), um clássico problema de otimização combinatória
pertencente à classe NP-Difícil (NP-Hard).

2. MODELAGEM FORMAL DO PROBLEMA (OTIMIZAÇÃO COMBINATÓRIA)
----------------------------------------------------------
Seja G = (V, E) um grafo completo, não direcionado e ponderado, onde:
    - V = {0, 1, ..., n - 1} é o conjunto de vértices (pontos urbanos em
      Russas-CE), sendo o vértice 0 o depósito/ponto de partida;
    - E = {(i, j) : i, j ∈ V, i != j} é o conjunto de arestas;
    - d_ij >= 0 é o custo (distância geodésica em km, via fórmula de Haversine)
      associado ao deslocamento entre os pontos i e j, com d_ij = d_ji.

Variáveis de Decisão:
    - x_ij ∈ {0, 1}, para todo i, j ∈ V com i != j:
        x_ij = 1, se a rota percorre diretamente o trecho do ponto i ao ponto j;
        x_ij = 0, caso contrário.
    - u_i ∈ {1, 2, ..., n - 1}, para todo i ∈ V \\ {0}:
        variável auxiliar inteira que indica a posição de visita do vértice i
        na rota (formulação Miller-Tucker-Zemlin — MTZ, para evitar subciclos).

Função Objetivo:
    Minimizar a distância total da rota:
        min Z = Σ_{i=0}^{n-1} Σ_{j=0, j!=i}^{n-1} d_ij * x_ij

Restrições:
    (1) Grau de saída (cada ponto é deixado exatamente uma vez):
        Σ_{j=0, j!=i}^{n-1} x_ij = 1,   ∀ i ∈ V

    (2) Grau de entrada (cada ponto é visitado exatamente uma vez):
        Σ_{i=0, i!=j}^{n-1} x_ij = 1,   ∀ j ∈ V

    (3) Eliminação de subciclos (Miller-Tucker-Zemlin — MTZ):
        u_i - u_j + n * x_ij <= n - 1,   ∀ i, j ∈ V \\ {0}, i != j
        1 <= u_i <= n - 1,               ∀ i ∈ V \\ {0}

    (4) Integralidade / domínio binário:
        x_ij ∈ {0, 1},                   ∀ i, j ∈ V, i != j

3. JUSTIFICATIVA DOS MÉTODOS DE RESOLUÇÃO
-----------------------------------------
Como o TSP é NP-Difícil:
    - Força Bruta avalia todas as (n - 1)! / 2 rotas possíveis, resultando em
      complexidade temporal O(n!), o que é computacionalmente inviável mesmo
      para n = 25 (24! ≈ 6,2 × 10^23 permutações).
    - Programação Dinâmica (Algoritmo de Held-Karp) reduz o tempo para
      O(n^2 * 2^n) e exige espaço O(n * 2^n), tornando-se igualmente impraticável
      para n = 25, 50 e 100 devido à explosão exponencial de tempo e memória.

Portanto, adotam-se duas abordagens polinomiais escaláveis estudadas em PAA:
    1) Algoritmo Guloso (Vizinho Mais Próximo — Nearest Neighbor):
       Serve como linha de base determinística rápida, de complexidade O(n^2),
       tomando decisões localmente ótimas a cada passo.
    2) Meta-heurística GRASP (Greedy Randomized Adaptive Search Procedure)
       combinada com Busca Local 2-opt:
       Supera ótimos locais pobres do método guloso puro por meio de múltiplas
       construções guloso-aleatorizadas (Lista Restrita de Candidatos — RCL
       controlada pelo parâmetro α ∈ [0, 1]) seguidas de refinamento local 2-opt
       com avaliação incremental O(1) por troca de par de arestas.

4. INSTRUÇÕES BÁSICAS DE EXECUÇÃO
---------------------------------
Requisitos: Python 3.8+ (utiliza exclusivamente bibliotecas padrão do Python).

Execução padrão (roda os experimentos para n = 10, 25, 50, 100):
    python otimizacao_rotas.py

Execução com parâmetros personalizados:
    python otimizacao_rotas.py --iteracoes 60 --alpha 0.25 --seed 42
    python otimizacao_rotas.py --tamanhos 10 25 50 100 --mostrar-rota
    python otimizacao_rotas.py --arquivo pontos_russas.csv

Parâmetros disponíveis:
    --tamanhos       Lista de tamanhos n das instâncias (padrão: 10 25 50 100)
    --iteracoes      Número K de iterações do GRASP (padrão: 50)
    --alpha          Parâmetro de aleatoriedade da RCL em [0.0, 1.0] (padrão: 0.25)
    --seed           Semente para reprodutibilidade dos experimentos (padrão: 2026)
    --mostrar-rota   Exibe a sequência completa de pontos da rota para n <= 25
    --arquivo        Caminho para arquivo CSV externo (colunas: nome,lat,lon)
"""

import argparse
import csv
import math
import random
import sys
import time
from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple


# ==============================================================================
# CONSTANTES GEOGRÁFICAS DE REFERÊNCIA (RUSSAS - CE)
# ==============================================================================
# Coordenadas de referência obtidas para o município de Russas-CE:
#   - Sede / Centro de Russas-CE: (-4.9393, -37.9786)
#   - Campus da UFC em Russas (Av. Felipe Santiago, 411): (-4.9462, -37.9746)
# Os demais pontos base representam localidades e bairros conhecidos da área
# urbana de Russas-CE para compor a instância inicial (n = 10) e delimitar a
# caixa geográfica de geração das instâncias maiores (n = 25, 50, 100).
RAIO_TERRA_KM = 6371.0088
EPSILON = 1e-9

RUSSAS_LAT_MIN = -4.9620
RUSSAS_LAT_MAX = -4.9220
RUSSAS_LON_MIN = -37.9980
RUSSAS_LON_MAX = -37.9550


@dataclass(frozen=True)
class PontoUrbano:
    """Representa um ponto de entrega/visita na malha urbana de Russas-CE."""

    indice: int
    nome: str
    latitude: float
    longitude: float


# Pontos urbanos base em Russas-CE (n = 10)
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


# ==============================================================================
# GERAÇÃO, CARREGAMENTO DE INSTÂNCIAS E MATRIZ DE DISTÂNCIAS
# ==============================================================================

def distancia_haversine_km(p1: PontoUrbano, p2: PontoUrbano) -> float:
    """
    Calcula a distância geodésica (em quilômetros) entre dois pontos urbanos
    utilizando a fórmula de Haversine.

    Complexidade:
        - Tempo: O(1)
        - Espaço: O(1)
    """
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
    # Proteção numérica contra arredondamento acima de 1.0
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return RAIO_TERRA_KM * c


def construir_matriz_distancias(pontos: Sequence[PontoUrbano]) -> List[List[float]]:
    """
    Constrói a matriz simétrica de distâncias D (n x n) para um conjunto de
    pontos urbanos em Russas-CE.

    Complexidade:
        - Tempo: O(n^2), pois calcula n*(n-1)/2 pares distintos devido à simetria.
        - Espaço: O(n^2) para armazenar a matriz D[n][n].
    """
    n = len(pontos)
    matriz = [[0.0] * n for _ in range(n)]

    for i in range(n):
        for j in range(i + 1, n):
            dist = distancia_haversine_km(pontos[i], pontos[j])
            matriz[i][j] = dist
            matriz[j][i] = dist

    return matriz


def gerar_instancia_russas(n: int, seed: int = 2026) -> Tuple[List[PontoUrbano], List[List[float]]]:
    """
    Gera uma instância urbana de tamanho n em Russas-CE e sua matriz de
    distâncias.

    Para n <= 10, utiliza os pontos de referência reais/nomeados em Russas-CE.
    Para n > 10, mantém os 10 pontos base e gera (n - 10) pontos adicionais de
    forma determinística (controlada por `seed`) dentro dos limites geográficos
    da malha urbana de Russas-CE.

    Complexidade:
        - Tempo: O(n^2), dominado pela construção da matriz de distâncias.
        - Espaço: O(n^2) para a matriz de distâncias e O(n) para os pontos.
    """
    if n < 2:
        raise ValueError("Uma instância do TSP precisa de pelo menos n >= 2 pontos.")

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


def carregar_instancia_csv(caminho_csv: str) -> Tuple[List[PontoUrbano], List[List[float]]]:
    """
    Carrega uma instância do TSP a partir de um arquivo CSV externo com cabeçalho
    (colunas esperadas: nome, latitude, longitude — ou nome, lat, lon).

    Complexidade:
        - Tempo: O(n^2), onde n é o número de linhas válidas no CSV.
        - Espaço: O(n^2) para armazenar a matriz de distâncias.
    """
    pontos: List[PontoUrbano] = []
    with open(caminho_csv, mode="r", encoding="utf-8", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        if leitor.fieldnames is None:
            raise ValueError("Arquivo CSV vazio ou sem cabeçalho.")

        colunas = {c.strip().lower(): c for c in leitor.fieldnames}
        col_nome = colunas.get("nome") or colunas.get("ponto")
        col_lat = colunas.get("latitude") or colunas.get("lat")
        col_lon = colunas.get("longitude") or colunas.get("lon")

        if not (col_lat and col_lon):
            raise ValueError(
                "CSV inválido: informe as colunas 'latitude' (ou 'lat') e "
                "'longitude' (ou 'lon')."
            )

        for idx, linha in enumerate(leitor):
            nome = linha[col_nome].strip() if col_nome and linha.get(col_nome) else f"Ponto {idx}"
            lat = float(linha[col_lat])
            lon = float(linha[col_lon])
            pontos.append(PontoUrbano(indice=idx, nome=nome, latitude=lat, longitude=lon))

    if len(pontos) < 2:
        raise ValueError("O arquivo CSV deve conter pelo menos 2 pontos.")

    matriz = construir_matriz_distancias(pontos)
    return pontos, matriz


# ==============================================================================
# FUNÇÕES AUXILIARES DE AVALIAÇÃO E VALIDAÇÃO DE ROTAS
# ==============================================================================

def calcular_distancia_total(rota: Sequence[int], matriz: Sequence[Sequence[float]]) -> float:
    """
    Calcula o valor da função objetivo Z para um ciclo hamiltoniano representado
    como `rota = [v_0, v_1, ..., v_{n-1}]` (com retorno implícito v_{n-1} -> v_0).

    Complexidade:
        - Tempo: O(n)
        - Espaço: O(1)
    """
    n = len(rota)
    if n < 2:
        return 0.0

    total = 0.0
    for i in range(n - 1):
        total += matriz[rota[i]][rota[i + 1]]
    total += matriz[rota[-1]][rota[0]]
    return total


def validar_rota(rota: Sequence[int], n: int, origem: int = 0) -> bool:
    """
    Verifica se a rota satisfaz todas as restrições do modelo formal:
    inicia no depósito (`origem`), visita todos os n vértices exatamente uma
    vez (grau de entrada e saída = 1 e ausência de subciclos).

    Complexidade:
        - Tempo: O(n)
        - Espaço: O(n)
    """
    if len(rota) != n:
        return False
    if rota[0] != origem:
        return False
    return set(rota) == set(range(n))


# ==============================================================================
# 1. ALGORITMO GULOSO: VIZINHO MAIS PRÓXIMO (NEAREST NEIGHBOR)
# ==============================================================================

def vizinho_mais_proximo(
    matriz: Sequence[Sequence[float]],
    origem: int = 0,
) -> Tuple[List[int], float]:
    """
    Resolve o TSP utilizando a heurística gulosa do Vizinho Mais Próximo.

    Estratégia:
        Parte do vértice `origem` e, em cada um dos (n - 1) passos seguintes,
        seleciona de forma determinística o vértice não visitado de menor
        distância a partir do vértice atual, fechando o ciclo ao retornar à origem.

    Análise de Complexidade:
        - Tempo: O(n^2)
            Em cada passo k ∈ {1, ..., n - 1}, percorre os vértices para localizar
            o candidato não visitado mais próximo em O(n), totalizando
            Σ_{k=1}^{n-1} O(n) = O(n^2).
        - Espaço Auxiliar: O(n)
            Vetor booleano `visitado` de tamanho n e lista `rota` de tamanho n
            (desconsiderando a matriz de distâncias O(n^2) recebida como entrada).
    """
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


# ==============================================================================
# 2. META-HEURÍSTICA GRASP + BUSCA LOCAL 2-OPT
# ==============================================================================

def construcao_gulosa_aleatorizada(
    matriz: Sequence[Sequence[float]],
    alpha: float,
    rng: random.Random,
    origem: int = 0,
) -> List[int]:
    """
    Fase 1 do GRASP: Construção Gulosa Aleatorizada e Adaptativa via Lista
    Restrita de Candidatos (RCL — Restricted Candidate List).

    Para o vértice atual `u`, dados os vértices ainda não visitados C:
        c_min = min_{v ∈ C} d(u, v)
        c_max = max_{v ∈ C} d(u, v)
        limiar = c_min + alpha * (c_max - c_min)
        RCL = { v ∈ C : d(u, v) <= limiar }

    Um candidato é sorteado uniformemente da RCL:
        - alpha = 0.0 -> comportamento puramente guloso (sempre escolhe c_min);
        - alpha = 1.0 -> construção puramente aleatória;
        - alpha ∈ (0, 1) -> equilíbrio entre qualidade gulosa e diversificação.

    Análise de Complexidade:
        - Tempo: O(n^2)
            Em cada uma das (n - 1) inserções, calcula c_min/c_max, filtra a RCL
            e remove o escolhido da lista de não visitados em O(n).
        - Espaço Auxiliar: O(n)
            Para armazenar `nao_visitados`, `rcl` e `rota`.
    """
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

        limiar = c_min + alpha * (c_max - c_min) + EPSILON
        rcl = [v for v in nao_visitados if linha_atual[v] <= limiar]

        escolhido = rng.choice(rcl)
        rota.append(escolhido)
        nao_visitados.remove(escolhido)
        atual = escolhido

    return rota


def busca_local_2opt(
    rota_inicial: Sequence[int],
    matriz: Sequence[Sequence[float]],
) -> Tuple[List[int], float]:
    """
    Fase 2 do GRASP: Busca Local 2-opt (First-Improvement) para TSP simétrico.

    Operação 2-opt:
        Remove duas arestas não adjacentes (r_i, r_{i+1}) e (r_j, r_{(j+1) mod n}),
        com 0 <= i < j < n, j - i >= 2 e (i, j) != (0, n - 1), e reconecta o
        ciclo invertendo o subsegmento rota[i + 1 : j + 1].

        Como a matriz é simétrica (d_uv = d_vu), a variação de custo Δ é
        calculada em O(1):
            Δ = [d(r_i, r_j) + d(r_{i+1}, r_{(j+1) mod n})]
                - [d(r_i, r_{i+1}) + d(r_j, r_{(j+1) mod n})]

        Sempre que Δ < -EPSILON, a inversão é aplicada imediatamente
        (First-Improvement) até atingir um ótimo local 2-ótimo.

    Análise de Complexidade:
        - Tempo por passagem: O(n^2), pois testa até n*(n - 3)/2 pares de
          arestas, com avaliação Δ em O(1) por par.
        - Tempo total da busca local: O(P * n^2), onde P é o número de
          varreduras realizadas até a convergência ao ótimo local.
        - Espaço Auxiliar: O(n) para a cópia da rota e manipulação in-place.
    """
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
                if delta < -EPSILON:
                    # Inversão in-place do trecho [i + 1, j]
                    rota[i + 1 : j + 1] = reversed(rota[i + 1 : j + 1])
                    b = rota[i + 1]
                    d_ab = matriz[a][b]
                    linha_b = matriz[b]
                    melhorou = True

    custo_final = calcular_distancia_total(rota, matriz)
    return rota, custo_final


def grasp_tsp(
    matriz: Sequence[Sequence[float]],
    num_iteracoes: int = 50,
    alpha: float = 0.25,
    seed: int = 2026,
    origem: int = 0,
) -> Tuple[List[int], float]:
    """
    Meta-heurística GRASP (Greedy Randomized Adaptive Search Procedure) com
    busca local 2-opt para o Problema do Caixeiro Viajante.

    Em cada uma das K iterações:
        1) Constrói uma solução viável com aleatoriedade controlada (RCL, α);
        2) Refina a solução até um ótimo local usando Busca Local 2-opt;
        3) Atualiza a melhor solução global encontrada.

    Análise de Complexidade:
        - Tempo: O(K * (n^2 + P * n^2)) = O(K * P * n^2), onde:
            * K = `num_iteracoes`
            * n = número de pontos da instância
            * P = número médio de passagens da busca local 2-opt por iteração.
        - Espaço Auxiliar: O(n) para armazenar a rota corrente e a melhor rota
          global (além de O(n^2) da matriz de distâncias compartilhada).
    """
    if num_iteracoes < 1:
        raise ValueError("O número de iterações do GRASP deve ser >= 1.")
    if not (0.0 <= alpha <= 1.0):
        raise ValueError("O parâmetro alpha deve estar no intervalo [0.0, 1.0].")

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


# ==============================================================================
# EXECUÇÃO DOS EXPERIMENTOS E APRESENTAÇÃO DE RESULTADOS
# ==============================================================================

@dataclass
class ResultadoExperimento:
    """Agrupa as métricas coletadas para uma instância de tamanho n."""

    n: int
    dist_guloso_km: float
    tempo_guloso_ms: float
    dist_grasp_km: float
    tempo_grasp_ms: float
    reducao_percentual: float
    rota_guloso: List[int]
    rota_grasp: List[int]
    pontos: List[PontoUrbano]


def executar_experimento_instancia(
    pontos: List[PontoUrbano],
    matriz: List[List[float]],
    num_iteracoes: int,
    alpha: float,
    seed: int,
) -> ResultadoExperimento:
    """Executa Guloso e GRASP+2-opt sobre uma mesma instância e mede os tempos."""
    n = len(pontos)

    t0 = time.perf_counter()
    rota_guloso, dist_guloso = vizinho_mais_proximo(matriz, origem=0)
    t1 = time.perf_counter()

    t2 = time.perf_counter()
    rota_grasp, dist_grasp = grasp_tsp(
        matriz,
        num_iteracoes=num_iteracoes,
        alpha=alpha,
        seed=seed,
        origem=0,
    )
    t3 = time.perf_counter()

    if not validar_rota(rota_guloso, n, origem=0):
        raise RuntimeError(f"Rota inválida gerada pelo Algoritmo Guloso para n={n}.")
    if not validar_rota(rota_grasp, n, origem=0):
        raise RuntimeError(f"Rota inválida gerada pelo GRASP para n={n}.")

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


def formatar_sequencia_rota(rota: Sequence[int], pontos: Sequence[PontoUrbano]) -> str:
    """Formata a sequência de visita completa (incluindo retorno ao depósito)."""
    linhas = []
    ciclo = list(rota) + [rota[0]]
    for ordem, idx in enumerate(ciclo):
        marcador = "Início/Fim" if ordem in (0, len(ciclo) - 1) else f"Parada {ordem:02d}"
        linhas.append(f"      [{marcador}] ({idx:02d}) {pontos[idx].nome}")
    return "\n".join(linhas)


def imprimir_relatorio(
    resultados: Sequence[ResultadoExperimento],
    num_iteracoes: int,
    alpha: float,
    seed: int,
    mostrar_rota: bool,
) -> None:
    """Exibe os resultados experimentais formatados no terminal."""
    largura = 88
    print("=" * largura)
    print("  UFC CAMPUS DE RUSSAS — PROJETO E ANÁLISE DE ALGORITMOS (PAA 2026.2)")
    print("  Otimização de Rotas Urbanas em Russas-CE (Problema do Caixeiro Viajante)")
    print("  Prof. Caio César | Equipe: Raul (578393), Luiz Gustavo (585591), Luanderson (580246)")
    print("=" * largura)
    print(
        f"Configuração GRASP+2-opt: iterações K={num_iteracoes} | "
        f"alpha={alpha:.2f} | seed={seed} | métrica=Haversine (km)"
    )
    print("-" * largura)
    cabecalho = (
        f"{'n':>5} | {'Guloso (km)':>12} | {'T. Guloso (ms)':>14} | "
        f"{'GRASP+2opt (km)':>15} | {'T. GRASP (ms)':>13} | {'Redução (%)':>11}"
    )
    print(cabecalho)
    print("-" * largura)

    for res in resultados:
        print(
            f"{res.n:>5d} | "
            f"{res.dist_guloso_km:>12.4f} | "
            f"{res.tempo_guloso_ms:>14.3f} | "
            f"{res.dist_grasp_km:>15.4f} | "
            f"{res.tempo_grasp_ms:>13.3f} | "
            f"{res.reducao_percentual:>10.2f}%"
        )

    print("-" * largura)

    if resultados:
        media_reducao = sum(r.reducao_percentual for r in resultados) / len(resultados)
        print(f"Redução percentual média obtida pelo GRASP + 2-opt sobre o Guloso: {media_reducao:.2f}%")

    print("\nResumo de Complexidade Assintótica:")
    print("  • Matriz de distâncias           : Tempo O(n^2)         | Espaço O(n^2)")
    print("  • Guloso (Vizinho Mais Próximo)  : Tempo O(n^2)         | Espaço O(n) auxiliar")
    print("  • GRASP + Busca Local 2-opt      : Tempo O(K * P * n^2) | Espaço O(n) auxiliar")
    print("  • Referência Exata (Força Bruta) : Tempo O(n!)          | Held-Karp: O(n^2 * 2^n)")

    if mostrar_rota:
        for res in resultados:
            if res.n <= 25:
                print("\n" + "=" * largura)
                print(f"Detalhamento das rotas para n = {res.n}:")
                print(f"  1) Rota Gulosa ({res.dist_guloso_km:.4f} km):")
                print(formatar_sequencia_rota(res.rota_guloso, res.pontos))
                print(f"\n  2) Rota GRASP + 2-opt ({res.dist_grasp_km:.4f} km):")
                print(formatar_sequencia_rota(res.rota_grasp, res.pontos))
            else:
                print(
                    f"\n[Aviso] Exibição detalhada da rota omitida para n={res.n} "
                    "(exibida apenas para n <= 25)."
                )
    elif resultados:
        menor = resultados[0]
        if menor.n <= 15:
            print("\nMelhor rota obtida pelo GRASP + 2-opt na instância base (n = "
                  f"{menor.n}, {menor.dist_grasp_km:.4f} km):")
            print(formatar_sequencia_rota(menor.rota_grasp, menor.pontos))

    print("=" * largura)


def parse_argumentos(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    """Configura e interpreta os argumentos de linha de comando."""
    parser = argparse.ArgumentParser(
        description=(
            "PAA 2026.2 (UFC Russas) — Otimização de Rotas Urbanas (TSP) "
            "comparando Algoritmo Guloso (Vizinho Mais Próximo) e GRASP + 2-opt."
        )
    )
    parser.add_argument(
        "--tamanhos",
        type=int,
        nargs="+",
        default=[10, 25, 50, 100],
        help="Tamanhos n das instâncias a executar (padrão: 10 25 50 100).",
    )
    parser.add_argument(
        "--iteracoes",
        type=int,
        default=50,
        help="Número K de iterações da meta-heurística GRASP (padrão: 50).",
    )
    parser.add_argument(
        "--alpha",
        type=float,
        default=0.25,
        help="Parâmetro alpha da RCL no GRASP, entre 0.0 e 1.0 (padrão: 0.25).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=2026,
        help="Semente aleatória para reprodutibilidade (padrão: 2026).",
    )
    parser.add_argument(
        "--mostrar-rota",
        action="store_true",
        help="Exibe a sequência completa de paradas das rotas para n <= 25.",
    )
    parser.add_argument(
        "--arquivo",
        type=str,
        default=None,
        help="Arquivo CSV externo (colunas: nome,latitude,longitude) para teste.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Ponto de entrada principal do script de experimentos."""
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    args = parse_argumentos(argv)
    resultados: List[ResultadoExperimento] = []

    if args.arquivo:
        pontos, matriz = carregar_instancia_csv(args.arquivo)
        resultados.append(
            executar_experimento_instancia(
                pontos=pontos,
                matriz=matriz,
                num_iteracoes=args.iteracoes,
                alpha=args.alpha,
                seed=args.seed,
            )
        )
    else:
        for n in args.tamanhos:
            pontos, matriz = gerar_instancia_russas(n=n, seed=args.seed)
            resultados.append(
                executar_experimento_instancia(
                    pontos=pontos,
                    matriz=matriz,
                    num_iteracoes=args.iteracoes,
                    alpha=args.alpha,
                    seed=args.seed,
                )
            )

    imprimir_relatorio(
        resultados=resultados,
        num_iteracoes=args.iteracoes,
        alpha=args.alpha,
        seed=args.seed,
        mostrar_rota=args.mostrar_rota,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
