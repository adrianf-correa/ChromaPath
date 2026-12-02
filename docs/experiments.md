# Registro de experimentos

Este documento reúne observações feitas durante o desenvolvimento do ChromaPath.
Ele não descreve garantias do programa: os números representam checkpoints do
MVP e podem mudar conforme o pipeline evolui.

As imagens citadas são mantidas apenas no ambiente local porque nem todas
possuem licença de redistribuição.

## Paridade Ubuntu — AOM e EOL isolados, sem alteração de qualidade (14/10/2026)

Somente preparação dos dois bloqueios. Nenhuma nova execução Ubuntu, reinstalação,
mudança de renderer/métrica/candidatos/supersampling, gate científico ou suite
já concluída. Produção e runtime original não foram alterados.

**Dependência:** npm usa @img/sharp-win32-x64@0.35.4 no Windows e
@img/sharp-linux-x64@0.35.4 → @img/sharp-libvips-linux-x64@1.3.3 no Ubuntu.
O Sharp e outras 28 entradas do dicionário são iguais; AOM difere 3.14.1/3.15.0.
AOM é estática no ELF Linux, portanto instalar libaom separada não corrige.
Fonte oficial libaom 3.14.1 e librsvg 2.62.91 consultadas em memória e hashes
fixados em deploy/ubuntu-parity-sources.lock.json (PLANO, não build validada).

**Novo bloqueio operacional demonstrado no fonte:** librsvg 2.62.91 exige
Rust >=1.92.0, cargo-cbuild >=0.10.10; VM conhecida possui Rust 1.90.0. Não
baixar librsvg ou alterar/reinstalar fitter/toolchain. Preflight novo apenas
lista versões já existentes. Se faltar uma compatível, parar para autorização
de toolchain adicional isolada. Ainda é necessário fixar inputs de build:
receita upstream usa nightly flutuante, cargo update --workspace e patch PR.
Não executar seu script bruto/root paths ou declarar build reproduzível pronta.

**EOL:** TAR recebido SHA 711dd52fce364662... comparado diretamente com
referência Windows existente: 357/352 bytes; 5/0 CRLF. Bytes normalizados
somente CRLF→LF, árvore XML/atributos/geometria iguais. Render dos dois arquivos
no MESMO runtime Windows verificado em 1x/4x/8x produziu dimensões/buffers RGB
idênticos. Demonstra representação textual irrelevante nesse caso, não renderer
Linux aprovado. Resultado em ubuntu-vm/newline-parity-20261014.json.

Origem em src/vectorize.py:39/:56: Path.write_text com newline=None permite
tradução de LF para os.linesep na escrita. VTracer fmt usa writeln!, e
simplify_svg_colors só substitui fills. Menor proposta futura: newline='\\n'
nas duas gravações públicas, somente após autorização. **Não aplicada.**
Inventário read-only dos 36 SVGs conferiu hashes históricos atuais: todos
preservados; regeneração hipotética com LF mudaria os **36/36 hashes**.

**Instrumentação preparada:** parity_compare.py observa, sem mutação, os bytes
do pipe e arrays integrados e encerra na primeira diferença. Referências foram
exportadas de arrays/PNGs existentes: 54 observações frozen-simple, 54 medium,
108 heavy; nenhum render/fit Windows novo. Source/input/wrappers/candidatos,
score/ranking/abstenção/SVG serão comparados após alinhamento real.
7 testes novos passaram; suites antigas não repetidas. ZIP suplementar separado,
sem sobrepor a transferência original; preflight manual pendente.

**Conclusão:** EOL explicado, proposta não implementada. AOM tem fonte Linux,
mas bundle completo exato ainda não compilado/testado; não há evidência para
declarar A, B ou impossibilidade C. Primeiro devolver JSON do preflight;
depois resolver autorização/pré-requisitos e congelar inputs do build isolado.
Sem serialização nova, aprovação Linux, deploy, commit ou push.

## Orçamento Web e transporte por faixas — decisão B, rodada encerrada (05/10/2026)

**B — viável com fila, concorrência limitada e orçamento de recursos; não
demonstrado como web síncrona rápida.** A candidata científica permanece
congelada. Não houve mudança de qualidade, supersampling, perturbações, API,
thresholds ou geometria. O modo por faixas continua experimental: o perfil
oracle opt-in ainda usa `full-pipe`; o padrão e a API continuam legados.
Sem commit/push.

### Retomada e conclusão sem duplicar trabalho

Antes da interrupção, o piloto, benchmarks, 24 perfis de memória, testes de
CPU, filas, stress e equivalência fresca 20+66 já estavam concluídos.
Foram reutilizados, não executados novamente. A retomada fechou a suíte
Python após o teste de regressão da comunicação, uma conversão positiva
completa após a correção, a conferência dos hashes e esta documentação.

Evidências: `outputs/backend-investigation/oracle-web-budget/`.
`decision.json` consolida medições e preservação; `postfix-complete-flow.json`
registra a nova conversão completa. Não confundir esta decisão operacional B
com reabertura do gate científico ou da revisão de produto já aprovados.

### Transporte exato, sem promessa de framebuffer constante

A sonda configura `band-pipe` com **128 linhas nativas por faixa** e
`sharp.cache(false)`, iguais em todas as entradas. Mantém o mesmo SVG completo,
canvas, renderer, fatores, fases, origem, fill, ordem e integração por área.
Extrações sequenciais do pipeline completo emitem RGB por stdout com
backpressure; Python consome faixas com halo, mantém o array nativo float64
e libera cada observação após a MSE. Não recorta/reconstrói o SVG por faixa.

No Cubo, a maior grade é 10.038 × 10.038: 100.761.444 pixels. O raw RGB
completo teria **302.284.332 bytes (288,28 MiB)**; o maior buffer RGB retornado
por faixa tem **30.836.736 bytes (29,41 MiB)**. O array nativo float64 retido
tem 37.740.384 bytes (35,99 MiB). Isso elimina o buffer de saída RGB completo,
**não comprova eliminar o canvas interno de Cairo/Sharp**. A estimativa RGBA
384,37 MiB é tamanho teórico, não uma alocação interna medida.

O piloto de seis configurações foi feito antes dos benchmarks: full, full
sem cache e faixas de 64/128/256/512 linhas. Três observações existentes do
Cubo, incluindo 8×, foram verificadas por bytes/bits. Faixas de 128 foram
mantidas como compromisso de infraestrutura, não threshold de seleção.
O piloto inclui overhead de auditoria; seus tempos não são conversões.

### Latência e RAM: comparação pareada de implementação

Mesma máquina Windows/Ryzen 5 5600GT, 6 núcleos físicos/12 lógicos,
aproximadamente 15,9 GiB físicos. Conversões frias, uma por perfil/entrada,
da imagem preparada ao SVG; não incluem upload, HTTP nem pré-processamento
original. A amostra principal mantém exatamente os cinco casos anteriores.
Mickey é um sexto controle complexo, excluído das médias de cinco.

| Entrada | Dimensão | Paths | Candidatos / elegíveis / renders | Full (s) | Faixas (s) | RSS simultâneo faixas (MiB) | Commit máximo Job (MiB) |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: |
| drifting-leaf | 128×96 | 3 | 1 / 14 / 27 | 0,783 | 0,852 | 137,36 | 522,59 |
| Papagaio | 256×256 | 12 | 2 / 81 / 54 | 2,382 | 3,222 | 208,21 | 609,70 |
| thin-neck | 192×192 | 3 | 2 / 25 / 54 | 1,509 | 1,837 | 192,07 | 591,81 |
| seam | 384×384 | 3 | 4 / 10 / 108 | 7,493 | 10,333 | 247,32 | 636,77 |
| Cubo | 1254×1254 | 29 | 4 / 1053 / 108 | 89,523 | 123,477 | 459,05 | 894,12 |
| Mickey (extra) | 524×680 | 31 | 4 / 591 / 108 | 25,227 | 36,866 | 274,97 | 665,55 |

Nos mesmos cinco: média **20,338 → 27,944 s (+37,40%)**, mediana
2,382 → 3,222 s, pior 89,523 → 123,477 s. Pico simultâneo RSS observado
**925,80 → 459,05 MiB (−50,42%)**. Máximos separados Python/Node:
full 188,14/852,39 MiB; faixas 193,55/355,08 MiB. Não somar picos separados.
O commit máximo do Cubo cai de 1.339,99 para 894,12 MiB.

Continuam 351 observações e 10 Nodes (backend + renderer por imagem).
Avaliações do rasterizador aumentam **351 → 1.809** pelas extrações;
não são novos candidatos/perturbações. Escrita raw em disco: zero.
No Cubo por faixas, wall do renderer 59,212 s; CPU amostrada Python/Node
96,375/118,313 s; CPU total autoritativa do Job 214,828 s. Rasterização,
espera no pipe e integração se sobrepõem; não somar como wall disjunto.
O Job é anexado após imports; CPU amostrada e CPU Job têm escopos distintos.

Correlações descritivas nas seis entradas: pixels nativos × tempo r=0,9965;
pixels × RSS r=0,9623; paths × tempo r=0,7592; candidatos/renders × tempo
r=0,6058. Pixels × renders dá r=0,9971. Amostra pequena e variáveis
colineares: não é modelo causal, preditor nem fundamento de limite público.
Cubo e Mickey têm quatro candidatos/108 renders e paths próximos, mas o
Cubo tem ~4,4× mais pixels: quantidade de paths isolada não explica o custo.

### Orçamentos e CPU realmente exercitados

Foram realizados/reutilizados **24 testes limitados: seis entradas × quatro
orçamentos**, usando Windows Job Object sobre o commit agregado dos processos
da conversão. Limite anexado após imports e antes da conversão. Isso **não**
é limite de RSS, cgroup Linux ou orçamento total de uma VM/servidor.

| Commit disponível ao Job | Concluíram | Falharam | Interpretação |
| --- | ---: | ---: | --- |
| 512 MiB | 0/6 | 6/6 | Insuficiente nesta instalação; sem SVG parcial |
| 1 GiB | 6/6 | 0/6 | Motor isolado cabe, folga pequena no pior caso |
| 2 GiB | 6/6 | 0/6 | Folga maior para o motor |
| 4 GiB | 6/6 | 0/6 | Não demonstra ganho de latência apenas por aumentar RAM |

No Cubo sob 1 GiB: 117,635 s, commit 892,45 MiB, folga 131,55 MiB.
Sob 2/4 GiB: 125,239/127,730 s, commit ~894,5 MiB. São execuções únicas,
não evidência de que mais RAM torna a imagem mais lenta. Alguns picos
registrados em falhas excedem o cap em poucos MiB; não descrevê-lo como
teto físico instantâneo infalível. Swap não foi configurado como solução;
hard paging não foi quantificado.

Afinidade em um processador lógico: Cubo 172,505 s; dois lógicos adjacentes
(mask 3, irmãos SMT do mesmo núcleo): 141,541 s. Com dois núcleos físicos
distintos (mask 5) e cap de 2 GiB: Cubo 122,031 s; seam 10,148 s.
Afinidade local não equivale à quota de vCPU de uma hospedagem.

### Defeito de comunicação: causa, correção e validação

Um erro após emitir o cabeçalho da faixa podia escrever uma mensagem de
erro no fluxo esperado como RGB. O worker deixava stdin aberto usando
`process.exitCode=1; break`; o consumidor esperava os bytes faltantes.
No caso thin-neck/512 MiB, houve bloqueio e intervenção manual somente nos
processos do experimento. Os **829,866 s** preservados incluem o tempo até
essa intervenção, **não** latência normal de erro nem timeout do produto.

A correção já feita fecha a entrada e encerra fatalmente:
`process.stdin.destroy(); process.exit(1)`. Uma faixa incompleta agora
resulta em erro explícito/EOF; não há escolha baseada em scores parciais.
O teste sintético antes da correção necessitou watchdog; depois termina
em 0,315 s sem watchdog. O caso real thin-neck/512 MiB, refeito depois,
falha em 1,050 s sem watchdog e sem SVG selecionado. A nova conversão
saudável sem cap, após a correção, percorre **54 renders** e reproduz
fit, registro, scores, pares, decisão e SVG exatos.

O watchdog existe somente no harness, para terminar o Job experimental
inteiro em bloqueio; não cria limite/abstensão/fallback de qualidade no
produto. `manual-interventions.json` preserva o incidente original.
Não convertê-lo retroativamente em “falha graciosa”.

### Fila e concorrência

Modelo experimental FIFO, três chegadas simultâneas (Cubo, seam, papagaio),
processo frio por tarefa. Fila armazena paths/metadata, não rasters 8×.
Coordenador incluído nos picos; não é pool aquecido nem fila implementada
na API. Três workers só foram testados com headroom real da máquina.

| Workers | Tempo do lote (s) | Tarefas/min | RSS simultâneo (MiB) | Commit simultâneo observado (MiB) | Falhas |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 136,541 | 1,318 | 506,22 | 1280,36 | 0 |
| 2 | 128,744 | 1,398 | 511,58 | 1658,36 | 0 |
| 3 | 133,207 | 1,351 | 519,02 | 1990,91 | 0 |

Com um worker, seam/papagaio aguardam 122,871/133,560 s; processamento
122,093/10,296/2,929 s. Com dois, papagaio aguarda 12,736 s e o Cubo
processa em 128,318 s. Com três, esperas <1,05 s, mas processamento
132,777/13,360/4,270 s: menor espera não implica maior throughput.

Stress com **dois Cubos**: processamento 199,069/199,154 s (~61% mais lento
por imagem), lote 200,121 s, 0,600 tarefas/min, RSS 925,73 MiB e commit
simultâneo 2125,69 MiB incluindo coordenador; nenhuma falha. Ganho de
throughput aproximado 1,23× versus serial, não 2×. O lote misto de três
workers não prova segurança para três imagens grandes simultâneas.

### Equivalência, testes e decisão final

- Validação fresca já concluída: **86 inputs (20 + 54 + 12)**, 80 aplicáveis
  e seis não aplicáveis, **5.373 renders novos**. RGB bruto, valores/bits
  integrados, MSE, rankings, pares, abstenções e SVGs exatamente iguais.
- Após a alteração exclusivamente fatal, `error-only-certificate.json`
  confere o arquivo inteiro: todas as instruções do caminho de sucesso e
  demais fontes permanecem iguais. Reutiliza legitimamente os 5.373 renders;
  **não afirma tê-los refeito após essa última alteração**. O fluxo positivo
  e o fluxo de falha foram exercitados separadamente após a correção.
- **256 testes Python passaram, zero skips/falhas**, incluindo sete testes
  desta infraestrutura. **131 Rust + 2 doctests + 1 fitter** já haviam
  passado e foram reutilizados, pois nenhuma fonte Rust mudou.
- **36 SVGs legados regenerados/exatos** na rodada; hashes atuais conferidos.
  19 primitivas científicas, 117 fontes congeladas, 3.479 artefatos protegidos,
  corpus de desenvolvimento/gate e API continuam preservados.

**Decisão B.** Faixas reduzem bastante RAM, com custo real de CPU/latência.
Para planejar a próxima validação de implantação: um worker, fila, orçamento
de **2 GiB para execução** e dois núcleos distintos; considerar **4 GiB**
para dois workers e validar a contenção. São pontos de partida, não mínimos
garantidos de servidor: acrescentar OS/API, verificar Linux/cgroup/quota real
e lembrar que coordenador + um worker excedeu 1 GiB de commit local.
O Cubo (~123 s isolado/~199 s sob contenção) exige processamento assíncrono,
não promessa de resposta instantânea. Não há evidência para A (web rápida
confortável) nem C (abordagem inviável).

Nenhuma fila, cap, timeout, parâmetro público ou ativação foi implantado.
Escolher full versus faixas e a plataforma de implantação é a próxima decisão
operacional, sem modificar a candidata. A linha geométrica não foi reaberta.

## Checkpoint anterior — performance exata do frozen-oracle, decisão B (05/10/2026)

**B — ganho grande, mas ainda caro. Qualidade/correção congeladas.**
O perfil padrão e a API continuam legados. Nenhum candidato, fit, seleção,
perturbação, métrica, threshold, abstensão ou SVG foi alterado. Sem commit/push.

### 1. Profile antes de otimizar

Amostra pré-fixada igual à integração: drifting-leaf-128, papagaio,
thin-neck-192 fase0.5, seam-384 e Cubo. Pequeno/médio/pior caso, escolhas
normal e end/start. Cinco processos separados, 323,818 s no total, incluindo
pré-processamento e observadores. Profile bruto em
`oracle-exact-performance/phase1.json` e `phase1/<caso>/profile.json`.

Cada tabela registra duração inclusiva/exclusiva, chamadas, percentual do
total e custo médio; inclui pré-processamento, backend, elegibilidade,
candidatos/fitter, serialização, I/O Python, subprocessos, integração, MSE,
comparação pareada, SVG escolhido e cleanup. Por render também há
metadata/setup, rasterização, escrita raw, bytes, bandas, fator/fase/origem.
Tempos inclusivos se sobrepõem: não somar percentuais de processos, render
e integração como se fossem etapas disjuntas. A integração do profile inclui
hash diagnóstico do array; o benchmark final não faz esse hash.

Dominantes nos cinco casos:

| Trabalho | Segundos | % do tempo total |
| --- | ---: | ---: |
| Rasterização Node observada | 125,722 | 38,82% |
| Integração Python + hash diagnóstico | 127,016 | 39,22% |
| Bootstrap/ready Node observado | 27,244 | 8,41% |
| Elegibilidade | 4,723 | 1,46% |
| MSE | 3,991 | 1,23% |
| Cleanup | 1,229 | 0,38% |
| I/O Python de arquivos pequenos | 0,863 | 0,27% |
| Criação de candidatos | 0,556 | 0,17% |

No Cubo: 250,140 s; 124,061 s em subprocessos e 112,629 s em integração.
108 observações, 109 inicializações Node contando backend, **2.160**
avaliações por faixa. As 108 rasterizações escrevem **14.275.137.168 bytes**
raw temporários. Na amostra completa: 351 observações, 356 Nodes, 3.456
avaliações por faixa. O renderer fazia novo pipeline/extract por faixa.
Não confundir isso com 3.456 variantes geométricas ou pixels duplicados.

### 2. DAG e trabalho compartilhável

```text
imagem -> preparo -> backend/fit -> candidatos distintos -> 27 wrappers
                                                   -> raster RGB completo
                                                   -> integração nativa
referência RGB [uma por imagem] --------------------> MSE -> comparação -> SVG
engine/config [um por imagem] ----------------------> todos os renders
corpo SVG [um por candidato] -----------------------> transporte dos wrappers
```

Os aliases geométricos já eram eliminados. **Zero chaves de render canônicas
duplicadas**: hash do SVG completo/densidade/fase/origem/config precisam
permanecer distintos. As fases não são removidas nem aproximadas. O engine
e o corpo serializado podem ser compartilhados. As chamadas por faixa
reavaliavam o pipeline: 3.456 → 351 avaliações é redução de infraestrutura,
não de observações. Há 39 arrays nativos repetidos após render na amostra
(controles de origem), mas isso não autoriza pular suas rasterizações.

### 3–6. Experimentos isolados, cache, batching e I/O

Todas as variantes exigiram igualdade de SHA do RGB bruto, igualdade literal
dos arrays integrados, mesmos scores/rankings/pares/abstenções/escolha.
27 condições completas em pequeno/thin-neck/seam; no Cubo, inicialmente
somente três grades representativas de cada candidato. Não usar esses
tempos parciais como benchmark de imagem inteira. Depois houve gate fresco
completo. Testes relevantes foram executados depois de cada variante.

| Variante | Pequeno (s) | thin-neck (s) | seam (s) |
| --- | ---: | ---: | ---: |
| Persistente, faixas/arquivo | 1,174 | 3,711 | 22,006 |
| Mesmo renderer, lote/faixas/arquivo | 0,948 | 2,096 | 14,097 |
| Uma rasterização completa/arquivo, chamadas individuais | 1,088 | 2,463 | 16,211 |
| Lote completo/pipe, integração original | 0,833 | 1,742 | 13,542 |
| Pipe + soma horizontal vetorial exata | 0,685 | 1,158 | 8,320 |

São medidas descritivas com observadores/comparações, não tempos finais
de produção. Modos comparados com a mesma composição real.

Processo vazio, dez repetições: lifecycle antigo médio **0,116735 s**;
persistente startup **0,106776 s**, shutdown **0,009620 s**. A melhoria
não é um Node individual mais rápido, mas deixar de criá-lo a cada frame.
Há um renderer durante toda a avaliação e um Node separado para o backend.

**Cache exato:** pedido repetido idêntico, duas vezes, evitou um dos dois
renders (50% hits), com RGB/native exatos; 0,404 → 0,317 s, cerca de
6,77 MiB retidos. No fluxo canônico, hits e renders evitáveis são **zero**.
Cache raw não foi ativado em produção nem foram retidos centenas de buffers
para buscar um ganho inexistente. Nenhum cache aproximado ou reutilização
presumida de fase/origem.

**Batching:** comando único com jobs em ordem e corpos SVG deduplicados
por bytes; respostas sequenciais com backpressure. Não renderiza candidatos
em paralelo nem guarda todos os arrays nativos. **Pipe:** nenhum SVG de
amostragem/raw de frame precisa ir ao disco. Continua consumindo o canvas
completo, sem recortar/alterar viewport; integração por 64 linhas nativas
mais halo. O backend WASI e artefatos de diagnóstico pequenos permanecem
em arquivos. Cleanup libera frames/handles e o renderer encerra por imagem.

### 7–8. Integração exata e memória

Foi mantido float64. A soma horizontal antes usava o iterator genérico de
`sum(axis=2)`. A implementação vetorial soma os mesmos bytes diretamente
em float64. Para RGB8 e escalas congeladas, toda soma parcial é um inteiro
entre 0 e 2040, exatamente representável. Portanto a ordem não introduz
rounding. Correções fracionárias, soma vertical e divisões são iguais às
originais. Não mudou resolução, downsample, filtro, footprint ou precisão.
`src/oracle/core.py` e suas 19 funções científicas continuam intocados.

Micro fixo: iterator float64 69,850 ms; uint64 72,913 ms e uint16
72,492 ms (rejeitados, sem ganho); adições vetoriais float64 **25,409 ms**,
todos os resultados exatos. Testes adicionais cobriram escalas 1/2/3/4/8/16,
fases não diádicas, padding 1/3, fronteiras de 64 linhas, halos e EOF.
Entrada float nunca é quantizada silenciosamente.

**Trade-off de recursos real:** o renderer materializa um raw completo,
aproximadamente 288 MiB no Cubo 8×. Python mantém faixas/halo e o array nativo
(~36 MiB), não o raw completo nem todas as alternativas. O frame anterior é
liberado antes do próximo. Node mantém o raw atual e buffers/caches internos.

Pico simultâneo foi amostrado na árvore de processos, somando working sets
do mesmo instante a cada ~20 ms; não soma picos separados. Páginas de DLL
compartilhadas podem aparecer nos working sets dos dois processos.
O maior pico antes observado no profile foi **484,67 MiB**; depois
**924,04 MiB**. No benchmark otimizado, componentes máximos separados:
Python **193,18 MiB**, Node **851,64 MiB** — não somá-los para inventar
um pico simultâneo. A redução de CPU/I/O tem custo maior de RAM; não foi
declarada melhoria em todos os recursos ou prontidão para servidor de 1 GiB.

### Validação completa e benchmark final

**20/20 development-out-of-sample + 66/66 gate** processados:
80 aplicáveis, seis não aplicáveis, **5.373 renders novos**. Nenhum pixel,
score ou decisão congelada foi fornecido à produção. As referências foram
usadas somente após cada render para comparação. RGB bruto por SHA e arrays
nativos por igualdade de valores **e de bits**; erro observado zero.
Mesmo backend, registro do subtrecho, fits/controles, aliases, SVGs,
rankings, diferenças pareadas, abstensões e escolha. Cinco trade-offs
aceitos preservados; falhas geométricas antigas não foram reabertas.

Suíte: **249 Python sem skips, 131 Rust + 2 doctests e 1 teste do fitter**.
As funções backend/mapeamento/elegibilidade/candidatos/condições foram
comparadas por AST ao snapshot anterior. Corpus e manifest da candidata
preservados; fluxo legado e API não alterados. 36 SVGs legados regenerados
em pasta nova, comparados à baseline.

Mesma amostra original, um subprocesso frio por perfil/entrada, agora sem
validação concorrente. Conversão apenas; pré-processamento inalterado.
O “antes” é o benchmark histórico (com sua ressalva de concorrência);
profile serial também dá comparação conservadora de aproximadamente 3×.

| Entrada | Legado atual (s) | Oracle antes (s) | Oracle depois (s) |
| --- | ---: | ---: | ---: |
| drifting-leaf-128 | 0,116 | 6,483 | 0,989 |
| Papagaio | 0,120 | 18,763 | 2,742 |
| thin-neck-192-phase0.5 | 0,108 | 13,822 | 1,618 |
| seam-384-phase0 | 0,152 | 45,154 | 7,937 |
| Cubo | 0,556 | 248,575 | 94,160 |
| **Média** | **0,210** | **66,559** | **21,489** |
| **Mediana** | **0,120** | **18,763** | **2,742** |
| **Mínimo** | **0,108** | **6,483** | **0,989** |
| **Máximo / pior (Cubo)** | **0,556** | **248,575** | **94,160** |
| **Node inicializações, total amostra** | **0** | **356** | **10** |
| **Observações/renders, total amostra** | **0** | **351** | **351** |

**Speedup médio 3,097×**, pior caso 2,640×; mediana 6,844×. Nenhuma
perturbação/candidato foi retirada e não há early-exit. Bootstrap e
avaliações repetidas por faixa eram evitáveis. Rasterizar 27 grades por
candidato, ler seus pixels e integrar/avaliar continua sendo custo necessário
do protocolo congelado. Não inferir “custo intrínseco mínimo absoluto”:
outras otimizações exatas podem existir, mas o ganho demonstrado não basta
para anunciar latência web rápida.

**Decisão B:** conservar as otimizações exatas validadas, default legado,
oracle fora da API. Próxima decisão: orçamento de latência/RAM e estratégia
de execução no servidor; qualquer otimização semântica precisa de rodada
explicitamente separada. Não reduzir supersampling/grades/candidatos agora.

Evidências em `outputs/backend-investigation/oracle-exact-performance/`:
before.json, phase1.json, repeated-work.json, variant-*.json e seus testes,
exact-cache.json, numeric-implementation-micro.json, lifecycle/,
validation.json, benchmark.json, final-tests/, preservation.json.
Arquitetura: [oracle-architecture.md](oracle-architecture.md).

## Histórico — integração controlada autorizada (05/10/2026)

**Autorização humana nova:** os cinco trade-offs reais foram classificados
como **A — aceitáveis para o produto**. A integração em src/ foi autorizada,
sem mudança da candidata e sem commit/push. Isso sucede a decisão B do gate;
os manifests e decisões históricos não foram reescritos como se a autorização
já existisse naquela execução.

### Implementação

Novo perfil explícito `use_oracle=True` / `--frozen-oracle`. O legado continua
padrão, e a API web não foi ativada automaticamente. `src/oracle/` concentra
19 funções com AST idêntica à referência, geração/elegibilidade/composição,
27 realizações, integração, MSE e comparação pareada. A sonda futura importa
esse núcleo; sondas históricas permanecem congeladas para comparação.

Sem nova heurística, threshold, candidato, filtro, score, retry ou mudança
geométrica. WASM, fitter Windows x64, Node e engines mantêm as identidades
congeladas; o runtime local é implantado fora de outputs/. Produção não consulta
fits/decisões/corpora salvos. Flags externos de investigação são isolados.

**Dependência estrutural importante:** a candidata aprovada já usava o backend
`local-guard-contact-tip` / `hole-run-relative` / `curve_anchor` /
`curvature-back` / `forward:zero`. Esse perfil inteiro é reproduzido.
Não atribuir ao oracle as diferenças preexistentes desse backend versus o
VTracer stock. Nem promover somente o chooser sobre uma base diferente.

### Paridade e regressões

- **20/20 development-out-of-sample**: backend, elegibilidade, fits/controles,
  aliases, SVGs, 27 scores/rankings, comparação pareada e decisões exatos.
- **66/66 gate classificados**: 60 aplicáveis exatos e seis thin-lines sem
  trecho elegível, mantidos como não aplicáveis. Não são scores fictícios,
  abstenções ou passes artificiais. Wrapper retorna ao legado nesses casos.
- Total **80 aplicáveis**, erro numérico observado **zero**. Fits e seleção
  foram executados novamente pelo código de produção, não lidos do corpus.
- A paridade dos scores reutilizou pixels históricos somente após verificar
  o SVG e wrapper exatos; arrays nativos do gate também têm SHA verificado.
  Scores/decisões foram recalculados, não injetados. Essa distinção fica explícita
  nos artefatos; não alegar 4.158 novos renders nesta integração.
- **324 renders novos** nos quatro controles completos (papagaio, thin-neck
  alvo, seam-384, triple-junction-192 fase0.5), todas as 27 condições.
  Scores, decisões e abstenções continuam exatos.
- Benchmarks e duas execuções CLI acrescentaram conversões completas novas,
  incluindo o Cubo grande e o pré-processamento público. Paridade exata.
  Os seis thin-lines também foram executados pelo wrapper real com a opção
  ligada: retornam SVGs byte-exatos ao legado, sem inventar score/decisão.
- **80/80 aplicáveis**: apenas o comando cúbico elegível pode mudar versus
  a base aprovada; demais paths/comandos/fills/transforms/ordem preservados.
- **36/36 SVGs legados regenerados**, byte-exatos à baseline original.
  No perfil aprovado, os 12 SVGs finais reais diferem do legado pela base
  experimental já existente. Desses, somente cinco mudam entre `normal` e
  o vencedor do oracle: Cubo e detached/unique-detail clean/noisy. São exatamente
  os cinco trade-offs aceitos, não regressões novas.
- Métricas independentes e limites do gate continuam os mesmos porque os SVGs
  escolhidos são exatos às saídas auditadas. Não zerar resíduos anteriormente
  registrados nem declarar arcs-192 ou curved-stroke-384 resolvidos.
- **245 Python** sem skips, **131 Rust + 2 doctests**, mais **1 teste Rust**
  do fitter/observer, todos aprovados. Rust de produção/fitter não foi editado.

### Performance medida, sem otimização

Amostra fixa antes de medir: drifting-leaf-128, papagaio, thin-neck-192 fase0.5,
seam-384 e Cubo. Uma conversão por perfil/entrada em subprocesso frio; mesmo
PNG preparado, custo de conversão separado do pré-processamento inalterado.
Tempo exclui import/startup inicial. Valores descritivos, não SLA nem estimativa
de todo o corpus; algumas medições coincidiram com verificações paralelas.

| Entrada | Legado (s) | Perfil aprovado (s) |
| --- | ---: | ---: |
| drifting-leaf-128 | 0,119 | 6,483 |
| Papagaio OpenMoji | 0,130 | 18,763 |
| thin-neck-192-phase0.5 | 0,121 | 13,822 |
| seam-384-phase0 | 0,148 | 45,154 |
| Cubo mágico | 0,609 | 248,575 |
| **Média** | **0,225** | **66,559** |
| **Pior observado** | **0,609** | **248,575** |

Razão das médias **295,56×**. Pico Python: **227,36 MiB → 478,50 MiB**.
Pico Node observado: **301,94 MiB** (processo distinto; não somar como se fossem
picos simultâneos). Medida Python: peak working set do Windows; Node: RSS
amostrado pelo renderer aprovado. Não mede pico agregado de toda a árvore.
Um canvas raw 8× do Cubo ocupa aproximadamente 288 MiB de disco temporário.
Nenhum ajuste/short-circuit/cache de produção foi introduzido para acelerar.

### Conclusão e evidências

**Integração local controlada aprovada por paridade**, não ativação global
nem declaração de prontidão para web síncrona. Custo elevado e dependência do
runtime congelado estão documentados. O perfil legado permanece padrão.
Qualquer futura otimização, política de ativação ou portabilidade do servidor
precisa de uma rodada própria e autorização; não alterar esta candidata
durante essa decisão.

Evidências: `outputs/backend-investigation/oracle-production-integration/`:
before.json, parity.json, fresh-raster.json, scope-preservation.json,
entrypoint.json, production36.json, performance.json, test-results.json.
Arquitetura/deploy: [oracle-architecture.md](oracle-architecture.md).
Os 119 arquivos originais continuam verificáveis: dois adaptadores src/
possuem alterações autorizadas; os outros 117 ficam exatos. O hash do manifest
da candidata permanece o mesmo. Corpus reservado preservado integralmente.

Sem commit ou push.

## Histórico — gate 54+12 completo, decisão B (05/10/2026)

Rodada exclusivamente de infraestrutura/avaliação. **B — PASSA COM
RESSALVAS**, não autorização de integração. O C operacional de 02/10
permanece no histórico; não era rejeição científica da candidata/MSE.
Não houve tuning, novo candidato, correção de trade-off ou mudança de src/,
Rust, produção, fitter, seleção, métrica, perturbações ou fallback.

### Diagnóstico antes das alterações

O limite era imposto por `sharp::OpenInput`, em
tools/node_modules/sharp/src/common.cc:613–615: comparação das dimensões
do cabeçalho com `limitInputPixels=100000000`, antes da produção dos
pixels/armazenamento/integração. Não houve evidência de falha de RAM.

| Entradas antes bloqueadas | Nativo | 8× sem padding | 8× com pad 3 | Pixels máximos |
| --- | --- | --- | --- | ---: |
| Cubo mágico, small-regions-clean/noisy, robot-clean/noisy | 1254×1254 | 10032×10032 | 10038×10038 | 100761444 |
| vaca | 1371×1147 | 10968×9176 | 10974×9182 | 100763268 |

RGB u8 mínimo ~288,28 MiB; RGBA/Cairo ~384,38 MiB; RGB float64 integral
~2,25 GiB. Estas são estimativas de buffers, não RSS total. Diagnóstico
completo por imagem e por padding em infrastructure-diagnosis.json.

### Execução equivalente e prova pré-gate

O renderer anterior continua intacto. A nova infraestrutura desliga somente
o guard do cabeçalho para os inputs registrados, sem unlimited, novo engine,
filtro, resize ou viewport recortada. Mesmo Sharp/libvips/librsvg/Cairo,
densidade, full canvas, ordem/fill e branco. Faixas são extraídas depois da
abertura do SVG e emitidas para raw temporário próprio; integração por
64 linhas nativas, com halo fracionário, mesmas somas float64/correções de
fase/divisões e mesma MSE. Não houve troca de 8× por 4×.

Prova ANTES dos seis bloqueados: **540 comparações exatamente iguais**,
nos 27 estados 2×/4×/8×, em tips-96-phase0.5, thin-neck-192-phase0.5,
seam-384-phase0, arcs-192-phase0, triple-junction-192-phase0.5 e Mickey.
Pixels RGB, integração nativa, MSE, ranking, diferenças pareadas e
estabilidade/fallback: erro máximo zero. A alocação por blocos da mesma
classificação de paleta também foi conferida contra a função anterior.

Não se afirma memória global estritamente limitada: libvips/Cairo/OS podem
reter caches; o hash raw ainda lê um buffer completo temporariamente e a
validação independente mantém máscaras raster integrais. O framebuffer
float64 de alta resolução não é necessário à integração. Pico observado
de RSS Node na execução: **309,765625 MiB**, não um limite formal.

Antes dos scores novos: candidata SHA256
e4b58f644f84ecf29d480bf1a4ee6e974ef3c6d7047104c7dd84604170c502f5;
preregistration novo SHA256
86c85a3e94b1ce92ce1a8e940a258d9c22029ace5db070f7b09311bc30713fa7.
Registrados configuração, 27 condições, quatro fontes de infraestrutura,
corpus, 36 SVGs, fontes/binários críticos e histórico anterior. A execução
nova fica em outputs/backend-investigation/frozen-oracle-equivalent-gate/.

### Execução limpa completa, não só dos seis faltantes

**66/66 processados/classificados; 60 aplicáveis com 27 condições**:
1.620 realizações de casos, 154 candidatos distintos, **4.158 renders
novos**. Reutilizados somente inputs/definições/SVGs candidatos congelados,
não scores do gate anterior. Os 54 resultados anteriormente avaliáveis,
incluindo auditorias independentes completas, foram reproduzidos exatamente.
Auditorias em paralelo reutilizaram checkpoints válidos, sem repetir fits.

Os seis thin-lines (96/192/384, fases 0/0.5) tiveram ausência de elegibilidade
reconfirmada pelo seletor existente: **not-applicable / no eligible segment**.
Sem score, escolha ou regret fictício; não são falhas, abstenções ou vitórias.

| Estrato | Aplicáveis / N/A | Normal / outra | Abstenções distintas / aliases | Regret zero 4× / 8× |
| --- | --- | --- | --- | --- |
| 54 controlados | 48 / 6 | 37 / 11 | 14 / 8 | 47/48 / 47/48 |
| 12 reais | 12 / 0 | 7 / 5 (start) | 2 / 0 | 12/12 / 10/12 |

Controlados: maior regret 1,3125/0,28125 px²; médias
0,02734375/0,005859375; medianas zero. Único caso:
triple-junction-192-phase0.5, melhoria perdida por fallback, não perda nova
de saída. Reproduzidos: zero aumentos de máximo de borda/cobertura perdida,
três de média/p95, seis de intrusão, um de perímetro grid e três sinais
de componentes raster. Mesmas geometrias/renders preservam a validade dos
testemunhos analíticos anteriores; não repetir nem chamar de certificado
global. Falhas preexistentes de arcs/curved-stroke continuam independentes.

### Todas as 12 reais, sem excluir casos por resultado

Equivalentes a normal da SONDA: Logo, Mickey, small-regions-clean/noisy,
vaca, robot-clean/noisy. Os dois noisy abstêm por indistinção pareada;
start empata área em 4× e melhora somente **0,03125 px² em 8×** em cada
um. Esses dois regrets não foram apagados por tolerância ou declarados
ruído numérico. Reais: média de regret 0/0,0052083333; mediana zero;
máximo 0/0,03125. Mickey conserva o regret secundário >8 de 4/4 pixels,
separado da área cromática principal. Não é intervenção nova de saída.

**Cinco trade-offs locais**, não cinco melhorias incondicionais:

- Cubo: start estável, erro de área -2,1875/-2,015625 px²; falta de vermelho
  -10,6875/-10,640625, excesso +8,5/+8,625. Borda média melhora; p95/máximo,
  contatos, componentes e furos iguais. Curva vermelha path 6/curva 4,
  bbox de controles [766;768,43;809,31;885], mudança aproximada 0,311 px.
- detached-details-clean/noisy e unique-detail-clean/noisy: mesmos valores
  anteriores, exatamente. Área total -0,75/-0,234375 px²; excesso ciano
  +0,875/+0,921875; borda média +0,019037/+0,036770 px, p95 +0,060537 em 4×,
  máximo igual. Curva lateral ciano/azul path 1/curva 18, bbox
  [598,625;385,114;631,679;476,688], mudança ~0,317 px. Contatos/componentes
  de paleta mudam, sem desconexão vetorial nova afirmada. Estes quatro casos
  são correlacionados, não quatro mecanismos independentes.

Quantidade/ordem/fill/atributos dos paths e endpoints foram preservados.
Nenhuma investigação causal ou correção dos trade-offs nesta rodada.
As medidas reais continuam proxies contra raster preparado, sem ground
truth vetorial. Alpha descartado na referência RGB versus achatamento em
branco permanece limitação congelada em Cubo/Mickey. No Cubo, ausência de
cobertura opaca integral do canvas ocorre antes/depois, não falha nova.

### Conclusão, testes e preservação

**B — passa com ressalvas**: infraestrutura resolvida, nenhuma falha de
execução restante, mas trade-offs e resíduos exigem decisão de engenharia
antes de integração. Não é prova universal de generalização nem aprovação
de aplicação conjunta em todos os subtrechos; avalia uma intervenção
pré-registrada por input. Não criou threshold de materialidade ou exceção.

**222 testes Python, 131 Rust e dois doctests passaram; zero skips/falhas.**
119 arquivos críticos, 36/36 SVGs, 3.479 arquivos do corpus reservado,
corpora development e **9.096 arquivos do gate anterior intactos**.
Nenhuma alteração de produção, commit ou push. O gate não voltou a ser
holdout virgem. Os campos históricos dos registros congelados não foram
reescritos; a decisão atual fica separada do C operacional anterior.

Artefatos novos: infrastructure-diagnosis.json, equivalence-proof.json,
preregistration.json, gate-results/review/summary.json, **gate-report.md**,
**gate-decision.json**, recortes gate-choice-view.png, logs de testes e
final-preservation.json. O relatório lista os 66 inputs e deltas de área,
borda, cobertura, contatos e topologia; dados completos em JSON.

Reprodução na raiz ChromaPath, ambiente de dependências/Node congelados:
`python -B -m tools.gate_strip_infrastructure diagnose`, depois `prove`;
`python -B -m tools.equivalent_frozen_gate prepare`, `evaluate`, `review`;
`python -B -m tools.equivalent_gate_report`.
Os checkpoints da NOVA execução permitem retomada sem novos fits/scores
já válidos. A decisão humana explícita é anexada separadamente via
`--finalize`; não é uma regra automática de seleção.

## Gate reservado 54+12 — candidata congelada, abertura e limitações reais (02/10/2026)

Rodada exclusivamente de avaliação, sem correção ou integração. Antes dos
scores foram registrados os 66 inputs exatos, escopo visual dos 12 reais,
119 hashes críticos/configuração da candidata, Node/WASM/fitter/versões,
as 27 perturbações e o critério pareado, 212 testes passando e os 36 hashes
de produção. Candidata SHA256
e4b58f644f84ecf29d480bf1a4ee6e974ef3c6d7047104c7dd84604170c502f5;
registro pré-gate SHA256
1b044072b7bead59bbcdf61b79d77da8426a6fc2be9c2af51b4b8dbb170a9761.

Ferramentas novas são adaptador de localização/manifesto e leitores
diagnósticos de resultados. Chamada das mesmas funções candidatas, MSE,
integração, amostragem e abstenção. Inputs/referências são cópias fora do
corpus protegido; os 66 subtrechos foram registrados antes de fits/scores.
Uma intervenção local pré-declarada por imagem, sem retry ou otimização
conjunta. As 12 reais são logos/mascotes/ilustrações in-scope pelo README,
incluindo as versões ruidosas. Não excluir/substituir casos por resultado.

### Execução completa tentada, avaliação completa não atingida

66/66 tentados; **54/66 avaliáveis**, 1.458 realizações de casos, 134
candidatos distintos avaliados. Seis thin-lines não possuem trecho elegível
pela definição congelada. Seis reais excedem o limite congelado de
100 milhões de pixels em 8×: Cubo, vaca, small-regions-clean/noisy,
robot-clean/noisy. A maior grade pede 100.763.268 pixels. Confirmação
experimental em renderer-limit-proof.json: Input image exceeds pixel limit.
Não alterar limite, redimensionar, renderizar por outra estratégia, aceitar
avaliação parcial como 27 condições ou escolher outro trecho. Indisponíveis
não recebem decisão normal, regret zero ou aprovação fictícia.

### Quantitativos dos avaliáveis

Controlados: 48/54. Escolhas 37 normal / 11 outra; 14 abstenções de variantes
distintas, oito aliases exatos e 26 preferências estáveis. **47/48 regret
zero nas duas escalas**, uma exceção em ambas. Máximo 4×/8×:
1,3125/0,28125 px²; média 0,02734375/0,005859375; mediana zero.
Nenhuma regressão material nova comprovada neste subconjunto, não uma
afirmação de segurança sobre os seis restantes.

Reais: 6/12. Logo e Mickey mantêm normal; detached-details-clean/noisy e
unique-detail-clean/noisy escolhem start, estável. As seis têm regret
cromático zero nas duas escalas; **duas equivalentes, quatro trade-offs
locais, seis bloqueadas/inconclusivas**. Nenhuma melhora ideal comprovada
sem GT; não chamar os quatro casos de quatro vitórias sem ressalva.
Média/mediana/máximo de regret cromático das reais avaliadas: zero.
Global dos 54 avaliáveis: média 0,02430556/0,00520833, medianas zero;
máximos 1,3125/0,28125. Ausentes não entram nesses denominadores.

Sinais numéricos controlados: zero aumentos de máximo de borda ou perda de
cobertura; três aumentos de média/p95, seis de intrusão, um de erro de
perímetro grid e três mudanças de componentes raster. Nos reais: zero
aumentos do máximo/perda da classe alvo, quatro de borda média e mudanças
de contatos/componentes proxy. Sinal numérico não é automaticamente
regressão material; classificações e evidências por caso no relatório.

### Diagnósticos mínimos, nenhuma adaptação

**Abstenção triple-junction-192-phase0.5:** start e both vencem normal nas
27 condições por margem RGB positiva, mas alternam entre si (controles
distintos, diferença start/both ~0,003955 px). Nenhum domina todos; fallback
normal, regret 1,3125/0,28125. Diferença geométrica aproximada normal→start
0,0882 px. Melhoria perdida, não erro novo produzido. Não corrigir fallback.

**Componentes nas triple-junctions phase0 de 96/192/384:** fragmentos de uma
célula 4-conectada continuam ligados vetorialmente em azul. Auditoria
numérica de winding/interseções encontra ligações contínuas sem cruzamento
de contorno nos segmentos examinados. Não afirmar desconexão com base na
grade, nem oferecer certificado formal global. Classificados como sinais
residuais de rasterização/topologia proxy; área melhora/empata, máximo igual.

**Trade-offs controlados:** thin-neck-192-phase0.5 ganha 8,5/8,375 px² de
área total e recupera 9/8,96875 de cobertura, mas adiciona intrusão
0,5/0,59375. inclined-neck-384-phase0.5 ganha 3,9375/4,296875 com intrusão
+2,5/+2,0625; curved-stroke-192-phase0.5 ganha 2,75/1,78125 com intrusão
+3,6875/+3,75. Sem piora do máximo/topologia. Registrar a troca, não apagar
por tolerância. curved-stroke-384-phase0.5 melhora área 32,625/33,75 e máximo
~0,25 px, embora perímetro fundo/azul piore 0,25 só em 8×; contato azul/coral
igual. É resíduo grid. Nenhuma investigação corretiva de arcs/curved foi aberta.

**Trade-off nos quatro robôs reais:** mesma ROI normal/start byte-exact nas
quatro entradas (confirmada em real-proxy-witnesses.json), uma classe de
mecanismo, não quatro mecanismos independentes. start melhora RGB e área
total −0,75/−0,234375, mas excesso da classe ciano +0,875/+0,921875 e borda
média +0,019037/+0,036770 px. Máximos/furos não pioram; componentes da
classe raster aumentam (4×: 769→780; 8×: 1506→1534), não topologia vetorial
certificada. Curva ciano subjacente muda ~0,316902 px, faixa assinada
−15,029509 px². Quadratura com polígonos 65/257/513 amostras por curva mede
1,7252/1,6162/1,6096 px² expostos; maioria encoberta pela camada azul.
Não são valores vetoriais exatos, mas há convergência da exposição local.

Novos pixels da classe ciano: 44 em 4×, 112 em 8×. Winding analítico aponta
branco nos 44 centros originais; depois start aponta ciano em 3/44 (4×) e
40/112 (8×), branco nos demais. Algumas referências preparadas nesses
centros são azul-escuro. Portanto parte é classificação/antialias de borda,
parte é exposição real da cor ciano onde antes dominava branco; não declarar
tudo artefato nem afirmar desconexão sem prova. A variante aproxima RGB ao
mesmo tempo que redistribui cobertura/cor. **Trade-off localizado / possível
piora cromática**, materialidade visual ainda não demonstrada sem GT ideal.
Ordem, fill, âncoras e outros paths permanecem iguais. Sem fit/render/score
novo no diagnóstico e sem veto, threshold ou candidato novo.

**Mickey secundário:** normal domina RGB e área cromática. start reduz
quatro pixels da medida existente max-channel >8, mas aumenta área
25,9375/25,609375 px²; corrige 5/4,515625 e cria 30,9375/30,125 de erros de
classe. Alteração geométrica ~0,564 px numa cúbica do path preto; diagnóstico
salvo gate-secondary-diagnostic.json. Não esconder esse regret secundário,
mas tampouco convertê-lo em regressão do normal mantido. Conversão RGB sem
alpha versus render branco diverge em 20.150 pixels preparados do Mickey
e 1.571.283 do Cubo; protocolo intacto, sem corrigir a referência nesta rodada.

### Decisão e preservação

**C — falha de execução/aprovação do gate completo.** Não é rejeição
científica da MSE RGB; o mérito da generalização completa é inconclusivo
porque 12 entradas ficaram indisponíveis e existem trade-offs locais nas
reais avaliadas. Não emitir A/B sobre dados ausentes, não integrar e não
reparar automaticamente. É necessária decisão explícita sobre viabilidade
da instrumentação/aplicabilidade e a ressalva de composição ciano/azul.
Qualquer revisão autorizada deve ser versionada; o gate já foi aberto,
não volta a ser virgem. Arquivo de congelamento intacto, com indicador
histórico gate_executed=false; nova execução/decisão registrada à parte.

Artefatos em outputs/backend-investigation/frozen-oracle-final-gate/:
registro, manifesto, subarcs-frozen, gate-results/review/summary.json,
**gate-report.md e gate-decision.json**, prova do bloqueio, testemunhas e
crops locais. Novos arquivos tools/frozen_oracle_final_gate.py,
tools/frozen_oracle_gate_report.py, tools/frozen_oracle_real_witnesses.py e
tests/test_frozen_oracle_final_gate.py; os testes novos são independentes
dos corpora ignorados. Testes: **216 Python sem skips, 131 Rust + dois
doctests**, sem falhas. 119 fontes/binários congelados intactos, 36/36 SVGs
e 3.479 arquivos reservados exatos; development original/scope-v2 intactos.
Conferência de produção usou baseline/retidos/fresh já existentes e hash das
fontes, não regeneração. Sem src/, Rust de produção, commit ou push.

## Objetivo dos casos de teste

Cada imagem foi escolhida para revelar um tipo diferente de problema:

| Caso | Problema observado | O que avaliamos |
| --- | --- | --- |
| Vaca | Muitos tons quase iguais e regiões quase pretas | Redução de ruído, cores e artefatos sem destruir contornos |
| Logo Perflex | Logotipo com poucos pixels de altura | Quinas, curvas, diagonais, pontas e traços finos |
| Cubo mágico | Transparência, bordas externas e gradientes | Limpeza de franjas sem simplificar excessivamente as faces |
| Mickey | Muitas cores e uma franja externa totalmente opaca | Remoção adaptativa de fragmentos e preservação dos contornos |
| Robô limpo/ruidoso | Mesmo desenho com resíduos controlados | Remoção de pequenas regiões sem apagar detalhes legítimos |
| Detalhes separados | Três símbolos legítimos e ruído aleatório | Proteção de padrões pequenos afastados do objeto principal |
| Detalhe único | Uma estrela irregular e ruído aleatório | Proteção contextual sem depender de repetição |

## Linha de base do comparador

Em 4 de setembro de 2026, os quatro casos foram processados pelo comparador. A
baseline utiliza a imagem original diretamente na integração com o VTracer, sem
o pré-processamento e a simplificação final de cores do ChromaPath.

| Caso | Baseline: caminhos / cores / tamanho | ChromaPath: caminhos / cores / tamanho | Redução de caminhos | Redução de cores |
| --- | --- | --- | ---: | ---: |
| Vaca | 55 / 47 / 104,1 KB | 43 / 8 / 101,9 KB | 21,8% | 83,0% |
| Logo Perflex | 11 / 10 / 7,6 KB | 11 / 4 / 7,6 KB | 0% | 60,0% |
| Cubo mágico | 424 / 173 / 786,1 KB | 29 / 5 / 138,1 KB | 93,2% | 97,1% |
| Mickey | 131 / 126 / 145,3 KB | 31 / 7 / 84,2 KB | 76,3% | 94,4% |

Menos caminhos e cores normalmente tornam o SVG mais compacto e editável, mas
esses números não comprovam sozinhos uma melhora visual. Toda alteração do
pipeline deve combinar as métricas com a inspeção dos contornos e detalhes.

## Primeira tolerância adaptativa

O limite único de Delta E 8 foi substituído por uma escolha conservadora. O
algoritmo simula tolerâncias de 1 a 12 e procura o início do patamar de cores que
contém a referência já validada. As escolhas foram:

| Caso | Delta E escolhido |
| --- | ---: |
| Cubo mágico | 1 |
| Logo Perflex | 7 |
| Mickey | 7 |
| Vaca | 8 |

Os quatro SVGs adaptativos ficaram idênticos byte por byte aos resultados
anteriormente aprovados com Delta E 8. Isso confirma a ausência de regressão
neste conjunto e permite usar a menor tolerância que preserva a paleta validada.
A referência 8 ainda funciona como uma proteção interna; novos casos serão
necessários para tornar a decisão progressivamente menos dependente dela.

## Vaca

A primeira passagem de pré-processamento reduziu o SVG de 109 para 46 caminhos
e de 100 para 42 cores de preenchimento. O tamanho passou de 137.364 para cerca
de 109.675 bytes.

A normalização protegida das regiões quase pretas reduziu 636 cores interiores
para uma representante predominante. Depois dessa etapa, o SVG ficou com 43
caminhos e 39 cores antes da simplificação final dos preenchimentos. A inspeção
visual também mostrou contornos mais regulares nos olhos e removeu uma pequena
fresta rosa próxima de uma região preta.

Esse caso mostrou que a limpeza de cores deve distinguir interior e borda. Uma
substituição global dos tons escuros corrigiria o preto, mas poderia deformar os
limites das formas.

## Logo Perflex

O pré-processamento de cores não mudou a quantidade de caminhos: tanto a versão
direta quanto a pré-processada produziram 11. Mesmo assim, ambas perderam
qualidade geométrica por causa da baixa resolução da imagem.

Uma ampliação com interpolação Lanczos foi testada e rejeitada. Ela criou 208
caminhos e 158 cores, realçando o antialiasing em vez de reconstruir as formas.

Em seguida, somente o limite de detecção de cantos do VTracer foi alterado de 60
para 45 graus. Essa variação preservou os 11 caminhos, melhorou visualmente as
quinas e reduziu o arquivo de 9.703 para 7.756 bytes. O experimento ajudou a
separar dois problemas diferentes: simplificação de cores e reconstrução de
geometria.

## Cubo mágico

O filtro bilateral foi dispensado automaticamente para preservar os gradientes.
A remoção de 6.867 pixels com alfa entre 1 e 31 limpou a franja externa. Nesse
checkpoint, o SVG passou de 397 para 29 caminhos, de 168 para 12 cores e de
298.725 para 141.429 bytes. O pós-processamento reduziu a paleta final para cinco
cores e preservou um segundo azul perceptualmente diferente.

O caso mostrou que pequenas variações em um gradiente não devem gerar dezenas
de cores, mas diferenças amplas ainda podem representar tons relevantes.

## Mickey

Essa imagem possui várias cores, detalhes finos e uma franja externa formada por
pixels totalmente opacos. Como não havia semitransparência para orientar a
limpeza, o pipeline escolheu uma remoção mínima de regiões mais forte. O SVG foi
reduzido de 135 para 31 caminhos.

A normalização dos preenchimentos muito escuros também removeu tons marrons que
apareciam nos contornos. Esse resultado motivou uma regra distinta para imagens
transparentes grandes, com muitas cores exatas e bordas opacas fragmentadas.

## Robô limpo e ruidoso

Um mascote original foi gerado em duas versões: uma limpa e outra com pequenos
fragmentos isolados e saliências encostadas à silhueta. A baseline da versão
ruidosa produziu 56 caminhos e 54 cores, contra 19 caminhos e 19 cores na
versão limpa.

Quando as bordas comprovam a existência de um fundo opaco uniforme, o pipeline
agora localiza componentes minúsculos afastados do objeto principal. Se pelo
menos oito deles forem removidos, a limpeza mínima do VTracer passa de 4 para
32 pixels e uma abertura morfológica limitada atua somente na silhueta externa.

No caso ruidoso, foram removidos 23 fragmentos isolados, com 3.301 pixels, e
seis saliências do contorno, com 226 pixels. As duas versões terminaram com 17
caminhos, cinco cores e Delta E adaptativo 4. A versão limpa não teve nenhum
pixel removido pela nova regra. A inspeção visual ainda encontrou dois pequenos
degraus na parte superior; eles foram aceitos como limitação conhecida, pois
aumentar a agressividade colocaria curvas legítimas em risco.

## Detalhes legítimos separados

Uma segunda amostra determinística adicionou três losangos amarelos pequenos,
alinhados e separados do objeto principal. A primeira execução removeu os três
como se fossem ruído, mostrando que proximidade com o objeto não basta para
reconhecer detalhes relevantes.

A proteção passou a considerar repetição de cor e tamanho, proximidade entre os
componentes, alinhamento e regularidade do espaçamento. Na versão ruidosa, 14
fragmentos aleatórios e 222 pixels foram removidos, enquanto os três losangos
foram preservados. O limite do VTracer permaneceu em 4 pixels para não apagar os
detalhes protegidos. As versões limpa e ruidosa terminaram com 11 caminhos,
cinco cores e arquivos SVG idênticos byte por byte.

## Detalhe único e irregular

Uma terceira amostra determinística substituiu o padrão repetido por uma única
estrela coral separada do emblema. Na primeira execução, a estrela sobreviveu à
limpeza raster, mas foi apagada quando a detecção de ruído elevou a limpeza do
VTracer para 32 pixels.

O pipeline passou a proteger componentes de tamanho limitado que tenham forma
irregular, estejam dentro da zona visual expandida do objeto principal e
reutilizem uma de suas cores dominantes. A presença dessa evidência mantém a
limpeza do VTracer em quatro pixels. Com a regra, a versão ruidosa removeu 14
fragmentos e 222 pixels, preservou a estrela e produziu um SVG idêntico byte por
byte ao da versão limpa: nove caminhos, quatro cores e Delta E 1.

## Heurísticas atuais

Os valores abaixo são provisórios e existem para que possamos testar hipóteses:

- uma imagem é considerada predominantemente chapada quando pelo menos 85% dos
  pares de pixels vizinhos são idênticos;
- 97% de vizinhos perceptualmente próximos ajudam a distinguir ruído local de
  transições relevantes;
- a franja de transparência só é removida quando pelo menos 95% dos pixels
  visíveis são quase opacos;
- resíduos com alfa de 1 a 31 podem ser descartados quando o perfil de
  transparência permite;
- a simplificação dos preenchimentos do SVG utiliza provisoriamente Delta E 8;
- a limpeza mínima padrão do VTracer é de 4 pixels e pode passar para 16 em
  imagens grandes com uma franja opaca muito fragmentada ou para 32 quando a
  análise de fundo uniforme comprova a presença de vários resíduos isolados;
- a limpeza de saliências externas só é ativada após essa comprovação de ruído,
  com escala proporcional à resolução e limite máximo de 21 pixels.
- três ou mais regiões pequenas, próximas, alinhadas e semelhantes em cor,
  tamanho e espaçamento são protegidas como um padrão intencional; quando essa
  proteção é usada, a limpeza mínima do VTracer permanece em 4 pixels.
- um detalhe pequeno único também pode ser protegido quando sua forma é
  irregular, sua posição pertence à zona visual do objeto e sua cor aparece
  entre as cores dominantes da composição.

Esses números não são configurações solicitadas ao usuário. Eles são decisões
internas que deverão se tornar mais adaptativas conforme novos casos forem
avaliados.

## Aprendizados até aqui

- Reduzir cores e melhorar caminhos são problemas relacionados, mas diferentes.
- Aumentar a resolução não recupera automaticamente a geometria original.
- Transparência baixa e franjas totalmente opacas exigem estratégias distintas.
- Uma mesma regra não deve ser calibrada para funcionar em apenas uma imagem.
- Métricas ajudam a comparar resultados, mas a inspeção visual continua
  necessária durante esta fase do projeto.

## 08/09/2026 — geometria: complexidade não basta

### Hipótese e controle

Aumentar o comprimento dos segmentos ou o ângulo de união das curvas poderia
reduzir complexidade sem prejudicar o desenho. Um ensaio anterior já sugeria
redução de bytes, mas não tinha referência geométrica suficiente para decisão.

Antes de qualquer alteração, o Git estava limpo em `5d57204`; os 25 testes
passaram. O comparador existente rodou sobre os seis arquivos locais e os seis
arquivos públicos, salvando 36 SVGs e seus hashes em
`outputs/geometry-baseline-20260908/`. Nenhum arquivo aprovado foi sobrescrito.

Foi criado um [ensaio reproduzível](geometry.md) com quatro cenas originais,
três resoluções e duas fases subpixel: 24 entradas, seis ajustes, 144 saídas.
Cada alternativa modifica somente um parâmetro. A referência é o desenho SVG
original renderizado, não a saída de outro vetorizador. Foram mantidos backend
0.6.15, modo spline/stacked, precisão de cor 5 e o processamento adaptativo atual.

Parâmetros da versão instalada foram conferidos no stub do pacote e na
[documentação da versão Python 0.6.15](https://pypi.org/project/vtracer/0.6.15/):

| Parâmetro | Referência do ensaio | Avaliação nesta sessão |
| --- | --- | --- |
| `corner_threshold` | 45 (decisão anterior do projeto) | Alternativa 60 |
| `length_threshold` | 4, padrão do backend | Alternativas 6, 8, 10 |
| `splice_threshold` | 45, padrão do backend | Alternativa 60 |
| `max_iterations` | Padrão 10 | Mantido; sem evidência para mudar |
| `path_precision` | Padrão 8 | Mantido; reduzir casas não resolve forma |
| `mode` / `hierarchical` | spline / stacked | Mantidos para isolar o experimento |

Não foram utilizados parâmetros da API nova nem feita migração para VTracer 1.0.

### Medição e resultado

Relatório válido: `outputs/geometry/20260908-final/report.json` (renderização
a 4×). A rodada inicial `20260908-length-sweep` foi descartada porque um
classificador por cor pura confundia antialias azul/branco com coral. Esse
defeito da ferramenta foi corrigido e ganhou teste; não houve alteração no
quantizador de produção. A rodada `20260908-coverage-sweep` antecedeu a adição
da métrica separada de silhueta; use `20260908-final` como referência completa.

| Ajuste | Segmentos totais | Área divergente média (% da imagem) |
| --- | ---: | ---: |
| Atual | 1186 | 0,9865 |
| Comprimento 6 | 1038 | 0,9452 |
| Comprimento 8 | 932 | 0,9134 |
| Comprimento 10 | 880 | 0,8942 |
| Quina 60 | 1229 | 0,9972 |
| União 60 | 1127 | 0,9788 |

Comprimento 10 reduziu segmentos em **25,8%**, com melhora média de área.
Isso não constitui uma melhora universal:

- `arcs-192-phase0`: área divergente caiu de 328,94 para 161,31 px², com
  39 → 31 segmentos e máximo de borda mantido em 1 pixel.
- `arcs-96-phase0`: o desenho inteiro melhorou, mas a área perdida no círculo
  pequeno subiu de 6,31 para 10,31 px². Seu tamanho não deve ser sacrificado
  apenas porque a média do anel maior ficou melhor.
- `seam-384-phase0`: área divergente subiu de 256,94 para 285,06 px²; na
  faixa interna da emenda, 143,88 → 171,06 px². Segmentos: 28 → 27.
- `tips-96-phase0`: o máximo de erro de borda continuou em 2,85 pixels; reduzir
  segmentos de 54 para 36 não corrigiu a imprecisão das pontas rasterizadas.

União 60 é um contraexemplo mais claro à redução indiscriminada de complexidade:
em `seam-96-phase0`, 20 → 19 segmentos, mas área divergente 52,69 → 65,56 px².
A franja coral se estende pelo topo da região azul. A distância máxima por cor
passou de 1,25 para 15,50 pixels, enquanto a silhueta permaneceu exata. Isso
mede extensão de cor indevida, **não** um deslocamento global de 15 pixels.
Essa mudança foi rejeitada como padrão geral. Quina 60 também não demonstrou
vantagem agregada; a decisão anterior de 45 foi preservada.

A conferência `20260908-scale8` repetiu as quatro cenas de 96 pixels/fase zero
com medição a 8× (24 saídas). Confirmou as direções dos problemas locais:
perda do círculo 6,22 → 9,95 px² com comprimento 10; área divergente da emenda
52,75 → 66,00 px² com união 60. O máximo por cor desta última foi 19,38 pixels,
mostrando a sensibilidade de franjas muito finas à grade de medição.

Não houve fresta branca detectada na região interna da emenda em nenhuma das
144 saídas da rodada principal. Isso vale para esta fixture stacked, não é
prova de ausência de frestas em qualquer imagem ou renderizador.

### Instabilidade já existente e próximo alvo

Deslocar a cena `seam` apenas meio pixel já produz uma franja coral nas bordas
externas azuis com os ajustes **atuais**. Em 192 pixels, a área divergente é
137,13 px² na fase zero e 517,81 px² na fase 0,5. A inspeção das renderizações
confirmou a franja. Sua origem ainda não foi isolada entre pré-processamento,
tracing e simplificação de cor. Não atribuir causalidade a uma etapa sem teste.

Os círculos também mudam de complexidade com a fase (39 → 51 segmentos em
192 pixels), mesmo sem mudança da forma ideal. Portanto, resolução ou contagem
de cores sozinhas não justificam uma regra adaptativa de geometria.

### Decisão e regressões

Manter TODOS os parâmetros de produção e o backend. Comprimentos 6–10 continuam
como candidatos de pesquisa, não como regra pronta nem abordagem inteiramente
descartada. Rejeitar união 60 como padrão geral. A entrega desta etapa é a
avaliação controlada com um contraexemplo reproduzível, não uma promessa de
melhoria visual aplicada a todas as imagens.

Após o trabalho, o comparador foi repetido em
`outputs/geometry-regression-20260908/`: **36/36 SVGs idênticos byte por byte**
à baseline, abrangendo Perflex, cubo, Mickey, vaca, robô e detalhes únicos e
repetidos. A suíte passou de 25 para **37 testes**, todos aprovados, incluindo
calibração de distância, lacunas, detalhe ausente, antialias e equivalência do
controle. Não foram alterados `src/`, `main.py`, dependências Python nem as
fixtures antigas. Não houve commit automático, push ou exclusão de arquivos.

## 08/09/2026 — origem da franja subpixel e correções rejeitadas

Retomada a partir do commit limpo `d43d9d0`, com os 37 testes aprovados.
Objetivo: localizar a primeira etapa que introduz coral na borda azul da
fixture `seam`, antes de corrigir cores ou geometria indiscriminadamente.

### Causa localizada por etapas

Foi criado `tools/fringe_experiment.py`: três resoluções, fases 0/0,5 e
faixas externas longe da emenda. Resultado nas seis entradas:

- raster preparado idêntico à entrada;
- traçado direto idêntico ao traçado da imagem preparada;
- SVG preparado idêntico ao SVG final;
- coral externo ausente nos rasters e presente já no traçado, na fase 0,5.

Logo, neste caso, nem o pré-processamento nem a simplificação de cores causam
a franja. Ela nasce no backend. O SVG empilha coral no fundo, branco com um
recorte e a região azul por cima. Na fase 0,5, o azul começa mais para dentro
do que a abertura branca, expondo coral numa borda que era azul/branco.

Área de coral indevido nas três faixas externas, em pixels² da entrada:

| Resolução / fase | Entrada | Preparada | Traçado | Final |
| --- | ---: | ---: | ---: | ---: |
| 96 / 0 | 0 | 0 | 0 | 0 |
| 96 / 0,5 | 0 | 0 | 96,00 | 96,00 |
| 192 / 0 | 0 | 0 | 0 | 0 |
| 192 / 0,5 | 0 | 0 | 183,25 | 183,25 |
| 384 / 0 | 0 | 0 | 0 | 0 |
| 384 / 0,5 | 0 | 0 | 363,38 | 363,38 |

O experimento associa o defeito à filtragem do backend: `filter_speckle` 1,
2 e 4 mantêm a franja, enquanto 0 remove o coral indevido. Isso ainda não
identifica a função interna de Rust responsável, nem prova que a filtragem
explique todos os defeitos geométricos do projeto.

### Alternativas controladas

1. **`layer_difference` 0/4/8:** não removeu a franja.
2. **Precisão de cor 8:** não removeu a franja.
3. **Hierarquia cutout:** não resolveu e introduziu outros desvios; rejeitada
   como troca geral nesta versão.
4. **`filter_speckle=0`:** removeu coral indevido, mas preservou franjas de
   tons intermediários e resíduos. Em 192/fase 0,5, o resultado final passou
   de 3 caminhos/3 cores/1.837 bytes para 154 caminhos/13 cores/11.725 bytes.
   A inspeção mostrou faixa cinza e pequenas manchas na emenda. Não adotar.
5. **Normalização localizada de misturas externas:** troca pixels opacos
   matematicamente intermediários por fundo/cor vizinha de maior cobertura.
   Restrita a fundo exatamente uniforme e cores chapadas próximas; não usa
   cores específicas da fixture. Removeu o coral, mas deformou o contorno.

O quinto candidato foi aplicado às 24 entradas do ensaio, mantendo o mesmo
tracing e comparando sempre com o controle de produção:

| Caso | Área divergente atual → candidato (px²) | Máximo da silhueta atual → candidato (px) |
| --- | ---: | ---: |
| seam 96 / 0,5 | 259,25 → 204,94 | 0,71 → 1,25 |
| seam 192 / 0,5 | 517,81 → 429,69 | 0,71 → 1,25 |
| seam 384 / 0,5 | 1.073,56 → 935,38 | 0,71 → 1,50 |
| diagonals 96 / 0 | 131,44 → 149,75 | 0,75 → 1,25 |
| arcs 192 / 0,5 | 267,19 → 305,19 | 0,90 → 0,90 |

A média de área divergente melhorou de 0,9865% para 0,9393%, mas os segmentos
subiram de 1.186 para 1.287 e houve regressões locais. **Rejeitado como regra
de produção.** O código fica isolado em ferramentas para reprodução da hipótese,
não conectado ao motor. Não reduzir a exigência de contorno para aprová-lo.

Não houve fresta branca na faixa interna da emenda com esse candidato. Medir
apenas coral indevido ou apenas frestas teria aprovado uma solução que deforma
a silhueta; os critérios separados cumpriram seu propósito.

### Reprodutibilidade e proteção

- `outputs/geometry/fringe-final/report.json`: diagnóstico final a 4×.
- `outputs/geometry/fringe-final8/report.json`: conferência a 8×. Nela, a franja
  atual nas fases 0,5 foi 96,00 / 183,66 / 364,55 px²; as conclusões se mantêm.
- `outputs/geometry/exterior-snap-sweep/report.json`: candidato nas 24 entradas.
- `outputs/geometry/fringe-regression-sweep/`: ensaio original repetido; mesmos
  resultados das seis configurações, sem alteração dos SVGs de controle.
- `outputs/geometry-fringe-regression/`: os 36 SVGs antigos permaneceram
  idênticos byte por byte. `src/`, `main.py` e dependências não foram alterados.

Foram acrescentados testes da medição de área/extensão da franja, invariância
de escala, separação de cor legítima/fresta e limites do candidato: **43 testes
aprovados** na suíte completa. A hipótese
de borda não foi promovida a correção: a causa foi localizada e as alternativas
simples foram descartadas com evidência. O próximo passo deve investigar a
filtragem interna do backend fixado, não retunar cores ou aumentar suavização.

## 2026-09-08 — Segmentação interna: causa confirmada, patches rejeitados

### Decisão: categoria B, sem mudança de produção

A causa foi localizada e observada em execução. Duas mudanças pequenas na escolha
do vizinho não atenderam aos critérios de segurança. A versão nova tem um modo que
melhora este defeito específico, mas também falhou nas regressões. **Não manter os
patches como correção, não migrar e não compensar o problema com cores.**

Isso não prova que todo patch pequeno possível falharia. Prova que as duas regras
locais ensaiadas são insuficientes; uma solução segura ainda precisa tratar a
atribuição espacial da faixa, em vez de simplesmente escolher outro destino para
a região inteira. Não iniciar uma fork grande com base só neste experimento.

### Estado, fontes e controle

- Partida limpa no commit `6bc8579`; 43 testes aprovados antes da investigação.
- Baseline novamente produzida em `outputs/geometry/backend-source-baseline/`.
  Mesmo `seam`, tamanhos 96/192/384, fases 0/0,5, render 4×, filtro 4, spline,
  stacked, precisão de cor 5, quina 45, layer 16, comprimento 4, splice 45,
  10 iterações e precisão de coordenadas `None`.
- Fonte exato: sdist do [pacote Python 0.6.15](https://pypi.org/project/vtracer/0.6.15/),
  cujo `cmdapp` é o núcleo Rust **0.6.12**, com **visioncortex 0.8.10** no Cargo.lock.
  Não confundir o número do pacote Python com o comentário do SVG.
- URLs e SHA256 de cada arquivo em `tools/backend_probe/sources.json`. O Cargo.lock
  da sonda fixa todas as suas dependências transitivas nas versões/checksums do
  lock original. Nenhuma consulta a `master` foi usada como fonte equivalente.
- Sonda Rust 1.90.0 compilada para WASI, executada por Node 24.19.0. Sharp 0.35.4 /
  librsvg 2.62.91; Python 3.12.14, Pillow 12.3.0, NumPy 2.5.2, OpenCV 5.0.0.93.
  Cada ensaio registra suas versões. Toolchain e fontes ficam isolados em outputs.
- Com o patch experimental desligado, o SVG da sonda é **byte a byte idêntico ao
  retorno UTF-8 da API nativa nos 24 casos geométricos**, antes da conversão LF/CRLF
  na gravação pelo Windows. Não foi usado um tracer aproximado como controle.

### Caminho concreto dos pixels ao SVG

As referências abaixo são relativas às fontes verificadas, não aos arquivos Python
do ChromaPath. A sonda também salva a imagem segmentada, antes de gerar curvas.

1. `cmdapp/src/python.rs::convert_pixels_to_svg` cria `ColorImage` e passa por
   `construct_config` → `converter.rs::convert` → `Config::into_converter_config`.
   **O filtro é elevado ao quadrado: 4 significa área 16**, não quatro pixels.
2. `converter.rs::color_image_to_svg` aplica keying de transparência quando cabível
   e chama `color_clusters::Runner`. No caso seam, todos os pixels são opacos.
3. `runner.rs::Runner::builder` configura as funções `same`, `diff`, `deepen` e
   `hollow`. `BuilderImpl::stage_1` agrupa pixels com a comparação RGB quantizada.
   `prepare_stage_2` inicializa médias/resíduos e ordena regiões por área.
4. `builder.rs::BuilderImpl::stage_2` obtém adjacências de quatro vizinhos via
   `Cluster::neighbours_internal`, calcula `runner.rs::color_diff` (**distância
   RGB L1, não Delta E**) e ordena os candidatos por diferença/ID. O primeiro é
   escolhido como destino. A decisão não considera a extensão da fronteira comum.
5. A função `runner.rs::patch_good` decide se uma região pode sobreviver como
   camada. Exige `good_min_area < area < good_max_area`. Com filtro positivo,
   exige também `perimeter < area`. O perímetro é o número de pixels de borda da
   máscara binária, não comprimento vetorial. **Uma faixa de um pixel de espessura
   tem perímetro igual à área e é rejeitada mesmo tendo centenas de pixels.**
   Ainda é necessário que a diferença ao vizinho ultrapasse `deepen_diff`.
6. Quando `deepen=false`, `merge_cluster_into` transfere `residue_sum` ao destino
   e chama `combine_clusters`: reatribui todos os `cluster_indices`, transfere
   todos os índices dos pixels e agrega soma de cores/retângulo. A origem fica
   vazia. Seus pixels não viram transparência: **o vizinho escolhido os herda**.
   Isso muda área, média e adjacências das próximas decisões.
7. Quando `deepen=true`, a região é registrada em `clusters_output` e preservada
   como camada, mesmo sendo agregada ao ancestral por `combine_clusters_clone`.
   `hollow` registra os índices dos furos quando existe só um vizinho.
8. `color_image_to_svg` percorre `clusters_output` em ordem inversa.
   `Cluster::to_compound_path` cria a máscara com `to_image_with_hole(..., false)`,
   extrai componentes/contornos e ajusta as curvas. `SvgFile` usa `residue_color`
   como preenchimento. O empilhamento mostra o coral onde a faixa já foi absorvida;
   ele não inventa essa atribuição durante a serialização.

### Evidência observada: a região longa é realmente fundida

Em `seam-192-phase0.5`, acompanhamos o pixel `(20,40)`, índice 7700. Logs completos:
`outputs/backend-investigation/geometry-v1/seam-192-phase0.5/control.jsonl`.

| Origem | Área / perímetro | Cor média | Destino | Decisão |
| --- | ---: | --- | --- | --- |
| 555 | 1 / 1 | `#899EB4` | 499, mesma cor | merge sem camada |
| 196 | 75 / 75 | `#899DB3` | 499, então com 229 pixels | merge sem camada |
| 499 | 304 / 304 | `#899EB4` | 502, com 304 pixels, `#BC827E` | merge sem camada |
| 502 | 608 / 608 | `#A29099` | 426, com 11.406 pixels, `#EE6448` | merge sem camada |
| 348, azul | 11.395 / 451 | `#143D68` | ancestral 426 | preservado como camada |

No merge 499→502, as diferenças ordenadas são 133 para 502, 267 para o coral
426 e 290 para branco/azul. Depois da fusão das faixas, 502→426 tem diferenças
201 para coral, 274 para azul e 306 para branco. A média e a nova adjacência
propagam a atribuição incorreta. A camada coral final tem resíduo `#EA674C`.

Hipótese confirmada: **quando faixas finas antialiased de fronteiras diferentes
se tornam uma região comum, a rejeição de regiões finas impede que sobrevivam
como camadas; a seleção global por cor transfere a faixa inteira a um vizinho,
cuja área passa a alcançar bordas que deveriam pertencer ao azul/branco.**

Na imagem segmentada, antes do ajuste de curvas, já existem 192 px² de coral
indevido nas ROIs externas; após o tracing, a medida é 183,25 px². Entrada e
pré-processamento continuam iguais. Não é só suavização ou pós-processamento.

### Dois patches mínimos, uma variável por experimento

O patch pequeno fica em `tools/backend_probe/visioncortex-0.8.10-experiment.patch`,
aplicado somente à fonte ignorada em outputs. As duas opções são mutuamente
exclusivas e não mudam `patch_good`, filtro, Delta E ou parâmetros das curvas.

- `solid-neighbour`: para uma faixa fina cujo vizinho mais próximo também é fino,
  prefere o sólido mais próximo quando há ao menos dois sólidos. Mantém merges
  de cor idêntica. **Insuficiente:** o coral ainda pode ser o sólido de menor
  distância global; a maior parte da franja permanece.
- `boundary-contact`: para faixa fina e distância não nula, prefere o vizinho com
  maior contato de quatro vizinhos. **Rejeitado:** reduz a franja, mas não a zera
  e muda a propriedade de pontas/diagonais. Também altera o resíduo branco.

Área de coral indevido, em px² da entrada, medida nas mesmas ROIs a 4×:

| Tamanho, fase 0,5 | Controle | Sólido | Contato | Alpha tradicional | Alpha watershed |
| --- | ---: | ---: | ---: | ---: | ---: |
| 96 | 96,000 | 81,000 | 4,438 | 96,000 | 0 |
| 192 | 183,250 | 162,000 | 8,875 | 183,250 | 0 |
| 384 | 363,375 | 326,375 | 17,750 | 363,375 | 0 |

Nas três fases zero, todas as opções têm zero de coral externo. Isso, sozinho,
não significa geometria correta. Em `tips-96-phase0.5`, o patch por contato
piora o máximo da silhueta de **2,828 para 6 px**. Há aumento desse máximo em
13/24 casos. Em 192/fase0,5, controle e dois patches continuam com **3 paths e
3 cores**, apesar das geometrias diferentes: contagens não detectariam o defeito.

### Versão nova: melhora específica, não uma migração aprovada

Foi testada a wheel oficial Windows x64 **1.0.0a3**, com núcleo Rust
**1.0.0-alpha.3** e visioncortex **0.9.1**, em outro processo Python. Fontes,
wheel e SHA256 estão no mesmo manifesto; requirements e ambiente do produto
permaneceram intactos.

O [release 1.0.0-alpha.3](https://github.com/visioncortex/vtracer/releases/tag/1.0.0-alpha.3)
registra uma correção de filamentos no watershed. Ela não é uma correção do
`color-cluster` tradicional. Inspecionamos o fonte distribuído: no modo clássico,
`frontend/color_cluster.rs::ColorClusterFrontend::prepare` configura o mesmo
Runner, `patch_good` mantém a rejeição por perímetro e `stage_2` continua escolhendo
o vizinho por diferença RGB antes de agregar toda a região. Isso explica por que
a franja medida ficou exatamente igual nas seis fixtures.

O novo `frontend/watershed.rs` implementa outra segmentação:
`WatershedHierarchy::build` constrói a hierarquia do grafo de pixels;
`cut` corta por persistência, chama `snap_boundaries`, reconstrói adjacências e
usa `absorb_small`. `snap_boundaries` reatribui **pixels de fronteira** com base
nos flancos locais e chama `absorb_fragments` para fragmentos desconectados.
Não equivale a trocar duas linhas no clusterizador antigo.

Os dois modos foram executados com quinas 45, filtro 4, spline/stacked e sem nova
otimização ou simplificação de curvas. No watershed, `detail=128` é o padrão do
novo frontend, sem equivalência direta com `color_precision=5`. Não retunamos
nenhum desses valores. O pós-processamento ChromaPath é o mesmo; nas seis seams,
as medidas de franja **bruta e final são iguais**, portanto o coral não foi
escondido pela simplificação de cores.

Resultados e limites:

- Watershed zera o coral indevido nas seis seams e não cria fresta branca na ROI
  interna da emenda. Entretanto, mantém faixas intermediárias visíveis na borda;
  zero coral não significa eliminação de todos os resíduos geométricos/cromáticos.
- Em 192/fase0,5, passa de 3 paths/3 fills/1.837 bytes para **17/7/5.580**. Alguns
  fills pertencem a ancestrais sobrepostos: contagem de fills não é contagem de
  tons visíveis. A inspeção visual também confirmou faixas intermediárias.
- Nas 24 geometrias, a área de divergência aumenta em **11 casos**. O máximo da
  silhueta aumenta em 2: arcs-384/fase0,5 (0,901→1,031 px) e diagonals-96/fase0
  (0,750→1,118 px). Não reduzir os critérios para aprovar essa troca.
- Repetidos os 12 casos anteriores. Modo clássico alpha: mesmas contagens e
  nenhuma diferença RGB maior que 8; 8 renders exatamente iguais e 4 com
  diferenças muito pequenas de rasterização/serialização. Não afirmar identidade
  byte a byte entre versões diferentes.
- Watershed: cubo 29→36 paths, Perflex 11→36, Mickey 31→33, vaca 43→36. Mais
  importante, no cubo o RGBA `(0,0,0,0)` do fundo preparado vira **preto opaco**,
  enquanto o controle renderizado sobre branco é branco. A implementação
  watershed não aplica o keying de transparência do frontend clássico.
- Losangos repetidos e estrela única seguem presentes; os respectivos pares
  limpo/ruidoso produzem SVGs idênticos entre si no watershed, mas com mudança de
  cores/contornos em relação ao controle. No robô, o novo modo produz 36 paths/12
  fills no limpo e 22/6 no ruidoso, contra 17/5 nos dois controles. Igualdade de
  contagens no controle não implica que esses dois SVGs antigos sejam idênticos.
- As diferenças de imagens reais medem mudança, não fidelidade: não temos
  referência vetorial exata para elas. A perda de transparência, por outro lado,
  é uma regressão objetiva e suficiente para bloquear migração automática.

### Teste e reprodutibilidade

`tools/check_backend_fringe.py` verifica ocupação de coral nas ROIs e rejeita
resultados sem uma das regiões principais. Executado contra as rasterizações
de 192/fase0,5: **controle falha (exit 1, 183,25 px²); watershed passa (exit 0)**.
É um critério específico da franja, não aprovação global do backend novo.

Quatro testes adicionais em `tests/test_backend_fringe.py` verificam a aprovação
do caso limpo, detecção de faixa longa sem mudar a paleta, rejeição de regiões
apagadas e detecção de um único pixel na grade 4×. **47 testes passaram** na suíte
completa. Nenhuma falha conhecida foi disfarçada de correção de produção.

Artefatos desta sessão (outputs ignorados; scripts e patch versionáveis):

- `outputs/backend-investigation/geometry-v1/report.json`: 24 casos, controle
  original, candidatos, logs e máscaras antes das curvas.
- `outputs/backend-investigation/alpha3-final/report.json`: mesmos 24 casos na
  alpha, dois frontends, incluindo comparação da franja bruta/final.
- `outputs/backend-investigation/regressions-control/report.json`: 12 casos e
  **36 SVGs de produção novamente idênticos byte a byte à baseline anterior**.
- `outputs/backend-investigation/regressions-alpha3/report.json`: comparação
  de renders, contagens e limpeza/detalhes nas duas opções da alpha.
- [Instruções completas da sonda](../tools/backend_probe/README.md): fontes
  verificadas, compilação isolada, logs, ensaios e comandos do teste vermelho/verde.

`src/`, `main.py`, `requirements.txt` e os parâmetros do produto não foram
alterados. Não houve commit nem push automático. Próxima investigação: formular
uma atribuição **local** da faixa fina, com teste de topologia e cobertura, antes
de permitir sua absorção global; não repetir os dois seletores já rejeitados.

## 2026-09-08 — Divisão espacial antes do merge: viável parcialmente, não aprovada

### Escopo e hipótese

Retomada a partir de `5406242`, com árvore limpa e 47 testes aprovados. Nesta
rodada não foram revisitados outros backends, Delta E, simplificação de cores
nem os dois seletores globais já rejeitados. O pré/pós-processamento e todos os
parâmetros de produção permaneceram iguais.

Hipótese: **se uma faixa rejeitada tocar vizinhos diferentes em trechos diferentes,
uma propagação restrita à própria faixa pode repartir seus pixels entre destinos
locais, impedindo que o coral herde uma borda distante.** Não basta trocar o único
destino do merge: é preciso transferir subconjuntos diferentes de pixels.

Implementação experimental adicional:
`tools/backend_probe/visioncortex-0.8.10-local-split.patch`, aplicado depois do patch
de instrumentação anterior. O pacote Python instalado continua intacto. A fonte
foi reconstruída offline e comparada com a usada na compilação.

### Operação implementada e limites de segurança

Em `BuilderImpl::stage_2`, **depois da decisão original de rejeição** (`!deepen`)
e antes de `merge_cluster_into`, a sonda chama `local_partition`. Ela só considera:

- região fina com pelo menos dois pixels, perímetro igual à área e diferença não
  nula ao vizinho original; filtro zero não ativa o experimento;
- região folha, sem camadas filhas/furos registrados, com todos os seus pixels
  ainda ativos e soma residual igual à soma total;
- pelo menos dois vizinhos sólidos, com área não inferior à origem. Essa restrição
  mantém a fila crescente de áreas válida, mas limita a generalidade da proposta.

Pixels da faixa que tocam um destino por quatro vizinhos são sementes. Uma fila
de prioridade propaga cada destino **somente por pixels da origem**. Agrupam-se
os pixels pelo destino vencedor; cada grupo pode conter trechos separados, mas
cada trecho precisa se ligar ao destino por um caminho de quatro vizinhos.
Se faltar uma semente acessível para qualquer pixel, volta-se ao merge original,
sem aplicar uma partição parcial.

Uma segunda busca verifica a ligação de cada pixel ao destino. A transferência
confere a contagem total, atualiza índices, somas/resíduos, retângulos e fila de
áreas dos destinos, depois esvazia a origem. Não cria camadas extras, não deixa
pixels sem dono e não altera `patch_good` ou os limites de speckles.

**Limite importante:** ligação de cada trecho ao destino não prova conectividade
do desenho final. Uma ponte legítima pode ser entregue ao fundo e deixar de unir
dois lobos de uma forma. Isso foi observado, não apenas levantado como risco.

### Critérios comparados

| Variante | Critério local | Aplicação |
| --- | --- | --- |
| Controle | região inteira para o vizinho escolhido pelo backend | original |
| `geodesic` | menor distância dentro da faixa a uma semente adjacente | toda folha elegível |
| `contact` | mesma distância; desempate por contato da semente em janela 3×3 | toda folha elegível |
| `long` | geodésico | apenas área maior que `filter_speckle²` |

Depois dos critérios geométricos, os empates usam a diferença RGB/ID já utilizada
pelo backend. Não há nova tolerância de cor, pintura de borda, exceção por nome
ou mudança de parâmetros de traçado. O corte de `long` é o próprio limite de
speckles existente (16 na fixture), não um limiar ajustado à imagem.

No caso 192/fase0,5, `long` fez cinco operações. Exemplos dos logs:

- região 273, 76 pixels → branco 2: 1, azul 348: 1, coral 426: 74;
- região 499, 229 pixels → branco 2: 228, coral 426: 1.

A cadeia antiga 499→502→426 deixa de transferir toda a faixa externa ao coral.
Os IDs/tamanhos mudam durante o ensaio porque as primeiras repartições já mudam
as fusões seguintes; não comparar IDs como se o estado ainda fosse o controle.

### Franja: resultado antes e depois das curvas

Nas seis seams, os três candidatos zeraram o coral indevido **no mapa segmentado**.
Todos os 42 casos controlados (24 antigos + 18 novos) mantiveram cobertura raster
completa. Entretanto, o SVG spline não passou no teste final da franja:

| Tamanho, fase 0,5 | Controle SVG | Geodésico SVG | Contato SVG | Conservador SVG |
| --- | ---: | ---: | ---: | ---: |
| 96 | 96,0000 | 0 | 0 | 5,0625 |
| 192 | 183,2500 | 10,0625 | 10,3750 | 10,0625 |
| 384 | 363,3750 | 20,1250 | 20,6250 | 20,1250 |

Unidade: px² da entrada, nas mesmas ROIs externas, render a 4×. Nas fases zero,
a franja medida é zero em todas as opções. A opção conservadora reduz cerca de
95% do coral externo nas fases fracionárias, mas não atende ao critério de zero.

Para separar partição de ajuste de curvas, foi feita uma **ablação diagnóstica**:
`tools/local_split_contours.py` gera contorno pixel e spline da mesma partição
`local-long`. As seis máscaras RGBA são idênticas entre os dois modos. Contornos
pixel dão zero nas seis ROIs; splines dão 5,0625 / 10,0625 / 20,125 nas fases 0,5.
Isso localiza o coral residual desta tentativa na conversão da máscara em curvas
e no empilhamento resultante. Não foi adotado modo pixel como correção, nem
retunada a suavização. Há pequenos componentes visuais adicionais após as curvas.

O controle cria um falso anel coral ao redor do azul: sua máscara tem um furo
que a referência não tem. Remover esse falso furo é melhoria, não regressão de
topologia. O gate usa a referência conhecida para fazer essa distinção.

### Pontas, diagonais, curvas e contraexemplos

O ensaio inclui os 24 casos geométricos anteriores e três novas cenas próprias
em 96/192/384, fases 0/0,5: linhas finas de larguras diferentes, dois lobos unidos
por um pescoço fino e uma junção de três regiões. Fontes vetoriais reproduzíveis
em `tools/local_split_fixtures.py`; nenhuma imagem privada é necessária para elas.

- **Melhor equilíbrio: `long`.** Seus 12 SVGs de pontas/diagonais são exatamente
  iguais ao controle. Nos 24 casos antigos, só arcs-192/fase0 aumenta o máximo
  da silhueta, de 1,000 para 1,031 px. Há outras diferenças de área em curvas.
- Geodésico amplo piora o máximo da silhueta em 14/24 casos; contato, em 16/24.
  Em tips-192/fase0,5, os máximos são 2,5 px no controle, 4,257 no geodésico,
  5,006 no contato e 2,5 no conservador. Contato 3×3 não se mostrou superior.
- **Regressão decisiva em thin-neck-96/fase0:** todos os candidatos retiram a
  ponte azul. O controle e a referência têm uma região conectada; os candidatos
  têm duas. Na ROI da ponte, área descoberta passa de 0 para **21 px²**. No
  conservador, o máximo da silhueta passa de 0,901 para **11,045 px**.
- Em thin-lines-384/fase0,5, o conservador perde cobertura das linhas de 2 e 4
  unidades da referência: 291 e 295 px² descobertos, respectivamente, contra
  zero no controle dessas ROIs. O máximo da silhueta passa de 0,707 para 1,5 px.
- Algumas linhas ainda menores já eram apagadas pelo controle; isso é uma
  limitação anterior, não um sucesso do candidato nem uma nova regressão.
- As junções melhoram em área total de diferença em vários casos, mas têm
  regressões locais de cobertura/componentes. Uma média global menor não aprova
  a solução se uma ponte, um detalhe ou uma junção piorar.

O gate geométrico reprovou geodésico em 28/42 casos, contato em 31/42 e conservador
em 11/42. Os motivos incluem franja residual, silhueta, topologia e cobertura
local; não são simplesmente contagens de paths/cores.

### Imagens anteriores e controle de produção

Repetidos os 12 inputs antigos com os três candidatos, além do controle da sonda.
Os **36 SVGs de produção foram regenerados e continuam byte a byte iguais à
baseline**. A sonda desligada também equivale à API nativa nos 24+18+12 inputs.

No conservador:

- Mickey, mascotes ruidosos, losangos repetidos e estrela única têm renders
  exatamente iguais aos respectivos controles;
- os pares limpo/ruidoso de losangos e estrela preservam seus detalhes; não
  reapareceram resíduos visíveis nesses casos;
- cubo mantém 29 paths/5 fills, mas 4.454 pixels do render mudam mais que 8 em
  algum canal; Perflex passa de 11 para 10 paths e muda 139 pixels nesse critério;
- os mascotes limpos mudam 4.520 pixels nesse critério, apesar de manter 17/5;
- **vaca passa de 43 para 48 paths, mantendo 8 fills; seus contornos finos claros
  ficam fragmentados**, confirmado por inspeção visual. São 9.394 pixels com
  diferença maior que 8. É uma regressão de detalhe, não somente de tamanho;
- não mudou a máscara de pixels cobertos/transparentes da sonda nos 36 resultados
  experimentais. O canal alpha médio de alguns clusters do cubo muda (719 pixels
  no conservador), mas não cruza zero; a serialização SVG usa fill RGB e não esse
  alpha médio. Não confundir igualdade de cobertura com igualdade de todos os
  valores do canal alpha.

Não há ground truth vetorial para os samples locais: diferenças RGB medem mudança,
não fidelidade. A ponte perdida, as linhas descobertas e o contorno fragmentado
são evidências específicas de regressão, além dessas contagens.

### Testes, reprodução e decisão

**55 testes aprovados, incluindo três integrações com Rust/Node.** Sem as
variáveis opcionais, esses três testes são marcados como ignorados. Os novos
testes verificam cobertura, ligação ao destino, topologia, detecção da ponte
perdida, controle nativo exato e inatividade da partição com speckle zero.

`tools.local_split_acceptance` é o gate separado de aprovação dos candidatos:
**continua vermelho (exit 1)**. Suíte de ferramentas verde não significa patch
aprovado. Em especial, o teste de segmentação passa enquanto a aceitação do SVG
e dos detalhes falha. Nenhum resultado parcial foi promovido ao produto.

Artefatos em `outputs/backend-investigation/`:

- `local-geometry-final/report.json`: 24 controles/candidatos, logs, máscaras,
  topologia, ROIs e renders 4×;
- `local-counterexamples-final/report.json`: 18 contraexemplos, mesma comparação;
- `local-regressions-final/report.json`: 12 casos reais/anteriores e 36 SVGs de
  produção verificados; rasterizações para inspeção lado a lado;
- `local-contours-final/report.json`: máscaras iguais, contorno pixel versus
  spline, comprovando a origem do resíduo posterior;
- `local-source-check/`: aplicação offline dos dois patches, fonte reproduzido;
- instruções em `tools/backend_probe/README.md`, opção `--local`, sem dependências
  novas de produção. O binário dos ensaios foi preservado em `target-local`; a
  ablação usa `target-local-diagnostic`.

**Conclusão:** a divisão local é viável como operação de partição e remove a
atribuição distante na máscara da fixture, mas **os critérios testados não são
seguros para o desenho**. Geodésico restrito a regiões maiores que o limite de
speckles é o melhor ponto de partida, não uma correção aprovada.

Próximo incremento: antes de qualquer integração, testar um veto/proteção de
pontes e continuidade de traços finos na própria partição, usando thin-neck e
os contornos da vaca como reprovações obrigatórias. Depois disso, se a partição
passar, investigar restrições de contorno compartilhado para impedir que curvas
independentes exponham a camada inferior. Não esconder resíduos com cores, não
adotar modo pixel e não iniciar uma reescrita ampla sem um novo experimento limitado.
Não houve commit, push ou alteração de `src/`, `main.py` ou `requirements.txt`.

## 2026-09-09 — Proteção de pontes e barreiras: progresso parcial, sem promoção

### Escopo e hipótese

Continuação da divisão local, partindo de `local-long`. Nenhuma alteração no
produto, Delta E, simplificador, watershed ou ajuste de curvas. O problema
investigado foi a perda da ligação que uma faixa rejeitada representa, embora
cada trecho reassociado continue ligado ao seu destino.

Foi acrescentado um patch de pesquisa de aproximadamente 50 linhas ao builder:
`tools/backend_probe/visioncortex-0.8.10-stroke-guard.patch`, aplicado depois dos
patches de instrumentação e divisão espacial. A proteção testa uma distribuição
ainda não aplicada e pode **vetar toda a divisão**, retomando o merge original.
Não preserva faixas como novas camadas nem desliga a limpeza de pequenos resíduos.
É uma hipótese geométrica para proteger conexões/barreiras, não uma prova geral
de preservação topológica.

Quatro critérios foram comparados, com os mesmos parâmetros de `local-long`:

| Modo | Condição de veto |
| --- | --- |
| `adjacent` | Mesmo ID sólido nos lados opostos, horizontal/vertical, alcance 1 |
| `span` | Mesmo ID sólido nos lados opostos, horizontal/vertical, alcance 2 |
| `diagonal` | Igual a span, incluindo as duas diagonais |
| `barrier` | Igual a span, aceitando também IDs distintos com média RGBA exatamente igual |

A busca atravessa somente pixels da origem; para na primeira região diferente,
na borda da imagem ou no alcance. Os lados devem ser destinos sólidos elegíveis.
Um único encontro cancela a partição inteira. `barrier` não usa aproximação
cromática nem novo limiar: compara `Cluster::color()` por igualdade. Isso
reconhece o interior e o exterior separados por um contorno da mesma forma que
qualquer outro par de regiões com cor idêntica; não é regra específica para branco.

### Amostra e controles

- 24 geometrias anteriores, incluindo seis seams;
- 18 contraexemplos anteriores;
- 12 casos novos: ponte inclinada 30° e elipse/curva aberta de traço 1,5;
  tamanhos 96/192/384, fases 0/0,5, referências SVG livres no repositório;
- 12 entradas anteriores reais/sintéticas, com nova geração dos 36 SVGs de produção;
- mesmas versões e renderização Sharp/librsvg 4× da rodada anterior;
- controle nativo exigido byte a byte em todos os 54 casos controlados e nas
  12 entradas anteriores; os 36 SVGs de produção permaneceram iguais à baseline.

Relatórios finais em `outputs/backend-investigation/`:

- `guard-barrier-geometry/report.json`;
- `guard-barrier-counterexamples/report.json`;
- `guard-barrier-stress/report.json`;
- `guard-barrier-regressions/report.json`.

As pastas `guard-geometry`, `guard-counterexamples`, `guard-stress` e
`guard-regressions` preservam a primeira rodada, sem `barrier`.
O binário final está em `target-guard-barrier/wasm32-wasip1/release/`;
SHA256 `ea6d0afaa5d6ae9ab01d89815b8e9806eafdf55b722f6a34eccec8a610e810c2`.
O fonte foi reconstruído offline em `guard-barrier-source-check` e comparado
com a árvore compilada, igual após normalizar quebras de linha.

### Pontes: alcance 1 foi insuficiente; alcance 2 protege o caso original

Em `thin-neck-96-phase0`, a divisão sem proteção e `adjacent` deixam duas
regiões azuis e apagam 21 px² da ponte na ROI. `span` e `barrier` preservam uma
região conectada, cobertura perdida zero e SVG bruto idêntico ao controle.
O erro máximo da silhueta volta de 11,0454 para 0,9014 px.
O log registra o veto da origem 200, área 48, pixel 3301, direção vertical.

Esse sucesso não significa preservação de toda linha: `thin-lines-384-phase0.5`
continua pior nos modos axial/barrier; o veto diagonal protege esse caso.
Na ponte inclinada de 96px, parte da ligação já falta no controle. Não atribuir
essa limitação preexistente ao novo patch, nem apresentar ausência de nova
regressão como recuperação da referência original.

### Contorno fechado: identidade de cluster não equivale a identidade de cor

O novo `curved-stroke-192-phase0` expôs a limitação do teste de mesmo ID:
interior e exterior brancos são clusters diferentes, separados pela elipse.
`span` fragmenta a região azul (2→3 componentes contando também a curva aberta)
e eleva a área perdida da elipse de 49,25 para 458,375 px².

`barrier` identifica os lados de mesma cor, preservando **SVG bruto exatamente
igual ao controle** nas duas fases de 192px. A elipse e a curva aberta mantêm
os dois componentes e o furo legítimo. A área perdida volta a 49,25 / 68,25 px².
Os defeitos que já existem no controle permanecem: isso é proteção contra
regressão, não melhoria da curva original.

Nas imagens da vaca, a inspeção visual confirmou recuperação dos contornos das
orelhas com `barrier`; as laterais abertas do rosto continuam fragmentadas.
Logo, nem mesmo esse critério mais útil está aprovado.

### Franja: a proteção de barreira conserva o ganho da divisão

Área de coral indevido, em px² da imagem de entrada, fases 0,5:

| Tamanho | Controle SVG | `long` / `span` / `barrier` SVG | `diagonal` SVG | `barrier` segmentado |
| --- | ---: | ---: | ---: | ---: |
| 96 | 96 | 5,0625 | 80,75 | 0 |
| 192 | 183,25 | 10,0625 | 162 | 0 |
| 384 | 363,375 | 20,125 | 324 | 0 |

As três fases zero permanecem sem coral externo. `barrier` mantém zero na
segmentação das seis seams, com os mesmos resíduos pós-spline de `local-long`.
Não houve nova ablação de curvas: o bloqueio geométrico/topológico ainda impede
avançar para esse trabalho. O teste diagonal, apesar de menos reprovações por
contagem, foi rejeitado porque cancela splits em cantos e devolve a franja ao
mapa segmentado (80/162/324 px²). Não escolher candidato só pelo número de casos verdes.

### Regressões, cobertura e detalhes

O gate completo de 54 casos retorna exit 1 para todos os candidatos:

| Candidato | Casos reprovados |
| --- | ---: |
| `long` | 15 |
| `adjacent` | 13 |
| `span` | 12 |
| `diagonal` | 7 |
| `barrier` | 10 |

As dez reprovações de `barrier` são: `arcs-192-phase0`; as três seams na fase
0,5 (franja/topologia após curvas); `thin-lines-384-phase0.5`;
`thin-neck-192-phase0.5` (erro máximo 0,75→0,7906, não nova quebra da ponte);
as três `triple-junction` na fase 0,5; `curved-stroke-384-phase0`
(área perdida da elipse 368,125→371,9375 px²).

Não apareceu pixel descoberto no raster segmentado de nenhum dos 54 casos,
em nenhum modo. As máscaras de cobertura alpha zero/não zero das 12 entradas
anteriores também foram iguais ao controle para todos os cinco candidatos.
Isso não implica igualdade do valor alpha médio ou preservação dos detalhes.
Os 12 SVGs brutos de pontas e diagonais de `barrier` ficaram idênticos ao controle.

Nas imagens anteriores, `barrier` mantém renders idênticos de Mickey, robôs
ruidosos, losangos limpos/ruidosos e estrela limpa/ruidosa. Mudanças RGB >8:

| Imagem | `long` | `barrier` |
| --- | ---: | ---: |
| Cubo | 4454 | 4466 |
| Perflex | 139 | 91 |
| Vaca | 9394 | 5557 |
| Robô limpo (cada uma das duas entradas equivalentes) | 4520 | 4321 |

São contagens de **mudança**, não medidas de fidelidade a um SVG de referência
inexistente. Na vaca, o controle tem 43 paths/8 cores e `barrier`, 46/8; a
paleta igual não aprova o contorno. A inspeção visual, não só os números,
confirmou que as laterais continuam incompletas.

### Verificação e decisão

63 testes passaram, incluindo oito integrações WASI opcionais. Os novos testes
comprovam a ponte protegida, a barreira de IDs distintos, controle nativo exato,
desativação com filtro zero e a regressão conhecida do modo diagonal. O gate
também tem casos unitários para perda local sem mudança de componentes e para
remoção de um falso furo do controle. Suíte verde valida a pesquisa, não aprova
o backend experimental. Sem as variáveis WASI, oito testes são ignorados.

**Melhor ponto de partida: `local-guard-barrier`, ainda rejeitado.** A hipótese
de veto local é útil para pontes e barreiras fechadas, mas um encontro bilateral
de alcance fixo não resolve contornos abertos nem junções e pode abortar uma
faixa inteira por causa de um canto. Não ampliar alcance, adicionar tolerância
cromática ou integrar ao produto para esconder esses limites.

**Próximo incremento delimitado:** instrumentar as partições que ainda apagam
traços abertos (`thin-lines-384-phase0.5` e uma lateral da vaca), registrando
origem, vizinhos e atribuições antes/depois. Determinar se a continuidade está
distribuída por vários clusters intermediários, hipótese ainda não comprovada.
Usar o contorno fechado de 192px e a ponte como controles que já foram recuperados,
seam como controle positivo obrigatório e os 54 casos como regressão.
Formular uma proteção de ligação/barreira a partir desse contexto antes de
tentar proteção por trechos em vez do veto de toda a origem. Só depois de
preservar detalhes e cobertura abrir o experimento de contornos compartilhados.

Nenhuma alteração em produção, commit ou push nesta rodada.

## 2026-09-10 — Continuidade aberta: investigação de 09/09 concluída

### Causas observadas, não apenas hipótese

A instrumentação agora registra, para um pixel escolhido, as regiões vizinhas,
suas áreas/perímetros/cores médias, uma janela 13×13 de IDs antes/depois e as
atribuições da origem completa quando ela tem até 4096 pixels. Os estágios
`proposal` e `accepted` distinguem distribuição simulada de distribuição aplicada.
`whole` registra o mapa de IDs do merge original: quando `deepen=true`, há uma
camada preservada, portanto esse mapa sozinho não representa a imagem final.
O observador não altera decisões. Logs e cores abaixo são anteriores ao spline.

`tools/open_stroke_context.py` reproduz quatro observações: a linha perdida,
a lateral esquerda da vaca, o canto do retângulo que inicia uma cascata e a seam.
Coordenadas e IDs específicos existem só no diagnóstico, nunca na regra candidata.

**Vaca, pixel (267,641): a continuação era excluída da lista de destinos.**
No controle, a origem 14744, área 18, cor média #D4D4D5, se junta ao trecho
14528, área 28, #D0D0D0. Ambos são finos. O trecho resultante, de 46 pixels,
se junta a 13922, inicialmente área 79/perímetro 76. A cadeia termina numa
camada de contorno preservada; o pixel final é RGBA (209,208,210,255).

Em `barrier`, o destino fino 14528 não é elegível; a origem é distribuída
9/9 entre os grandes vizinhos 2 e 5980. Suas cores médias são #FDFDFD e
#FDFCFC: nem o teste de mesmo ID nem o de igualdade exata reconhece a ligação.
O pixel acompanhado vira (253,253,253,255). Logo, a hipótese de continuidade
espalhada por vários clusters foi confirmada nesse trecho, sem novo limiar cromático.

**Linhas, pixel (164,138), imagem 384×384: efeito indireto de quatro pixels.**
Antes das linhas, a origem 3866, área 576, é dividida em 572 pixels para o
retângulo coral e quatro para o fundo. A média inteira do fundo muda de 255
para 254. Isso inverte uma comparação quase empatada do backend: a borda
1542, #899EB4, originalmente prefere azul (distância RGB L1 289) ao branco
(290); com o fundo alterado, passa a preferir o fundo (287). Seus 584 pixels
vão para ele, em vez do núcleo azul 1830. Não é Delta E do pós-processamento.

Uma ablação controlada desativou **somente** a divisão de 3866, mantendo o
restante de `barrier`: o pixel da linha voltou de (253,254,254,255) para
(67,100,135,255), igual ao controle. Isso confirma o efeito causal; não torna
o SVG inteiro idêntico. `--skip-source` exige contexto e modo experimental,
não participa dos candidatos gerais ou das comparações de aceitação.

Artefatos em `outputs/backend-investigation/open-context-expanded`,
`open-context-candidates` e `open-context-ribbon`; a ablação ficou em
`open-context-expanded/thin-lines/skip-first-3866.*`.

### Proteções experimentais comparadas

O patch `visioncortex-0.8.10-open-strokes.patch` vem depois dos três anteriores.
Todos os candidatos mantêm as condições de folha ativa, área > speckle²,
destinos ligados, cobertura total e a proteção `barrier` já existente.

- `chain`: veta a divisão quando o destino preferido original também é fino
  (perímetro igual à área). Sozinho só adia parte das perdas: alguns apoios de
  contorno têm poucos pixels interiores e passam a ser considerados sólidos.
- `ring`: veta a divisão de uma origem que forma barreira fechada. Detecta
  furos do complemento 4-conectado, usando componentes 8-conectados e número
  de Euler por células 2×2. Custo proporcional à área da origem, sem aumentar
  raio de busca ou inundar uma imagem inteira. Recupera as bordas das linhas.
- `open`: combina os dois. Rejeitado: permite formar o anel misto da seam e
  depois protege esse anel, devolvendo a franja original. Um furo não é,
  isoladamente, prova de detalhe legítimo.
- `ribbon2` / `ribbon`: combinam `ring` com um veto de continuação mais seletivo.
  A origem deve ser alongada segundo seus segundos momentos, independentemente
  da orientação. Comparam razões de desvio-padrão principal 2:1 e 4:1
  (autovalores 4 e 16). O destino original deve ter área pelo menos igual à
  origem e menos pixels interiores do que a área dela. Assim, um apoio de
  contorno com alguns pixels interiores não é confundido com uma região ampla.

Os números 2/4 são hipóteses geométricas comparadas, não valores universalmente
validados. Não foi adicionado limiar de cor, mudança de média, quantização,
Delta E, preenchimento compensatório, watershed ou ajuste de spline.

### Ganhos confirmados

`ribbon` (4:1) recuperou os trechos das duas laterais da vaca, confirmados
visualmente e por uma medida local independente. O seletor diagnóstico conta
pixels cinza do controle (canais entre 180 e 245, amplitude <6), nas janelas
especificadas em `tools/open_stroke_audit.py`; não é regra de produção.

| Região da vaca | Pixels cinza no controle | Perdidos por `barrier` | Perdidos por `ribbon` |
| --- | ---: | ---: | ---: |
| Lateral esquerda, (230,500)–(310,750) | 476 | 275 | 0 |
| Lateral direita, (990,500)–(1075,750) | 484 | 260 | 0 |

Essa retenção local não significa igualdade global: a vaca passa de 5557 para
918 pixels com diferença RGB >8 em relação ao controle. Volta a 43 caminhos e
oito cores, mas ainda não é idêntica. Cubo: 4466→3583 pixels diferentes; robô
limpo: 4321→1861; Perflex: 91→91. São medidas de mudança, não de fidelidade.
Mickey, robôs ruidosos, losangos e estrela continuam visualmente idênticos ao controle.

Em `thin-lines-384-phase0.5`, `ring` e `ribbon` geram **SVG bruto idêntico ao
controle**. A área perdida nas ROIs `line2`/`line4` volta de 291/295 px² para
zero. A ponte de 96px, os contornos fechados de 192px e os casos anteriores
continuam nos testes; não se declarou consertada a perda que já existia no controle.

### Limites e novas regressões: ainda não aprovado

Foram repetidos os 54 casos controlados e as 12 entradas anteriores. Todos os
controles nativos foram exatos; os 36 SVGs de produção permaneceram byte a byte
iguais. Os 54 SVGs `barrier` também foram comparados aos da rodada anterior,
sem mudança. Cobertura alpha zero/não zero preservada em todas as variantes.

| Variante | Casos reprovados entre 54 |
| --- | ---: |
| `barrier` | 10 |
| `chain` | 7 |
| `ring` | 9 |
| `open` | 6 |
| `ribbon2` | 6 |
| `ribbon` | 6 |

`open` e `ribbon2` devolvem a franja original; menor contagem não significa
melhor resultado. `ribbon` mantém coral indevido zero nas seis segmentações,
mas no SVG a franja permanece e a silhueta piora:

| Seam, fase 0,5 | Coral controle | Coral `barrier` | Coral `ribbon` | Erro máximo controle/`barrier` | Erro máximo `ribbon` |
| --- | ---: | ---: | ---: | ---: | ---: |
| 96 | 96 | 5,0625 | 5,375 | 0,7071 | 1,25 |
| 192 | 183,25 | 10,0625 | 10,3125 | 0,7071 | 1,75 |
| 384 | 363,375 | 20,125 | 20,625 | 0,7071 | 3 |

Áreas em px² e distâncias em pixels da entrada. As fases zero continuam sem
coral externo. O ganho nas linhas não autoriza essa piora de silhueta.

Reprovações restantes de `ribbon`: `arcs-192-phase0`; três seams na fase 0,5;
`thin-neck-192-phase0.5` (erro máximo, não perda da ponte); e
`curved-stroke-384-phase0` (área perdida 368,125→368,1875 px²). Não relaxar
o gate para aprovar essa diferença pequena. A melhoria nas junções não
compensa outras falhas.

Os logs já delimitam a próxima comparação: na seam 192 fase 0,5, `ribbon`
veta as origens 196→499, 273→502 e 1024→502 por `elongated_support`. As duas
origens seguintes crescem para 304 pixels, em vez das partições anteriores.
Não foi provado qual veto produz cada erro geométrico. A origem ser alongada
não demonstra que o destino represente a continuação do mesmo traço.

### Verificação, reprodução e decisão

Relatórios finais: `ribbon-geometry`, `ribbon-counterexamples`, `ribbon-stress`
e `ribbon-regressions`, todos sob `outputs/backend-investigation`.
`open-final-audit.json` registra hashes dos relatórios, retenção nas ROIs,
controles, cobertura e as reprovações. As pastas `open-*` anteriores guardam
a rodada sem as duas opções `ribbon`.

Os ensaios completos usaram `target-open-ribbon`, SHA256
`6c6d981e070b82e8057e85e68ea39211b2bc2d56f205900d018b61c7e3cefec7`.
A sonda final acrescenta só a ablação opcional, em `target-open-ablation`, SHA256
`774f4892b70f8ba001c448845ea09acf15f491adeb33ce2d4f7e3393245cc044`.
O fonte final foi reconstruído offline em `open-final-source-check`, idêntico
à árvore compilada após normalizar quebras de linha. O pacote Python instalado
não foi substituído.

**71 testes passaram**, incluindo 14 integrações WASI opcionais. Cobrem controle
nativo, observador sem efeito, recuperação das linhas, teste independente do
furo pelo complemento 4-conectado, desativação com filtro zero e ablação causal.
O gate de `ribbon` continua retornando exit 1. Nenhum candidato foi promovido.

**Próximo incremento:** decompor os três vetos da seam, confrontando o ganho
nas linhas/vaca com a piora da silhueta. Testar se o destino é de fato um apoio
alinhado/contínuo, não apenas uma região com poucos pixels interiores. Fazer
ablação por operação antes de implementar nova regra; não ajustar o fator 4
às imagens, nem avançar para spline enquanto a partição ainda causa regressões.
Se a proteção por trecho for necessária, compará-la com o veto completo em
experimento limitado, preservando todos os controles atuais.

Produção intacta; sem commit ou push.

## 2026-09-23 — Reamostragem do mesmo subtrecho físico

**Conclusão: a medição geométrica de uma curva fixa é estável; o ajuste que
gera a curva não é. Ainda não há base suficiente para um custo de partição.**
Nada foi incorporado a `src/`, ao Rust de produção, a `find_splice_points` ou
a `retract_handles`. Esta rodada não criou seletor nem threshold.

### Método e correspondência física

`tools/splice_resampling_audit.py` selecionou **29 subtrechos**: seis trechos
que atravessam os cortes perdidos nas seams de 96/192/384, variações de
`thin-neck` e `triple-junction`, Mickey, `arcs`, `curved-stroke`, Cubo mágico,
vaca, Logo Perflex e small-regions-clean. Para cada um, preservou pontos
inicial/final e gerou: original, ponto médio em toda aresta, inserção não
uniforme em arestas alternadas, cinco pontos na aresta mais longa, pontos dos
dois lados do maior giro, remoção de pontos rigorosamente collineares quando
possível, e uma redução alternada **aproximada**, analisada à parte. Cada
variante foi ajustada nos dois sentidos. Foram **330 ajustes**, **292** deles
com polilinha fisicamente idêntica (incluindo originais); o maior desvio
geométrico entre variantes exatas foi `5,7e-14 px`.

Um binário Rust isolado em `tools/fit_sampling_probe/` chama exatamente
`flo_curves::Curve::fit_from_points(..., 10.0)` da fonte 0.8.10 e devolve
**todas** as curvas brutas. Os controles originais conferiram exatamente com
os traces salvos (diferença máxima **0**). A auditoria distingue o fit
completo da curva que `visioncortex` efetivamente consome; esta última usa
somente os controles da primeira curva mesmo se o ajustador retornar mais de
uma. Nenhuma proteção posterior de controles foi aplicada na sonda.

A correspondência usa comprimento de arco normalizado `s`, com âncora e
sentido derivados do ciclo físico. Nos **457 contornos × dez representações**
dos 54 controlados e 12 reais, posição física + `s` teve **zero divergências**.
Nas **234 perturbações exatas** dos subtrechos, o evento de maior giro ficou
no mesmo ponto; a maior diferença de `s` foi `3,4e-16`. Pontos inseridos em
arestas retas têm giro zero e não deslocaram o evento. Os trechos reduzidos
por descarte alternado não são equivalentes: chegaram a **12,25 px** de
diferença física e, portanto, não entram no teste de invariância.

### Métricas contínuas e convergência

Cada curva e polilinha foi amostrada por **comprimento de arco físico**.
Foram medidos desvios máximos e RMS nos dois sentidos, desvio dividido pelo
arco físico, posição `s` do erro máximo, comprimentos/direções das tangentes
e giro total. A comparação 512→1024 amostras mudou o máximo em até
**0,00252 px** e o RMS em até **0,00993 px** nos 29 originais. Nos quatro
trechos-chave, 1024→2048 mudou o máximo em até `0,000079 px`. Portanto o
efeito de 7–31 px das seams não vem da resolução do diagnóstico.

Mantida **a mesma curva**, o erro bidirecional máximo variou no máximo
`5,7e-15 px` entre reamostragens exatas e `5,7e-14 px` sob reversão. A
normalização pela menor aresta falhou: no Mickey um mesmo ajuste foi de
0,25 para 1,27 apenas por inserir pontos; na seam esquerda de 192 px foi de
10,74 para 53,69 ao subdividir apenas o chanfro curto. O erro físico e a
razão pelo comprimento de arco permaneceram iguais nesses exemplos.

### O que muda ao refazer o ajuste

Com a **mesma polilinha física**, recalcular o Bézier alterou o erro máximo
em até **30,41 px**; **64/234** perturbações exatas mudaram mais de 1 px.
Na seam esquerda de 192 px, o erro era **15,19 px** com três pontos. Inserir
um ponto médio também na lateral longa o reduziu a **0,74 px** com cinco;
inserir dois pontos apenas no chanfro curto produziu **os mesmos cinco
pontos**, mas conservou **15,19 px**. Posição do canto (`s=0,00928`), giro
total de 45° e direção da tangente inicial ficaram invariantes. O comprimento
do primeiro controle caiu de **50,67 para 2,53 px** quando a lateral longa
ganhou amostra; sem essa amostra permaneceu 50,67 px. A diferença é o peso
das amostras na regressão, não uma mudança de geometria ou evento.

O código de `flo_curves` parametriza por comprimento de corda, resolve os
controles por mínimos quadrados sobre **os pontos presentes** e verifica erro
nesses pontos. Pontos collineares adicionais não mudam a curva de entrada,
mas mudam as equações e os pontos em que o erro é testado. Isso explica a
sensibilidade acima; a métrica curva↔polilinha apenas a revela. Há ainda um
segundo mecanismo discreto: `flo_curves` divide a entrada em blocos de no
máximo **100 pontos**. A vaca passou de 63→125 pontos e um `curved-stroke`
de 53→105, fazendo uma curva virar duas em **oito** variantes com percurso
considerado. Elas foram analisadas separadamente; comparar só a primeira
curva com o trecho inteiro seria inválido. Na reversão, o fit completo dessas
variantes chegou a mudar **2,95 px**; a curva fixa não mudou. Não atribuir
essa diferença a `retract_handles`, que ficou desligado e não foi modificado.

### Seams contra controles legítimos

Nos seis trechos problemáticos das seams, o desvio máximo bruto dividido
pelo arco físico ficou entre **0,0946 e 0,1022**. A auditoria ampla dos
**5.822 segmentos canônicos** com ≥3 amostras nos 66 casos encontrou máximo
**0,0516** (Cubo mágico). Nos trechos selecionados, `triple-junction`, vaca
e Cubo mágico tiveram aproximadamente **0,018–0,032** no ajuste original.
Portanto a medida por arco separa os **ajustes originais** sem depender da
menor aresta. Entretanto, ao inserir amostras na lateral longa da mesma seam,
o ajuste melhora e deixa de ser outlier, mesmo sem mudar a polilinha. Isso é
uma propriedade do **ajuste resultante**, não uma classe fixa de vértices.
Nenhum limite numérico foi transformado em regra de corte.

**Decisão:** hipótese de métrica física sustentada para avaliar uma curva
*dada*, mas **inconclusiva como custo de partição futura** enquanto o fitter
for sensível à distribuição e ao limite de 100 amostras. Menor próximo teste:
comparar, só na sonda, um ajuste com amostras equalizadas por arco que
preserve explicitamente os vértices de evento, e tratar a transição de bloco
separadamente. Repetir os casos legítimos e as seams antes de cogitar um
seletor global. `arcs-192-phase0` e `curved-stroke-384-phase0` continuam
falhas independentes; nenhuma integração ou commit foi feita.

Artefato: `outputs/backend-investigation/splice-resampling-audit/report.json`.
Validação final: **129 testes Python** (integrações ativas), **131 testes
Rust + 2 doctests** e build/teste da sonda Rust isolada passaram. As **12
imagens reais** foram novamente processadas pela produção; os **36 SVGs de
produção** continuaram byte a byte idênticos à baseline. O novo experimento
não gera SVG e, por isso, não recebeu um gate de silhueta/topologia atribuído
a ele. Nenhum arquivo em `src/` ou na fonte Rust de produção foi alterado.

## 2026-09-25 — Por que melhorar o máximo pode piorar cobertura (diagnóstico)

**Não há regra nova nem candidata aprovada.** Esta rodada não alterou a
seleção, `find_splice_points`, `curvature-back`, `flo_curves`,
`retract_handles`, `src/` ou produção. Foram reabertos os controles já salvos
da sonda de 130 subtrechos e separados três estados: Bézier original, ajuste
com apenas os eventos iniciais e ajuste após pontos opcionais. O diagnóstico
`tools/splice_metric_divergence_audit.py` mede continuamente os dois sentidos
curva↔polilinha (512 amostras por arco), máximo/média/RMS/p90/p95/p99,
integral do desvio lateral absoluto (proxy de área), lados assinados,
controles/handles, tangentes, curvatura, cruzamentos estritos e local do
máximo. Raster de traço de 1 px a 4× é independente da decisão do seletor.
Os dados por trecho incluem extensão física, giro, contatos, contagem de
amostras, posição de cada ponto aceito e distância aos eventos obrigatórios.

### Separação causal das 23 perdas finais

Nos **130** subtrechos, a seleção *inicial* de eventos piorou o proxy raster
frente ao Bézier original em **78**. Os pontos adaptativos pioraram seu
próprio estado inicial em **10**, mas frequentemente recuperaram a perda
inicial. Dos **23** estados finais piores que o original, **20** já saíam
piores da seleção inicial e não se recuperaram; somente **3** ficaram piores
por uma etapa adaptativa que sucedeu um estado inicial melhor (dois registros
da mesma geometria `small-regions-clean`/`robot-clean` e uma diagonal).
Em **18/130**, o erro máximo usado pelo seletor melhorou mais de 0,01 px
frente ao original enquanto o raster piorou; em **19/130**, o máximo caiu mas
a média curva→polilinha subiu. Assim, atribuir as 23 perdas indiscriminadamente
à inserção de pontos era incorreto.

Casos diagnósticos (raster = pixels divergentes de traço a 4×; área =
integral do desvio lateral, **não** área SVG preenchida):

| Subtrecho / etapa | Máximo px | Média px | Área proxy | Raster |
| --- | ---: | ---: | ---: | ---: |
| seam 192, antes → após 1 ponto | 15,187→0,782¹ | 8,380→0,131 | 1321,83→20,02 | 4574→316 |
| triple 384, antes → após 2º ponto | 4,449→3,947 | 1,506→1,443 | 332,29→317,62 | 4306→4466 |
| inclined-neck 192, original → eventos → final | 0,323→0,665→0,529 | 0,157→0,486→0,371 | 6,09→18,61→14,28 | 191→605→454 |
| thin-neck 192, original → eventos → final | 0,595→1,096→0,512 | 0,271→0,395→0,209 | 11,75→17,07→9,09 | 368→524→282 |
| Mickey, original → eventos → final | 0,366→0,470→0,311 | 0,110→0,203→0,117 | 4,82→8,90→5,15 | 141→265→158 |
| detalhe real longo, eventos → 1º ponto → final | 0,960→0,943→0,886 | 0,288→0,338→0,368 | 50,29→58,95→64,23 | 1613→1878→2061 |

¹ A métrica do seletor usa 256 amostras e deu **0,756 px**; a amostragem
diagnóstica de 512 deu **0,782 px**. Essa diferença de discretização não
altera a conclusão. Os relatórios conservam ambas; não se misturaram
resoluções silenciosamente.

Na seam, o ponto em `s≈0,505` encurtou os handles de **50,67/50,67** para
**2,40/3,14 px** e retirou a grande barriga lateral. Mas o ponto de contato
local, embora continue entre as amostras obrigatórias, ficou a **0,790 px**
da curva em vez de **0,065 px**: o fitter não interpola necessariamente
eventos interiores. Numa janela de raio 2 px ao redor do contato, a área de
traço sobreposta à referência caiu **1,984→1,516 px²** (raster 8×). Isso
não prova desconexão do SVG; mostra o que o máximo global pode ocultar.

Na `triple-junction-384-phase0:c3:s10`, o primeiro ponto opcional baixou
o máximo **7,518→4,449 px** e o raster **4794→4306**, mas afastou a curva
do contato exato **0,024→3,237 px**. O segundo baixou o máximo para
**3,947 px**, porém piorou o raster para **4466** e afastou o contato para
**3,930 px**. A sobreposição do traço numa janela de 2 px no contato passou
de **2,484 px²** (estado inicial) a **zero** depois do primeiro ponto.
O lado assinado que dominava o máximo diminuiu em magnitude, enquanto o
lado oposto cresceu. Portanto nem média/integral melhores garantem contato.
O proxy usa o polígono vizinho salvo; não afirma a topologia de um SVG não
gerado.

O diagnóstico da tangente no ponto novo confirma o mecanismo de ajuste:
na seam, diferença tangencial frente à aresta física passou de **−10,28°
para 0,05°** e distância curva→ponto de **11,742 para 0,147 px**. No
primeiro ponto do detalhe real longo, também houve ganho *local* (tangente
**1,21°→0,82°**, distância ao ponto **0,044→0,032 px**), mas os handles
redistribuíram erro pelo arco e pioraram média/área. Na triple, o primeiro
ponto baixou distância ao próprio ponto **0,222→0,041 px** e diferença
tangencial **−0,97°→0,16°**, enquanto o contato afastou **0,024→3,237 px**.
Isso liga a amostra adicionada à decisão do least-squares: o novo ponto
fica melhor representado, mas a curva global se desloca em outro lugar.

No trecho longo `small-regions-clean:c1:s55`, o **primeiro** ponto em
`s≈0,016` mudou os controles interiores de aproximadamente
`(890,598;727,884)/(834,535;752,217)` para
`(891,030;728,058)/(834,284;752,254)`. O máximo positivo caiu
**0,960→0,943 px**, mas o desvio do lado oposto aumentou de **0,425→0,576 px**;
média, área e raster subiram. A 8×, o raster passou **6461→7567** nesse
único passo. Os próximos pontos repetiram a troca, chegando a **2061** a
4×. `robot-clean:c1:s55` reproduz a mesma geometria e não é uma
confirmação independente. Em imagens reais, isso é um contraexemplo
objetivo para o *proxy físico do contorno salvo*, **não** prova de piora
perceptual/fidelidade à imagem original sem referência vetorial.

Mickey é uma terceira situação: subtrecho físico de **43,98 px**, giro
**1,54 rad**, controles deslocados até **0,606 px** (≈1,38% da extensão).
O estado final recupera quase toda a perda causada pelos eventos iniciais,
mas mantém raster **141→158** frente ao original e afasta o contato
**0,059→0,100 px**. Uma inserção tardia melhorou o máximo quase
imperceptivelmente e elevou raster **157→158** a 4× / **665→671** a 8×.
Não é evidência de que a classe inteira seja a mesma da seam.

### Contexto, pescoços e limite da topologia medida

`tools/splice_context_mask_audit.py` substituiu **um** subtrecho por vez no
`fit_path` salvo e deixou os demais como polilinhas. Essa máscara preenchida
é um contexto geométrico útil, **não o SVG final**. Nos dois casos de
pescoço auditados, referência/original/eventos/final mantiveram **1
componente e 0 furos**. No `thin-neck-192-phase0.5`, o corredor central
mediu **3,25 px** na grade 4× nos quatro estados (bordas retas de 47 px,
distantes fisicamente 3 px). No `inclined-neck-192-phase0.5`, **3,50 px**
na mesma grade. Importante: o subtrecho regressivo `c1:s25` deste último
fica na **borda superior do círculo esquerdo**, não no corredor; a piora
local não pode ser apresentada como perda de espessura da ponte. A máscara
contextual registrou região descoberta **5,06→17,81→13,31 px²** do original
para eventos e final, sem ruptura do corredor. Para Mickey e detalhe real,
também não surgiu componente/furo novo nessa substituição isolada.

### Ablação da posição, sem nova regra

`tools/splice_position_ablation.py` manteve todas as demais amostras fixas e
moveu um candidato dentro do **mesmo intervalo físico** (`0,1/0,25/0,4/
0,5/0,6/0,75/0,9` da distância, mais a posição original). Na seam 192,
a faixa testada **0,4–0,6** reduziu fortemente máximo e raster; 0,1/0,9
deixaram o fit igual ao inicial. Em 0,25, `flo_curves` retornou **duas**
curvas; a sonda mediu a primeira, consumida pelo backend, com erro
**3,337 px**. É uma troca de regime do fitter, não motivo para ajustar
threshold. No segundo ponto da triple 384, **todas as posições testadas**
pioraram raster frente a 4306, mesmo onde o máximo melhorou. No detalhe
real longo, todas as sete posições do primeiro ponto pioraram raster frente
a 1613; mover o ponto reduziu a severidade, mas não encontrou faixa segura
no intervalo testado. No Mickey, a posição 0,1 do vão deu raster **153**
contra **157** antes do ponto, enquanto a posição registrada deu **158**:
o efeito depende da posição. No inclined-neck, deslocar o ponto melhora
o estado inicial, mas nenhuma posição testada recupera o original de 191.
Todos esses ajustes retornaram uma curva exceto a seam em 0,25; a
distribuição do ponto, e não só sua quantidade, muda o least-squares.

### Padrões e invariância

Correlação exploratória de Spearman nos 130 trechos entre delta raster e
delta de média curva→polilinha: **0,858**; com delta de área lateral:
**0,887**. Extensão física (**−0,464**), giro (**−0,276**), contatos
(**−0,266**) e deslocamento de handles normalizado (**−0,316**) não
separaram sozinhos casos bons/ruins. Correlação aqui descreve o mecanismo,
**não** propõe score, threshold ou veto.

A seleção física permaneceu equivalente nos cinco inícios/dois sentidos
da auditoria anterior; inserções collineares exatas e inversão foram testadas
nos diagnósticos. Nos **130** conjuntos salvos direto/inverso, **zero**
diferenças de pontos físicos. Três fits retos mudaram controles até
**0,403 px**, mas a distância entre lugares geométricos foi no máximo
`2,3e-13 px` e a diferença na média contínua, `2,6e-14 px`. Essa
evidência não afirma invariância do SVG completo.

Artefatos ignorados pelo Git: `outputs/backend-investigation/splice-metric-divergence-audit/`
(`report.json`, `position-ablation.json`, `context/report.json` e imagens de
diferença). Passaram **137 testes Python, 131 Rust e 2 doctests**. As 12
imagens reais de produção foram reprocessadas; os **36 SVGs** permaneceram
byte a byte iguais. Não foi executado gate de SVG experimental 54+12: as
contraprovas locais continuam. Nenhum commit/push.

**Próximo menor experimento:** reconstruir apenas a vizinhança multi-contorno
de seam/triple e um trecho longo real com as curvas adjacentes salvas,
medindo cobertura *preenchida*, contato e erro distribuído antes/depois de
cada ponto. Verificar se a perda de contato observada no traço isolado
persiste após sobreposição/fill; só então estudar, sem implementá-la ainda,
uma eventual decisão multiobjetivo ou veto topológico. Não inferir regra
global dos pares bons/ruins desta rodada.

## 2026-09-25 — Pares de lacunas curvas: geometria, amostra e exposição

**Conclusão:** uma lacuna longa com giro interno pode exigir informação
adicional, mas **comprimento, arco/corda, giro, sagitta ou contagem de pontos,
isoladamente, não separaram os pares**. Nenhuma regra/threshold foi criada.
A escolha de amostra útil também não é uniforme: no `thin-neck` 192/fase0,5
ela fica preferencialmente na metade terminal da lacuna; no `curved-stroke`
192/fase0,5, aproximadamente no meio; em `arcs` 384/fase0,5, várias
posições ajudam. A adequação visual depende ainda de erro anterior do
contorno e de cobertura/ordem de pintura. Uma melhora do fit físico pode
piorar a referência final, e uma piora do fit pode corrigir extravasamento.
Esta rodada **não** executou gate de candidata 54+12.

### Coorte e medição física

`tools/splice_gap_geometry_audit.py` mediu **todos os 130 subtrechos já
catalogados** nos 54 casos controlados e 12 imagens reais: 17/6 amostras
no alvo são um exemplo, não a unidade de escala. Para cada intervalo
*entre eventos preservados*, o relatório inclui arco, corda, arco/corda,
giro assinado/absoluto/distribuído, mudança da tangente, máximo giro local,
curvatura aproximada por comprimento adjacente, sinal/inflexão, máximo
desvio à corda e sua posição, posição do pico de giro e distância entre
ambos, espaçamento médio/máximo de amostras e posição da maior lacuna.
`tools/splice_gap_position_audit.py` escolheu **16 subtrechos diagnósticos**
daquele catálogo: thin-neck 96/192/384 (fases disponíveis), seam, arcs,
triple-junction, curved-stroke, dois contornos adicionais do Mickey e Logo
Perflex. Não é uma varredura de qualidade dos 54+12 casos. O ajuste usa o
probe Rust exato; uma cúbica é substituída no SVG salvo, com paths/fills/
ordem intactos, sem executar a inserção adaptativa. Há render de referência
controlada em 4× e, para dez pares próximos, 8×. Nos casos reais sem
referência vetorial controlada, medimos fit/path/exposição, **não** chamamos
diferença de pixel de ganho ou perda de fidelidade.

| Trecho e intervalo físico | Arco / corda (px) | Arco/corda | Giro interno (rad) | Maior desvio da corda (px) | Resultado de cor contra referência a 8× |
| --- | ---: | ---: | ---: | ---: | --- |
| thin-neck 192/fase0,5, 11→16 | 13,16 / 13,08 | 1,00598 | 0,292 | 0,626 | **piora** 18,28→25,39 px² |
| curved-stroke 192/fase0,5, 15→23 | 28,02 / 28,00 | 1,00089 | 0,138 | 0,500 | **piora** 169,14→176,45 px² |
| arcs 384/fase0,5, 9→13 | 10,83 / 10,77 | 1,00564 | 0,278 | 0,499 | **piora** 17,78→18,86 px² |
| seam 384/fase0, 13→18 | 11,53 / 11,53 | 1,00074 | 0,104 | 0,190 | **melhora** 26,56→18,92 px² |
| curved-stroke 96/fase0, 2→7 | 13,88 / 13,83 | 1,00383 | 0,255 | 0,506 | estável 54,83→54,83 px² |
| arcs 192/fase0,5, 14→18 | 12,26 / 12,25 | 1,00043 | 0,077 | 0,152 | estável 42,03→42,03 px²; encoberto |
| thin-neck 384/fase0, 12→19 | 16,81 / 16,76 | 1,00279 | 0,223 | 0,529 | **melhora** 33,28→28,11 px² |

As áreas usam a paleta controlada e são áreas de **classe de cor errada** na
janela da cúbica, não erro geométrico puro. Todos os intervalos curvos da
tabela têm giro do mesmo sinal e nenhuma inflexão. O maior afastamento da
corda está em `s=0,40` no thin-neck e `s=0,50` no curved-stroke; os picos de
giro ficam antes, em `s=0,21` e `s=0,11`, respectivamente. O primeiro
também põe o pico a 2,53 px do maior desvio; o segundo, 10,81 px. Ainda
assim `curved-stroke` 96 tem giro/desvio parecidos aos positivos sem mudar a
classe de cor. Nem a razão arco/corda quase unitária nem giro, sagitta,
distância pico↔sagitta ou ausência de inflexão autoriza um corte binário.
`Mickey_Mouse:c8:s63` tem arco 16,04 px, giro 0,356 e sagitta 0,771 px:
sem referência controlada, seu recuo composto visível é **sinal de risco**,
não rótulo de regressão. Outros dois subtrechos reais do Mickey e a Logo
serviram como controles de ocultação/sensibilidade; não foram rotulados
positivos ou negativos por falta de verdade de referência.

### Intervenção de uma amostra, sem alterar os eventos

Em cada intervalo, foram testados 25/50/75% de seu arco físico, vértice
de maior desvio da corda, vértice de maior giro e vizinhos originais;
cada intervenção acrescenta **uma única amostra** aos eventos iniciais.
O relatório preserva controles brutos/emitidos, erro bidirecional
curva↔polilinha, raster independente do traço, área de path perdida/
adicionada, maior afastamento de borda, erro RGB e cor classificada no
SVG preenchido. Posições interpoladas são marcadas separadamente dos
vértices físicos existentes.

| Caso | Sem amostra adicional | 25% | 50% | 75% | Leitura |
| --- | ---: | ---: | ---: | ---: | --- |
| thin-neck 192/fase0,5 | 25,39 | 21,05 | 18,80 | **17,11** | faixa útil no fim; máximo desvio em ~40% ainda deixa 19,38 |
| curved-stroke 192/fase0,5 | 176,45 | 171,64 | **170,41** | 171,95 | centro ajuda, mas uma amostra não restaura original 169,14 |
| arcs 384/fase0,5 | 18,86 | 15,59 | **14,38** | 14,86 | ampla melhora, com troca entre área ausente e excedente |
| seam 384/fase0 | **18,92** | 20,56 | 22,05 | 23,11 | toda inserção melhora fit físico, mas desfaz ganho visual |

Números são px² de classe errada frente à referência a 8×. No alvo
thin-neck, o controle 2 muda de `(29,806; -1,563)` sem amostra para
`(31,048; -2,966)` em 75%; no original era `(31,381; -2,758)`.
`retract_handles` move **0** nesses estados. Azul de referência ausente
passa de **11,06 px²** (sem amostra) para **2,70 px²** (75%). O máximo
desvio da corda fica perto de 40% e não é o melhor local para a amostra:
uma única medida local de sagitta não captura como o ponto condiciona os
*dois* handles da cúbica. No curved-stroke 192, a seleção inicial cria
excesso de azul 157,23→164,55 px²; inserir no centro reduz para 158,50,
mas ainda não volta ao original. Em arcs 384, a seleção perde 6,22 px²
de coral de referência, enquanto remove parte de coral antes excedente;
por isso o erro líquido é pequeno e nenhuma posição domina todas as
métricas. Na seam, a seleção remove azul que **já era excedente**;
forçar amostra interna a aproxima do fit original, piorando a referência.
Todas as ablações mantêm os extremos da cúbica e os demais paths; no
thin-neck, o vértice de contato no início da lacuna fica fixo. Isso não
substitui uma auditoria global de contato/topologia para uma regra futura.

### Geometria versus visibilidade, escalas e invariância

As mudanças de path nos positivos thin-neck 192, arcs 384 e
curved-stroke 192 ficaram expostas no composto. Em `arcs-192-phase0.5`,
o path isolado perdeu **11,92 px²** a 8×, mas **11,91 px²** ficaram sob
outro path; o render composto mudou só 0,03 px². No Mickey `c4:s8`,
**11,67/14,41 px²** de mudança de máscara do path foram ocultados a 8×.
Triple-junction 384 é uma contraprova de outro mecanismo: o fit cru piora
4,01→7,52 px, mas a retração recolhe os controles em 24,36/35,84 px e a
classe de cor composta muda apenas 417,19→417,50 px² a 4×; não há lacuna
curva interna correspondente a preservar. Nenhum desses controles justifica
aceitar um fit geometricamente ruim só porque outra camada o esconde.

No thin-neck, os intervalos estudados em 96/fase0,5, 192/fase0,5 e
384/fase0,5 têm arcos **7,03 / 13,16 / 23,03 px**, aproximadamente
0,073 / 0,069 / 0,060 da largura. Os desvios máximos da corda são
0,31 / 0,63 / 0,44 px e os giros 0,178 / 0,292 / 0,184 rad: não escalam
como a resolução. A diferença classificada a 8× é quase nula em 96
(11,03→10,97 px²), forte em 192 (18,28→25,39) e pequena/ambígua em 384
(25,70→26,06; o raster 4× chega a dar sinal oposto). Em 384/fase0,
o estado inicial **melhora** 33,28→28,11 px², embora o path isolado perca
5,20 px². Os cortes e a discretização não geram simplesmente a mesma
subcurva escalada; não há base para limite em pixels ou invariável
adimensional extraído só do caso 192.

`tools/splice_gap_invariance_audit.py` reconstruiu o **mesmo intervalo
físico** no contorno completo das dez representações salvas (cinco inícios ×
dois sentidos) para o thin-neck positivo, arcs/curved-stroke positivos e
seam negativo. Houve correspondência em **40/40**; arco, giro absoluto e
sagitta coincidiram até ~`7,1e-15`, com sinal do giro tratado segundo a
direção. Inserir pontos exatamente collineares nas cinco arestas do ombro
thin-neck preservou os vértices físicos e as medidas; três testes novos
checam também reversão, inserção collinear e uma amostra por variante.
Isso valida **identidade da medida**, não invariância do fit, do seletor
global ou do SVG sob inversão.

Artefatos conclusivos: `splice-gap-geometry/report.json` (130 registros),
`splice-gap-position-pairs-4x-final/report.json` (14 pares),
`splice-gap-position-pairs-8x-final/report.json` (10 pares),
`splice-gap-curved-negative-8x/report.json`, `splice-gap-mickey-pairs-4x/report.json`
e quatro relatórios em `splice-gap-invariance/`. Os outputs preliminares
`splice-gap-position-pairs-4x-v2` foram **descartados**: seu recorte de
referências SVG com `viewBox` 192→384 alterava a escala. Os relatórios
`4x-final` usam `reference.png` salvo; `8x-final` renderiza o SVG de
referência com seu `viewBox` original antes do recorte. Esse erro era da
sonda, não do ChromaPath.

Passaram **143 testes Python** (36 integrações opcionais ignoradas),
**131 Rust e 2 doctests**. Reprocessadas as 12 entradas de produção,
**36/36 SVGs byte a byte idênticos** à baseline. Nenhum `src/`, Rust de
produção, `find_splice_points`, `curvature-back`, `retract_handles`, limite
de 100 ou inserção adaptativa foi alterado. Sem commit/push.

**Decisão:** há lacunas físicas problemáticas reais, mas a coorte refuta
uma decisão baseada num único escalar e uma posição universal. O menor
próximo experimento é estudar o **perfil assinado de desvio do fit dentro
de cada intervalo**, incluindo direção de preenchimento/erro já presente
na borda e se a diferença será exposta; contrastar pares próximos como
arcs 384 × curved-stroke 96 e thin-neck 192 × seam 384. Só depois disso
avaliar se existe propriedade geométrica anterior ao render que permita
propor amostragem conservadora; se não, manter a seleção experimental.
A faixa ciano do detalhe real continua separada, causada pela inserção
adaptativa, e não foi investigada nesta rodada.

## 2026-10-02 — Candidata atual avaliada em scope-v2; A para próximo gate com resíduos explícitos

### Protocolo, proveniência e reaproveitamento

Consumido o manifesto congelado scope-v2: 16 controlados + quatro gráficos
in-scope. Os 16 resultados existentes foram reutilizados, não recalculados.
Suas entradas, protocolo, fontes da candidata e hashes WASM/fitter foram
verificados. Os três borderline foram apenas relatados separadamente a
partir dos resultados anteriores; fotografia não participa. Nenhum score
foi calculado sobre o gate 54+12.

Ferramenta nova development_oos_scope_evaluate.py é somente adaptador de
manifesto/localização. Chama as mesmas funções trace, candidates, evaluate,
comparisons, integrate_cells e mse; não substitui ajuste, score ou política.
As cópias de input/prepared/RGBA dos quatro novos casos ficam na pasta de
avaliação, fora dos dois corpora congelados. Foram inicialmente necessárias
as cópias dos manifestos de proveniência esperados pelo executor antigo;
isso não alterou referências nem algoritmo.

Mantidos: normal/start/end/both, aliases apenas quando controles e SVG
composto são exatos; RGB MSE de pesos iguais contra prepared; integração
exata float64; supersampling 2/4/8; oito fases estabelecidas + origem com
padding 3 por fator, total 27 realizações/input. Dominância estrita pareada
contra todos os representantes em todas as realizações; caso contrário,
normal. Sem epsilon, threshold de margem, peso ou veto.

Os quatro subtrechos físicos mais longos elegíveis foram congelados em
subarcs-frozen.json **antes dos fits/scores**. Quantidade de trechos elegíveis:
papagaio 81, bússola 99, gato 52, veleiro 36. Todos avaliáveis sem retry,
recursão especial ou troca do trecho para favorecer o resultado. Sete
candidatos distintos novos; 45 no conjunto principal. Novas avaliações:
108 realizações de casos; conjunto principal totaliza 540, incluindo 432
reutilizadas. Isto é uma intervenção local por imagem, não a otimização
simultânea de todos os paths/subtrechos.

### Resultados principais — não esconder regret diferente de zero

12 preferências pareadas estáveis, cinco controles com aliases exatos e
três indistinções de geometrias diferentes. Os aliases também mantêm normal,
mas não representam cinco disputas instáveis. Indistinções distintas:
oblique-interface-128, branching-valley-256 e openmoji-compass.

Todos os 20 têm regret de área zero em 4×. Em 8×, **18/20 zero** e duas
ressalvas. A tabela dos 20 casos, escolhas, aliases, scores nas 27 condições,
área/borda/cobertura/contato/topologia/regret de cada candidato está em
evaluation-summary.json e tables.md. Para os gráficos reais, região/cor,
componentes/furos e contatos são proxies raster de paleta fixa normal,
referência preparada nativa repetida — não verdade vetorial ideal. Canvas
opaco completo e estrutura fechada dos SVGs foram verificados separadamente.

| Novo caso | Variantes distintas | Preferência pareada / final | Área normal / alternativa 4× | Área normal / alternativa 8× | Regret 4× / 8× |
| --- | --- | --- | ---: | ---: | ---: |
| openmoji-parrot | normal, end | normal estável | 997,0625 / 998,5 | 990,46875 / 992 | 0 / 0 |
| openmoji-compass | normal, end | indistinta; fallback normal | 1174,0625 / 1174,1875 | 1157,359375 / 1157,046875 | 0 / 0,3125 |
| twemoji-cat-face | normal (quatro aliases) | equivalente; normal | 429,25 / igual | 427,53125 / igual | 0 / 0 |
| twemoji-sailboat | normal, start | normal estável | 291,75 / 292,375 | 293,71875 / 293,625 | 0 / 0,09375 |

Áreas em px² da entrada, não pixels ampliados. Nos quatro novos gráficos,
a decisão final é normal: não se introduz uma nova alteração de saída,
borda, cobertura, contato ou topologia relativa a normal. Isto não promete
geometria ideal; as deformações preexistentes do backend continuam presentes.

Ganhos não normais mantidos nos controlados, em 4×/8×:
changing-ribbon-256 −14,6875/−14,625 px²;
unequal-waist-128 −6,125/−4,921875;
unequal-waist-256 −0,6875/−0,421875.
Bordas média/p95/máxima não pioram, cobertura não piora, contatos grid
exatos e componentes/furos iguais a normal em todos. Máximo de silhueta
em 8×: changing-ribbon 1,5052→0,9100 px; unequal-waist-128 1,25→1,125;
unequal-waist-256 1,5→1,5. Nenhuma outra escolha muda a saída de normal.

### Diagnóstico mínimo dos dois resíduos

Reutilizados os renders 4×/8× e a geometria salva, sem novos fits, variantes,
fatores, fases ou regras. regret-diagnostic.json registra cada crossing de
classe corrigido/novo incorreto, RGB/SSE local e integrado, preenchimento
dominante por winding de cúbicas, controles e composição. Há crops locais
comparison-4x/8x.png nos dois casos. Coordenadas são evidência, não regra.

**Bússola:** end−normal em MSE pareada é +0,800084…+0,951495 em 2×,
+0,230043…+0,272786 em 4× e −0,054375…−0,050586 em 8×.
O vencedor muda com o fator; normal é o fallback conceitual existente,
não uma nova tolerância. Área alternativa piora 0,125 px² em 4×, melhora
0,3125 em 8×. Crossings de classe normal→end:
4× corrige 1 px² e cria 1,125; 8× corrige 0,609375 e cria 0,296875.
Misturas de antialias da borda preta/branca/dourada cruzam células da paleta
RGB; até cinzas de referência podem receber uma classe colorida mais próxima.
Essas classes não são um certificado de cor vetorial ideal.

A geometria alternativa realmente muda, não é ruído numérico: distância
bidirecional aproximada máxima 0,954824 px, faixa assinada −46,893123 px².
Quadratura vetorial de duas densidades mostra faixa absoluta ~50,269 px²,
~49,336 encobertos por vizinhos e ~0,934 expostos. Valores aproximados de
quadratura/polígonos, não certificado exato. Algumas mudanças de fill
dominante são reais; não chamar tudo de antialias. Ordem, demais paths e
âncoras permanecem iguais. Não é ganho global consistente perdido por
abstenção: área total muda de sinal com a resolução e a MSE também.
Máximos de borda/silhueta iguais; médias diferem ligeiramente em favor de
end, sem demonstrar superioridade conjunta persistente.

**Veleiro:** start−normal em MSE é positivo nas 27 condições,
+0,039581…+0,210363; normal ganha de modo estável. A área de classes
prefere normal em 4× por 0,625 px², e start em 8× por apenas 0,09375
(seis subpixels líquidos). Crossings normal→start:
4× corrige 0,3125 e cria 0,9375; 8× corrige 0,765625 e cria 0,671875.
O limite de classificação e a amostragem de bordas explicam a inversão.
Normal é melhor no XOR da cor da vela nas duas resoluções:
128,625<129,0625 e 126,796875<126,953125 px²; também em sua borda média.
Máximos iguais. Silhueta total tem pequena troca de preferência em 8×,
não um desaparecimento de detalhe ou novo furo.

Geometria alternativa: até 0,049792 px, faixa assinada −0,324931 px²,
faixa absoluta ~1,18116, praticamente toda visível. Há melhora em alguns
pixels e piora em outros; não são variantes exatamente iguais. O SVG
selecionado, porém, permanece normal, sem nova regressão geométrica.

Também registradas as medidas secundárias existentes, não suprimidas:
bússola regret 0/3 pixels nativos (>8 no maior canal); veleiro 2/2.
No veleiro, em 8×, os dois pixels passam de 8,546875/8,6875 de erro máximo
em normal para 6,796875/6,828125 em start, mas o erro RGB global continua
menor em normal. São crossings do limiar **já existente** da medida
secundária; nenhum limiar novo foi criado. Não representam automaticamente
quebra de contato/topologia ou um candidato globalmente melhor.

### Decisão A — evidência finita suficiente para o próximo gate, com ressalvas

Regret não foi arredondado, zerado, vetado nem usado para ajustar pesos.
O julgamento de significância é **específico desta revisão de evidências**,
não uma política operacional de aceitar até certo número de pixels.
As duas pequenas diferenças não têm melhora consistente da alternativa
na área global 4×/8×; há crossings de classe em misturas de borda, outras
medidas favorecem normal, os máximos não pioram e não se introduz mudança
de saída nos quatro gráficos. As três decisões que efetivamente mudam
normal nos controlados melhoram área/borda e preservam cobertura/topologia.

Assim, não foi encontrado contraexemplo material consistente que impeça
o **próximo gate**. Classificação A, **não** alegação de 20/20 regret zero,
igualdade das métricas ou superioridade universal. O teste cobre só um
subtrecho pré-registrado por imagem e duas coleções externas. A ausência
de verdade vetorial ideal para os gráficos raster continua sendo ressalva.
Não alterar a candidata para resolver nenhum dos resíduos.

Congelamento formal em candidate-frozen.json: 119 hashes de fontes/binários,
WASM/fitter, Node/versões sharp-librsvg-cairo-vips, protocolo, quatro
candidatos/aliases, fallback estrito, seleção física prévia, corpus,
subtrechos e resultados. Status experimental, **não produção**.
Qualquer mudança de métrica, candidatos, fallback ou rasterização revoga
a comparabilidade com este checkpoint; não fazê-la antes do gate reservado.

### Borderline — fora da decisão principal

MSI MAG: normal estável, regret zero, comportamento conservador aceitável
do oracle apesar de fora do foco principal. MSI PRO: normal por fallback,
regret zero, mesmo comportamento conservador. Não significa que o produto
reproduza metal/reflexos sem suas limitações.

Arte abstrata: start estável, regret 1,0625/0,703125 px²; **falha importante
de concordância entre métricas, ainda não resolvida**. Mantida como limite
documentado, não rebatizada como sucesso nem desconexão vetorial confirmada.
Não foi usada para aprovar/reprovar, ajustar candidata ou gerar scores novos.
O corpus original com seus resultados permanece intacto. A fotografia
foi excluída de toda avaliação ativa, não apenas do denominador.

### Verificação, arquivos e próxima rodada

**212 testes Python passaram, sem skips**, incluindo integrações opcionais
Rust/WASM: 209 anteriores + três de isolamento do adaptador/protocolo.
Fontes Rust, fitter, métricas, candidatos e src/ não mudaram; nenhum novo
build Rust foi necessário, hashes WASM/observer iguais aos já usados.
Os 36 SVGs foram comparados por hash às baselines históricas, sem regenerar
produção: 36/36 idênticos. Todos os 3.479 arquivos do 54+12 preservados,
digest ea50c544f5bb37a105ffb0dc834e0b2df68164ab067b38fe2b97e8609bf878f0.
Os dois corpora development congelados também foram conferidos integralmente.

Alterados somente tools/development_oos_scope_evaluate.py,
tests/test_development_oos_scope_evaluate.py e estes documentos nesta rodada;
resultados novos ficam fora dos corpora, em scope-v2-evaluation. Nada em
produção; nenhum commit/push. Reprodução das etapas já concluídas:

```powershell
python -B -m tools.development_oos_scope_evaluate trace
python -B -m tools.development_oos_scope_evaluate evaluate
python -B -m tools.development_oos_scope_evaluate review
python -B -m tools.development_oos_scope_evaluate summary
python -B -m tools.development_oos_scope_evaluate check
```

Não alterar o script congelado, nem repetir diagnose/freeze como forma de
ajustar a decisão. Artefatos: evaluation-registration.json, subarcs-frozen.json,
oracle-report.json, independent-review.json, evaluation-summary.json,
tables.md, regret-diagnostic.json, decision.json e candidate-frozen.json;
renders completos e observações por input nos quatro diretórios novos.

**Próximo passo:** executar o gate 54+12 com a candidata congelada em outra
rodada, reportando também os dois resíduos e os limites de generalização.
Esse gate **não foi executado aqui**. Falhas independentes antigas de
arcs/curved-stroke não foram investigadas nem declaradas resolvidas.

## 2026-10-02 — Revisão pelo escopo oficial do README; scope-v2 congelado sem scores

### Autoridade e critério independente do resultado

Pedido posterior do usuário: ler o README e revisar as imagens reais antes
de continuar a investigação/avaliação. O README foi lido integralmente;
hash da definição oficial:
`bb2420ac4702c925ced353a0e439fc0df95dcc280be11ca5eee89f5714683f94`.
As seções de apresentação e limitações prevalecem sobre a escolha anterior
de wallpapers como corpus real. PNG/JPG não define adequação: conteúdo
e características visuais da entrada completa definem o estrato.

Critérios registrados antes das novas avaliações:

- **in-scope:** predomínio de logo, ícone, mascote ou ilustração desenhada,
  com formas identificáveis; baixa resolução/detalhes difíceis não excluem;
- **borderline:** conteúdo ilustrado/de marca, mas correspondência dominada
  por textura, gradiente, brilho ou metal — limitações já declaradas;
- **out-of-scope:** cena predominantemente fotográfica, fora do uso principal.

A classificação não consulta oracle-report, candidatos, ranking, regret
ou geometria ajustada. Ela usa as imagens originais e o README. Não é um
estudo cego: resultados anteriores já eram conhecidos, mas não são critério
de inclusão. O teste da definição confirma que ela lê apenas README.md.

| Entrada anterior | Classificação | Justificativa visual, sem resultado do oracle |
| --- | --- | --- |
| local-brand-mag | borderline | Wallpaper completo: marca em placa metálica renderizada, parafusos, reflexos e fundo texturizado. Não é o logo isolado. |
| local-brand-pro | borderline | Marca MSI/PRO com placa em perspectiva, trama diagonal e iluminação contínua. O metal/textura domina o teste. |
| local-photo-a | borderline | Arte abstrata, não fotografia: esfera cuja forma depende de gradiente e brilho. É ilustração, mas testa principalmente uma limitação declarada. |
| local-photo-c | out-of-scope | Fotografia de lago/paisagem com céu, vegetação, montanhas e reflexos naturais. Não é entrada típica do MVP. |

Não chamar toda arte com gradiente de out-of-scope: o README reconhece
sua simplificação, não exclui automaticamente ilustrações. Por isso a arte
abstrata permanece identificada como borderline, independentemente da
discordância anterior, e não desaparece do histórico.

### Revisão versionada, preservação e fontes

O original `development-out-of-sample/` continua congelado e intacto,
incluindo a fotografia e todos os scores antigos. A revisão se chama
`development-out-of-sample-scope-v2/`, mantendo o rótulo de desenvolvimento,
não de gate. Sua lista ativa contém 23 entradas em dois estratos:

- principal: **16 controlados existentes + quatro gráficos in-scope novos**;
- limitações: **três borderline anteriores**, separados explicitamente;
- a fotografia sai da lista ativa, não é deletada.

Foram adicionados quatro gráficos para substituir a fotografia e garantir
quatro exemplos reais claramente aderentes ao produto, sem excluir os
borderline por desempenho. São entradas raster externas já publicadas,
não desenhos criados para a candidata, nem derivações do 54+12.

| Novo gráfico | Origem PNG fixada | Características de entrada |
| --- | --- | --- |
| openmoji-parrot | OpenMoji, color/618x618/1F99C.png | Ilustração chapada, curvas, bico/pés pequenos, sobreposição de cores e traço externo. |
| openmoji-compass | OpenMoji, color/618x618/1F9ED.png | Ícone circular, diagonais, marcas pequenas e contato entre cores. Dois amarelos chapados, não gradiente. |
| twemoji-cat-face | Twemoji, assets/72x72/1f431.png | Ícone tipo mascote: olhos, orelhas e bigodes; resolução pequena mantida como desafio legítimo. |
| twemoji-sailboat | Twemoji, assets/72x72/26f5.png | Ilustração com velas diagonais, mastro fino e sobreposição entre casco/velas; sem iluminação fotográfica. |

Fontes oficiais e atribuições:
[OpenMoji](https://github.com/hfg-gmuend/openmoji), gráficos CC BY-SA 4.0,
Benedikt Groß, Daniel Utz e The OpenMoji Contributors;
[Twemoji](https://github.com/jdecked/twemoji), gráficos CC BY 4.0,
Twitter e colaboradores, projeto mantido por jdecked. Cópias dos textos
de licença ficam junto dos PNGs de origem; não assumir a mesma licença para
o código do projeto ou para os wallpapers anteriores.

Revisões imutáveis registradas antes dos downloads:
OpenMoji `aeb8bb3a59e2de39c754ac79180c8131c906acea`;
Twemoji `b6b55fef1e8636b540a6d016a4729ca8cdf2e60b`.
São quatro desenhos de **duas coleções/estilos**, não quatro estilos de
artistas independentes. O corpus cobre ícones e ilustrações tipo mascote,
mas esta revisão não adiciona uma bateria específica de logos.

Política de entrada pré-registrada: canvas integral, thumbnail LANCZOS
até 256 sem ampliação, recorte, redesenho ou transformação de fase;
PNG com alfa composto sobre branco antes do prepared, mantendo a avaliação
opaca RGB usada nas entradas reais anteriores. OpenMoji fica 256×256;
Twemoji permanece 72×72. Isto normaliza as novas entradas, não altera MSE,
protocolo integrado, candidatos ou fallback. Não se está validando alfa
transparente nessas quatro novas vagas. Preparação de produção reutilizada
sem mudanças, RGBA salvo conferido contra prepared.

### Congelamento e verificação — sem retomar scores

Arquivos da revisão: preregistration.json, original-corpus-before.json,
inputs-validated-pending-visual-freeze.json, corpus-frozen.json e
new-inputs-preview.png. Cada novo diretório guarda upstream.png,
UPSTREAM-LICENSE.txt, input.png, prepared.png e input.rgba.
Os inputs controlados/borderline apontam para seus artefatos existentes,
verificados por hash, sem duplicar ou regenerar desenhos.

A prévia de entradas foi inspecionada antes do segundo estágio de
congelamento. Zero duplicações entre RGBA ativos; hashes preparados/RGBA
não coincidem com os inputs do corpus protegido. Proveniência também
confirma ausência de reutilização de corpo/contorno/fase do gate; hashes
sozinhos não demonstrariam independência geométrica.

O segundo uso da ferramenta verifica o manifesto já congelado e não
regenera entradas. **Nenhum fit, seleção de subtrecho, render de candidato,
ranking ou score novo foi executado para scope-v2.** Nenhum score foi
calculado após a mudança de prioridade para esta revisão. Os resultados
históricos não aprovam automaticamente a candidata na população revisada.

A análise causal anterior já havia produzido observações em
`oos-abstract-discordance/` quando o usuário pediu esta revisão. Ela foi
pausada, não recebeu conclusão final A/B/C e não foi continuada como parte
da seleção de novas entradas. Seus mapas/report são diagnóstico provisório;
não usar fragmentação raster como certificado de desconexão vetorial.

Validação final: **209 testes Python passaram, sem skips** (201 anteriores
+ quatro da instrumentação pausada + quatro da revisão de escopo).
A primeira execução restrita de testes parou de avançar; foi substituída
por execução diagnóstica autorizada, que completou em 23,889 s; a execução
anterior identificada foi encerrada. Não houve mudança de testes existentes.
O 54+12 conserva todos os 3.479 arquivos, digest
`ea50c544f5bb37a105ffb0dc834e0b2df68164ab067b38fe2b97e8609bf878f0`;
36/36 SVGs de produção continuam idênticos às baselines históricas.
README, src/, Rust, fitter, candidata e métricas não foram alterados.
Sem commit ou push.

Reprodução somente de preparação/verificação, nunca do oracle:

```powershell
python -B -m tools.development_oos_scope
# Segundo estágio apenas depois de inspecionar visualmente as entradas:
python -B -m tools.development_oos_scope --freeze-after-visual-review
```

Próximo incremento: consumir explicitamente corpus-frozen.json scope-v2,
registrar previamente os subtrechos novos e então avaliar a mesma candidata
nos quatro gráficos, reutilizando controlados e reportando borderline
separadamente. Não simplesmente reapontar uma execução antiga sem reconhecer
o manifesto versionado; não ir ao 54+12 nem adaptar candidata nesta rodada.

## 2026-10-02 — development-out-of-sample independente: 16+4 congelados, decisão B

### Autorização, fronteiras e escolha anterior aos resultados

Após a parada da Parte I, o usuário autorizou criar um corpus independente,
preservando o 54+12 sem scores do novo oracle. Não mudou a autorização
para produção, thresholds, métrica, candidatos ou Rust.

O conjunto foi registrado como **development-out-of-sample**, não integrante
nem substituto do gate. Oito cenas originais, cada uma em duas resoluções:

| Cena original | Desafio | Entradas nativas |
| --- | --- | --- |
| drifting-leaf | folha assimétrica, curvatura suave/desigual | 128×96; 256×192 |
| swept-hook | arco elíptico aberto e cavidade assimétrica | mesmas duas resoluções |
| changing-ribbon | faixa estreita com inflexões | mesmas duas resoluções |
| unequal-waist | estreitamento ligando lóbulos desiguais | mesmas duas resoluções |
| oblique-interface | fronteira curva em corpo oblíquo sobreposto | mesmas duas resoluções |
| branching-valley | encontro de ramos com contato entre cores | mesmas duas resoluções |
| nested-window | janela/furo e três detalhes coral | mesmas duas resoluções |
| occluded-comb | curva parcialmente oculta e pequenos dentes | mesmas duas resoluções |

Plano original 240×180; corpos escritos em development_oos_fixtures.py,
sem importar/reutilizar os corpos, contornos, fases ou transformações das
fixtures protegidas. Mantida apenas a paleta diagnóstica anterior para
reutilizar as mesmas métricas. Não foram criadas variantes de cenas antigas.
A seleção de parâmetros/geometrias não consultou desempenho do oracle.

Quatro fontes locais independentes, predefinidas antes de fits/scores:

- local-brand-mag: C:/Windows/Web/Wallpaper/MSI/MSI_MAG.jpg;
- local-brand-pro: C:/Windows/Web/Wallpaper/MSI/MSI_PRO.jpg;
- local-photo-a: C:/Windows/Web/Wallpaper/ThemeA/img20.jpg;
- local-photo-c: C:/Windows/Web/Wallpaper/ThemeC/img28.jpg.

São **três artes do sistema e uma fotografia**. O nome histórico
local-photo-a não identifica corretamente seu conteúdo: é uma arte abstrata
com gradiente. Não alegar quatro fotografias. Redução pré-registrada para
dimensão máxima 256, preservando proporção, antes do prepared existente.
Hashes das fontes registrados; imagens e resultados ficam em outputs
ignorados pelo Git. Não foi assumida licença pública de redistribuição.
Reprodução desses quatro casos depende de possuir os arquivos de origem;
os 16 controlados são arte original redistribuível definida em código.

### Primeiro estágio: referências e corpus congelado

preregistration.json foi salvo antes dos renders/ajustes/scores. Renderizador
existente sharp/librsvg, referências 1×/4×/8×, prepared pelo componente
existente e input.rgba conferido byte a byte com prepared RGBA opaco.
Todos os 20 inputs/prepared são diferentes entre si e das entradas do 54+12.
Essa comparação por hash comprova ausência de cópia exata; a ausência de
derivação geométrica é sustentada pela autoria/proveniência dos novos corpos,
não por uma alegação de prova automática de equivalência afim.

As expectativas conhecidas de componentes/furos foram verificadas nas
referências dos sete primeiros desenhos, nas três resoluções de render.
Em occluded-comb, a expectativa inicial de um componente azul era incorreta:
a oclusão deixa uma lasca visível e pequenos fragmentos antialias; a contagem
4-conectada depende da escala. Antes de qualquer oracle, a interpretação
topológica foi marcada como incerta, mantendo **desenho e parâmetros
inteiramente iguais**. preregistration.json original permanece, e
preregistration-validated.json registra essa correção da anotação, não
uma seleção geométrica posterior aos scores.

corpus-frozen.json registra todos os arquivos/hashes e observações de
topologia. Foi salvo e conferido antes de trace/candidatos. Reexecutar o
estágio corpus após congelamento apenas verifica os arquivos; não os regenera.
Isso evita alterar inputs de desenvolvimento após observar os resultados.

### Subtrechos registrados antes dos fits e scores

Mesma base experimental já existente: contact-tip, hole-run-relative,
curve-anchor, curvature-back e representação forward:zero; nenhum binário
ou fonte Rust foi alterado. Trace somente nas 20 novas entradas.

Pré-registro do intervalo: maior comprimento físico entre segmentos de
3–100 vértices não colineares, com ao menos três pontos retidos pela mesma
seleção peaks_contact. Desempate por índice de contorno/segmento. **Um
intervalo por entrada**, sem trocar pelo segundo se o fit falhar. O limite
3–100 é a capacidade do observador existente, não um threshold de score.
subarcs-frozen.json foi salvo antes das consultas de candidatos.

Os contornos degenerados de duas amostras não emitidos e de três amostras
emitidos sem fit exigiram corrigir somente o mapeamento diagnóstico
trace↔subpath nas imagens locais. Mantidos os índices originais para
contatos entre contornos e conferida a quantidade/composição dos comandos.
Não houve alteração de geometria, candidato ou critério por causa disso.

Todos os 20 intervalos registrados foram avaliáveis pelo observador original;
nenhum foi substituído após o resultado. Foram geradas somente as quatro
intervenções conceituais normal/start/end/both, com os mesmos parâmetros
nativos da seleção, restauração das tangentes existentes e retract_handles
existente. Deduplicação exigiu controles emitidos **e SVG composto inteiro**
exatamente iguais. Total: **48 geometrias distintas**.

### Protocolo pareado e decisões retrospectivas

Mesma MSE RGB, pesos iguais, imagem preparada nativa inteira. Mesmos fatores
2/4/8, oito fases de grade alta e controles de origem inteira: **27
realizações por entrada**. Mesma sampling_svg/integrate_cells float64,
mesmo renderer, integração por áreas parciais sem filtro ou requantização.
Path completo/fills/ordem/contornos vizinhos estão presentes nos renders.

Não houve ajuste do protocolo nem nova margem/epsilon. O objeto PROTOCOL
copiado identifica o protocolo histórico de amostragem; seus campos
históricos new_fits/new_geometric_candidates=0 descrevem a rodada original
com dados salvos, **não significam zero geração nesta expansão**. Esta
rodada fez novos fits das quatro intervenções, como autorizado; não criou
um quinto conceito de candidato. candidate-fit.json registra os controles,
tangentes, parâmetros, aliases e hashes concretos por entrada.

- **13 preferências estritamente estáveis** contra todos os rivais;
- **quatro controles negativos** com uma geometria única: drifting-leaf-128,
  swept-hook-128, swept-hook-256, changing-ribbon-128;
- **três indistinções** com geometrias distintas: oblique-interface-256
  (empates em algumas condições), branching-valley-256 e local-brand-pro
  (troca de sinal entre variantes próximas, além de empates).

O fallback conceitual manteve normal nesses sete casos; nenhum selector
foi integrado. oracle-report.json e relatórios por entrada registram
scores/rankings em todas as realizações, cada delta A−B, sinais, zeros,
mínimo/máximo, trocas, distribuições e comparações pareadas originais.

### Validação independente: ganhos e quantos casos passaram

Os **16/16 controlados** escolheram candidatos com regret de área incorreta
**zero em 4× e 8×**, sem piora de cobertura, contato, componentes/furos ou
média/p95/máximo de borda em relação a normal. Isso não diz que os SVGs
sejam perfeitos contra as referências; mede a decisão entre variantes do
mesmo fit. Treze escolhas mantêm normal, três saem de normal com ganho:

| Entrada | Escolha | Área incorreta, normal→escolha 4× | Normal→escolha 8× |
| --- | --- | ---: | ---: |
| changing-ribbon-256 | start | 330,4375→315,75 | 331,703125→317,078125 |
| unequal-waist-128 | end | 143,25→137,125 | 141,875→136,953125 |
| unequal-waist-256 | start | 288,5→287,8125 | 285,609375→285,1875 |

Nos três ganhos, a melhora é redução de excesso de foreground, sem aumentar
área descoberta. Comprimentos dos contatos, componentes e furos não mudam.
As duas primeiras entradas melhoram também o erro máximo; a terceira
mantém o máximo e melhora a média. Não surgiram casos controlados com
abstensão escondendo ganho de área disponível.

Nas imagens locais, **não existe verdade vetorial ideal**. O diagnóstico
independente usa classes de cor na paleta emitida por normal, fixada para
todos os candidatos: referência prepared classificada por RGB mais próximo,
labels repetidos apenas para validação proxy 4×/8×. Medidas: área de classe
incorreta, perdas/excessos da região editada, borda, contato e topologia
4/8-conectada. Esse proxy não participa da escolha MSE e não constitui
quantizador geral ou certificado de topologia do original.

**3/4 compatíveis na área proxy; 1/4 contraexemplo principal:**

- local-brand-mag: normal estável, regret de área proxy 0/0;
- local-brand-pro: abstém para normal, áreas proxy iguais, regret 0/0;
- local-photo-c: normal estável, regret de área proxy 0/0;
- local-photo-a: start estável, mas área proxy piora
  **13.732,6875→13.733,75 px² em 4×** e
  **13.738,078125→13.738,78125 em 8×**. Regret **1,0625/0,703125 px²**.

A fotografia local-photo-c tem ressalva secundária: diagnóstico já existente
de pixels nativos com erro máximo de canal >8 dá regret **0/2 pixels**
(4×/8×) apesar da escolha normal ser melhor pela área de classes. É
discordância entre medidas, não regressão criada ao sair de normal. Não
alterar a tolerância existente nem esconder esse resultado. Assim, há
**19/20 compatíveis pela área independente principal**, mas **dois casos
locais com ressalvas quando consideradas todas as medidas**; não anunciar
19 aprovações irrestritas de segurança geométrica.

### Contraexemplo: cor contínua e classes podem discordar

Na arte abstrata local-photo-a, score(normal)−score(start) é positivo em
todas as condições: **+0,140551900864…+0,411650156975 RGB²**. A discordância
não vem de troca de ranking por amostragem. A classificação da região rosa
aumenta componentes 4/8-conectados: **30/14→38/22 em 4×** e
**39/25→56/38 em 8×**; furos permanecem zero. O erro máximo de borda não
muda. Perda de classe permanece igual, mas seu excesso aumenta
**2,5625/3,53125 px²**.

Tangente inicial muda de (−0,978444; +0,206514) para
(−0,969943; +0,243331). C1 e C2 mudam, sem mudança das âncoras e
**sem retração de handles**. A ordem de paths e a composição permanecem
iguais. Diagnóstico adicional, apenas de observação: mesmo SVG com fills
da cor alvo em preto e outros em branco, preservando ordem/geometria.
O preenchimento visível acrescenta **4,9375/4,46875 px²** e não remove área.

Esse diagnóstico **não prova desconexão vetorial**: seus componentes
4/8-conectados vão de **33/18→43/28 em 4×**, mas de **54/35→53/30 em
8×**. Logo, não confundir fragmentação cromática/antialias e conectividade
de uma máscara raster com uma nova ilha geométrica certificada. A evidência
sustenta um trade-off real nas medidas: deslocar a curva numa composição
suave multicor melhora a cor contínua média, mas amplia área/classe local.
Ainda não há mecanismo comum demonstrado a vários contraexemplos.

### Representação equivalente e reprodução

Para os contornos fechados físicos efetivos, testados três índices iniciais
(0, 1, metade) nos dois sentidos: **120 recuperações de subarco bit-exact**.
As tangentes originais correspondem à mesma geometria. Consultas reversas
tiveram desvio máximo de controle até **6,394885e−14 px**, e os **96 renders
de reversão**, em 2× fase (0,5;0,5) e 8× alinhado, foram byte-identical,
com os mesmos scores/rankings. Não foi repetida a reseleção nativa de cortes;
o escopo continua o mesmo subarco físico/mesmas amostras retidas.

Reprodução por estágios, a partir do diretório ChromaPath e do ambiente
Python/Node existente, sem gate ou instalação de dependências:

```text
python -B -m tools.development_oos_audit corpus
python -B -m tools.development_oos_audit trace
python -B -m tools.development_oos_audit evaluate
python -B -m tools.development_oos_review
python -B -m tools.development_oos_review --contact-case local-photo-a
python -B -m tools.development_oos_review --summary
python -B -m tools.development_oos_audit check
```

Corpos/inputs congelados e resultados existentes são reutilizados; evaluate
não refaz casos com oracle-report.json. A revisão pode repetir consultas
pequenas de reversão se executada novamente; não é necessário fazê-lo para
ler a decisão salva. Binários WASM/observador são os existentes, com hashes
registrados em subarcs-frozen.json. Origem das quatro imagens locais é
dependência explícita, não está embutida como material redistribuível.

### Decisão e checkpoint

**B — parcialmente generaliza.** Evidência positiva nos controlados e
controle correto de várias indistinções, mas a preferência estável sozinha
não garante melhora de toda medida independente nas imagens locais.
Não congelar ainda a candidata como aprovada para o 54+12. Não há evidência
de falhas repetidas suficiente para decisão C; também não há aprovação A.

Menor próxima investigação, **somente após decisão do usuário**: localizar
a discordância entre MSE integrada e área/fronteiras na composição suave
do contraexemplo principal, distinguindo classificação/antialias de geometria.
Não criar threshold, peso, candidato, score combinado ou exceção por arquivo.
A candidata permaneceu intacta nesta rodada.

Preservação atual: **201 testes Python passaram, sem skips** (196 existentes
+ cinco novos), incluindo as integrações opcionais WASM/Node existentes.
Os **36 SVGs de produção** coincidem com a baseline nas três coleções por
SHA256, sem regeneração. Os **3.479 arquivos das quatro famílias protegidas**
coincidem com o snapshot anterior: SHA256 agregado
ea50c544f5bb37a105ffb0dc834e0b2df68164ab067b38fe2b97e8609bf878f0.
Nenhum score novo sobre elas. Os 158 arquivos de código anteriores também
mantêm o hash agregado e689a334417f972329f480ca93387b967ae14356eda586466f4a34282003c3f3.
Não houve alteração de src/, Rust, produção ou parâmetros públicos.

Arquivos novos desta rodada: tools/development_oos_fixtures.py,
tools/development_oos_audit.py, tools/development_oos_review.py e
tests/test_development_oos.py; atualizados estes dois documentos.
Artefatos completos em outputs/backend-investigation/development-out-of-sample/:
preregistration.json, preregistration-validated.json, corpus-frozen.json,
subarcs-frozen.json, oracle-report.json, independent-review.json,
decision.json, tables.md, referências/rasters/traces/candidatos por entrada
e visible-fill-diagnostic.json no contraexemplo. Dirty state anterior
preservado; sem commit ou push.

## 2026-10-02 — Inventário out-of-sample: condição de parada da Parte I confirmada

### Escopo e resultado desta rodada

Inspecionar o workspace e resultados existentes antes de expandir a análise
pareada, preservando o protocolo aprovado. A Parte I exige parar se o único
corpus maior disponível for o 54+12 e registrar a escolha necessária entre
reutilização para desenvolvimento e preservação para validação final.

**Essa condição foi confirmada.** Não foi feita seleção de casos, geração
de candidatos, fit, render, cálculo de novos scores, regret ou novo gate.
Esta é uma conclusão sobre disponibilidade/proveniência dos dados, não
uma aprovação ou rejeição científica da generalização do oracle.

### Inventário sem escolher pelos scores

Identidades lidas dos campos case dos relatórios, cenas/resoluções/fases
dos geradores e arquivos existentes. Os resultados numéricos de candidatos
não foram usados para selecionar a expansão.

| Fonte em outputs/backend-investigation/ | Entradas distintas | Relação com o gate |
| --- | ---: | --- |
| junction-tip-geometry/report.json | 24 | arcs, tips, diagonals, seam × três tamanhos × duas fases |
| junction-tip-counterexamples/report.json | 18 | thin-lines, thin-neck, triple-junction × três tamanhos × duas fases |
| junction-tip-stress/report.json | 12 | inclined-neck, curved-stroke × três tamanhos × duas fases |
| junction-tip-regressions/report.json | 12 | as 12 amostras locais da baseline, incluindo seis fixtures determinísticas |
| splice-gap-geometry/report.json | 60 | 130 subtrechos, todos provenientes dessas entradas do gate |

São **54 controladas + 12 amostras**. Todos os 12 arquivos de imagem
presentes em samples/ e samples/fixtures/ constam na lista das regressões;
não há imagem adicional disponível ali. O gerador backend_experiment.py
usa exatamente as nove cenas existentes, tamanhos 96/192/384 e fases 0/0,5.
Os geradores de detalhes/robôs alimentam as amostras já incluídas nas 12.

Foram inventariados os **161 relatórios de primeiro nível** que contêm
identidades case em backend-investigation. As únicas identidades fora
da lista nominal do 54+12 foram três aliases de diagnósticos de contexto:

| Alias | Entrada verdadeira | Evidência de reutilização |
| --- | --- | --- |
| thin-lines | thin-lines-384-phase0.5 | fonte guard-barrier-counterexamples; input.rgba/prepared.png iguais aos de junction-tip-counterexamples; control.svg igual |
| rectangle-corner | thin-lines-384-phase0.5 | mesma entrada, outro ponto observado; mesmos inputs/prepared e control.svg |
| seam | seam-192-phase0.5 | fonte guard-barrier-geometry; inputs/prepared iguais aos de junction-tip-geometry; control.svg igual |

O quarto diagnóstico, vaca, também reutiliza a entrada vaca das regressões,
com input/prepared e SVG de controle iguais. A origem dos aliases está
explícita em tools/open_stroke_context.py:CASES. A comparação foi feita
por SHA256/bytes dos arquivos, não inferida apenas pelos nomes.

Também foram examinados os **12 report.json históricos em outputs/geometry/**:
suas identidades estão todas no conjunto controlado acima; nenhum diretório
com reference.svg nessa árvore tem identidade externa. As coleções
geometry-fringe-regression e geometry-regression-20260908 reutilizam os
mesmos 36 SVGs das 12 amostras, não representam novas imagens.

Os catálogos de 130 subtrechos e as representações cíclicas/invertidas são
observações derivadas do mesmo corpus. Outros tamanhos/fases já existentes,
trechos não usados pelo oracle ou versões de backend poderiam constituir
contrastes novos para o método, mas **não entradas externas ao gate**.
Não foram reclassificados como um corpus independente para contornar a Parte I.

### Pré-registro e decisão de generalização

**Lista escolhida antes de scores: nenhuma.** A expansão parou no inventário,
antes de escolher casos protegidos ou gerar novos resultados. Não existe
pré-registro de uma expansão avaliada nesta rodada.

Não atribuir A, B ou C à generalização: ela **não foi testada**. Continua
válida somente a decisão A limitada aos seis contrastes anteriores. Nada
nesta inspeção acrescenta evidência de utilidade, regret ou segurança
topológica fora deles. Protocolo MSE, fatores/fases/origens, variantes,
tangentes, fitter e fallback conceitual permanecem como estavam.

### Preservação verificada

- Suíte completa existente: **196 testes Python, 23,666 s, OK, sem skips**,
  com as integrações opcionais Rust/WASM/Node habilitadas pelo ambiente de
  testes. Não houve recompilação nem alteração de Rust.
- baseline_hashes conferiu **36/36 SVGs** nas coleções baseline, retained e
  previous_fresh: SHA256 coincide com o manifesto histórico; nenhuma
  execução de produção nem regeneração para esta conferência.
- Snapshot antes da edição documental: 158 arquivos versionados/não
  ignorados fora dos dois documentos e 4.776 artefatos nas quatro famílias
  junction-tip e nas coleções splice-raster-sampling, splice-raster-oracle
  e splice-tangent-oracle. A comparação antes/depois confirmou igualdade
  exata dos hashes agregados do código, desses artefatos e dos SVGs.
  Código: e689a334417f972329f480ca93387b967ae14356eda586466f4a34282003c3f3;
  artefatos: 62515c776d418e6b55cab5fbd854358483fe824b84b0a31b254cb6434e48e54d.
- Alterações preexistentes no dirty state preservadas. Nesta rodada,
  somente docs/experiments.md e docs/next-steps.md são editados.
  Sem gate 54+12, commit ou push.

### Menor próximo passo autorizado

Pedir uma decisão consciente sobre os dados, como exigido pela Parte I:

1. **Preservar o 54+12** e autorizar a preparação/fornecer entradas de um
   corpus independente de desenvolvimento; registrar os casos e trechos
   antes de qualquer score. Esta é a opção recomendada.
2. Autorizar explicitamente consumir um subconjunto do 54+12 para
   desenvolvimento, identificando a reutilização e a necessidade de uma
   futura validação independente.

Não chamar o 54+12 de holdout intocado: várias rodadas históricas já o usaram
na investigação. A preservação solicitada aqui é prospectiva para este
oracle, não apaga a exposição anterior. Não criar novas fixtures sem
explicitar a decisão para contornar a parada requerida.

Após resolver a disponibilidade, executar as partes A–H/J pendentes do
pedido: pré-registro, mesmas quatro variantes/deduplicação, 27 realizações
pareadas, sinais e rankings, fallback retrospectivo, validação independente
4/8× e regret/contraexemplos, amostra de representações equivalentes e
decisão A/B/C. Não alterar métrica ou adicionar thresholds para salvar a ideia.

## 2026-10-02 — Indistinção por amostragem: intervalos absolutos falham, margens pareadas sustentam A experimental

### Objetivo, condições fixadas e preservação da geometria

Investigar a estabilidade do score antes de definir abstensão. Os mesmos
17 candidatos geometricamente distintos nos seis contrastes; MSE RGB na
imagem composta inteira contra a mesma prepared nativa. Nenhum fit,
variante geométrica, peso, threshold de margem ou filtro novo.

Protocolo registrado em splice-raster-sampling/protocol.json antes dos
renders: fatores 2/4/8; fases em unidades de pixel de alta resolução
(0,0), (0,5;0), (0;0,5), (0,5;0,5), (0,25;0,25), (0,75;0,75),
(0,25;0,75), (0,75;0,25). Padding de um pixel de alta resolução;
controle adicional com padding de três pixels na fase (0,5;0,5).
São **27 realizações controladas por caso**: 24 fator×fase e três
mudanças inteiras de origem. Não são amostras aleatórias independentes.

O SVG original é mantido em coordenadas nativas (0,0), com todos os
paths, fills, transforms e ordem preservados. Só a janela de observação
muda: origem da viewBox = −(padding+fase)/fator. A geometria não recebe
translação; o clipping original do canvas é preservado. Verificaram-se
os atributos serializados de todos os paths e os hashes dos SVGs-fonte.

Um pixel nativo [x,x+1] ocupa na imagem renderizada o intervalo
`[padding+fase+fator*x, padding+fase+fator*(x+1)]`. Integra-se esse
mesmo footprint por áreas exatas de intersecção com as células RGB
de alta resolução, inclusive frações nas bordas. Float64, sem
requantização. É a integral da reconstrução constante em cada célula;
não se afirma conhecer a distribuição de cobertura dentro da célula.
Sem Lanczos, bicubic ou deslocamento posterior da imagem nativa.

### Controles de representação e origem

Gerados 459 PNGs experimentais: 51 controles alinhados, 357 novas
fases e 51 controles de origem inteira. Reutilizados os dados anteriores
de fit e validação; nova análise final reutiliza todos os renders em
cache. Fonte Rust, produção e SVGs candidatos originais intactos.

Ao comparar a janela padded com os renders alinhados anteriores,
**45/51 controles são RGB byte-identical**. As seis exceções são as
quatro variantes de arcs384 em 8× e as duas de triple em 8×; mudam
seis subpixels por render. Os mapas de diferença são **exatamente
iguais para todos os candidatos do mesmo caso/fator**. Em arcs384,
o delta de MSE comum é −0,000032507; em triple, −0,000022947.
Os pixels de arcs384 estão em y=462 (fora do trecho investigado);
os de triple próximos de (1998,1998), também fora do trecho local.

Isso é uma diferença raster observada mesmo sob deslocamento inteiro
da janela, com geometria idêntica; não foi assumido controle bit-exact
onde ele falhou. Não se atribuiu a uma decisão interna específica
de librsvg/Cairo sem instrumentá-la. Renderizador registrado pelo
controle: librsvg 2.62.91 através do helper sharp já existente.

No controle padding 1→3 com fase (0,5;0,5), **47/51 imagens
integradas são exatamente iguais**. Apenas arcs384 8× muda:
delta máximo 0,21875 níveis RGB e MSE +0,000295294 em todas as
quatro variantes. A alteração das margens pareadas é da ordem de
1e−14. Ambos os controles de origem entram no registro, sem esconder
diferenças por arredondamento ou tolerância. Os testes verificam
footprints fracionários, origem inteira e preservação das coordenadas.

### Distribuições descritivas: o score absoluto é uma medida confusa de empate

Para cada candidato: mínimo, máximo, média, desvio populacional (ddof=0),
amplitude observada; ranking completo e margem em cada realização.
Todos os 17 estão em splice-raster-sampling/tables.md e report.json.
Não são intervalos de confiança, nem um teste de hipótese estatístico.

Exemplos dos dois primeiros colocados do checkpoint anterior:

| Caso | Candidato | Mínimo | Máximo | Média | Desvio | Amplitude |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| arcs384 | final | 71,870134 | 82,103644 | 78,524162 | 3,405216 | 10,233510 |
| arcs384 | normal | 71,972553 | 82,214601 | 78,635451 | 3,408376 | 10,242048 |
| thin-neck | final | 59,644474 | 76,832768 | 69,489407 | 5,589512 | 17,188294 |
| thin-neck | normal | 63,910883 | 81,626515 | 74,122876 | 5,748238 | 17,715633 |
| seam | normal | 25,676830 | 30,921877 | 26,980562 | 1,543436 | 5,245047 |
| seam | final | 25,910414 | 31,120799 | 27,213081 | 1,527346 | 5,210384 |
| triple | inicial | 52,787064 | 61,597490 | 55,206233 | 2,624054 | 8,810426 |
| triple | normal | 52,828458 | 61,642039 | 55,247428 | 2,624143 | 8,813581 |
| arcs192 | normal | 84,885950 | 95,367608 | 91,289215 | 3,460257 | 10,481657 |
| arcs192 | final | 84,885599 | 95,367789 | 91,289825 | 3,460128 | 10,482190 |
| curved | único | 192,347903 | 208,734773 | 200,645137 | 4,311161 | 16,386870 |

**Os intervalos absolutos se sobrepõem em todos os casos com candidatos
distintos**, incluindo thin-neck. Isso também acontece dentro de
cada fator, exceto thin-neck em 8×. Portanto, a ideia literal de usar
apenas sobreposição de intervalos dos scores individuais falha nos
casos esperados: ela declara indistinção até nas melhorias inequívocas.
Não foi ampliada, filtrada ou ajustada para corrigir esse resultado.

O motivo está na variação compartilhada: uma realização de amostragem
move os scores de todos os candidatos quase juntos. A amplitude do
score absoluto pode ser muito maior que a diferença entre candidatos,
sem alterar qual é melhor quando ambos são avaliados na mesma grade.

### Margens pareadas: mesma MSE, mesmos dados, comparação na mesma realização

Separadamente dos intervalos absolutos, registrou-se para cada par
`MSE(outro, realização r) − MSE(candidato, realização r)`. Não é uma
nova métrica ou combinação de scores; é a diferença das mesmas MSEs
comparadas no mesmo fator/fase/origem. Não se usaram média, voto,
threshold, nível de confiança ou uma condição específica por fixture.

Para o primeiro/segundo anteriores, a identidade descritiva
`var(gap)=var(score1)+var(score2)−2cov(score1,score2)` foi confirmada,
com resíduo máximo 1,49e−14. Correlação observada dos scores dos pares:
0,9999517 a 0,99999998. Não é inferência populacional: somente explica
por que os intervalos não pareados confundem deriva comum com empate.

| Caso | Vencedor / rival | Gap mínimo | Gap máximo | Desvio do gap | Amplitude do gap | Margem anterior / amplitude |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| thin-neck | final / normal | +4,266409 | +4,868790 | 0,168217 | 0,602381 | 7,907 |
| arcs384 | final / normal | +0,089098 | +0,120938 | 0,008081 | 0,031840 | 3,485 |
| seam | normal / final | +0,198922 | +0,247580 | 0,016750 | 0,048658 | 5,088 |
| triple | inicial / normal | +0,035592 | +0,044549 | 0,001952 | 0,008957 | 4,621 |
| arcs192 | normal / final | −0,000351 | +0,002522 | 0,000667 | 0,002873 | 0,063 |
| curved | todos equivalentes | 0 | 0 | 0 | 0 | não aplicável |

A última coluna é somente uma razão descritiva; nenhum valor dela
vira cutoff de aceitação. Nos quatro casos de preferência robusta,
o mesmo candidato vence **todos os rivais em todas as 27 realizações**;
nenhum empate exato entre geometrias distintas, nem troca de vencedor.
As margens preservam o sinal, e a vantagem mínima é maior que a
amplitude observada do gap nos pares da tabela.

Em arcs192 não há dominante pareado. Normal vence a maioria das
realizações; final vence em 2× nas fases (0,5;0,5) e (0,75;0,75),
com gaps −0,000350952 e −0,000214100. O controle de origem inteiro
da primeira fase repete a troca. Há **duas condições distintas de
fase**, não três eventos independentes. Em 4/8× todas as fases ainda
preferem normal; isso não elimina a troca observada em 2×.
O residual ultrapassa largamente o erro aritmético de ~1e−14.
Classificação: indistinção prática, sem tolerância fixa criada.

Curved continua uma única geometria emitida para os quatro nomes de
variante. Dentro de cada realização suas MSEs são exatamente iguais;
variar amostragem altera o score comum, não inventa preferência.

### Fallback conceitual: dois resultados diferentes, sem implementação no pipeline

Simulada retrospectivamente a política pedida: se não há preferência
robusta, manter normal. Como a definição de robustez era justamente
o objeto do estudo, registraram-se explicitamente as duas leituras:

- Intervalos absolutos: robustez somente se o pior score do candidato
  ainda for menor que o melhor dos rivais. Nenhum candidato passa
  nas 27 condições; o fallback retorna normal em todos os casos.
- Comparações pareadas: robustez observada quando o mesmo candidato
  fica estritamente melhor que todos os rivais em cada realização
  compartilhada. Normal em arcs192/curved, final em thin-neck/arcs384,
  normal em seam, inicial em triple. Isso é retrospectiva da amostra,
  não política ativa de seleção nem garantia em fases não testadas.

Nenhum threshold numérico de margem: zero é apenas a ordem matemática
entre os scores. Não há epsilon, votação, média para escolher,
veto topológico ou ranking alterado. Esta comparação não foi usada
para produzir novo SVG; todos os candidatos permanecem os mesmos.

| Caso | Fallback absoluto | Regret área 4× / 8× (px²) | Fallback pareado | Regret área 4× / 8× (px²) |
| --- | --- | ---: | --- | ---: |
| arcs384 | normal | 3,0625 / 3,1875 | final | 0 / 0 |
| thin-neck | normal | 8,5 / 8,421875 | final | 0 / 0 |
| seam | normal | 0 / 0 | normal | 0 / 0 |
| triple | normal | 0,3125 / 0,421875 | inicial | 0 / 0 |
| arcs192 | normal | 0,0625 / 0 | normal | 0,0625 / 0 |
| curved | normal | 0 / 0 | normal | 0 / 0 |

Os regrets de área completa são iguais aos locais nesta comparação.
Logo, abstensão por intervalo absoluto descartaria ganhos reais:
não é uma política validada pela rodada. A leitura pareada mantém
os ganhos e identifica arcs192 sem uma tolerância ajustada à sua margem.

### Validação independente e regressões não mascaradas

Para os quatro candidatos classificados robustos pela leitura pareada,
reanalisadas as métricas salvas 4/8× contra referência ideal, sem usar
MSE para validá-las. Nenhuma geometria mudou durante as variações;
os SVGs-fonte atuais foram conferidos por hash. Não se refizeram fits
ou o gate amplo. O relatório guarda os valores dos rivais e regrets
por região, cobertura, componentes, furos e contatos.

Arcs384 final: área local 8× 18,859375→15,671875; média de borda
0,183757→0,155161 px; falta local de foreground 6,21875→0 px².
Thin-neck final: área 25,453125→17,03125; borda média
0,220924→0,149306 e máxima 0,790569→0,673146 px; falta local
11,125→2,125 px². Ponte e topologia preservadas. Seam normal tem
regret zero em área/borda e mantém contato, cobertura e topologia.

Trade-offs existentes **não foram escondidos pela abstensão**:
regret de intrusão completa 8× 3,03125 px² em arcs384 final e
0,59375 em thin-neck final, apesar da melhora do erro total.
Triple inicial melhora área 416,625→416,203125 e borda média da
região azul 2,778743→2,766749 px, mas a média da silhueta piora
0,000023596 px; intrusão +0,015625 px²; contato azul/coral
236,875→236,625 px. Não são melhorias universais de toda métrica.

Triple mantém zero novo furo; componente extra em contagem
4-connected 4× continua um isolamento raster. A prova vetorial
anterior permanece válida para o SVG intacto: existe segmento azul
contínuo até o componente principal, sem cruzamento de contorno.
A franja preexistente continua, não é corrigida pela estabilidade do score.
Curved e arcs192 não recebem um benefício geométrico inventado.

### Decisão e menor próximo experimento

**A — justificável pelos dados observados para a leitura pareada.**
A variação da diferença entre candidatos avaliados na mesma grade
separa as quatro preferências úteis da indistinção em arcs192 e do
empate exato em curved, sem threshold de margem. Isso sustenta
estudar uma expansão experimental dessa comparação com fallback
conceitual para normal quando não houver dominância observada.

**A hipótese baseada apenas em intervalos dos scores absolutos foi
rejeitada:** ela não distingue nem thin-neck. Não apresentar esta
rodada como aprovação dessa interpretação ou de uma regra universal
de abstensão. A normalização anterior continua um checkpoint parcial;
o avanço aqui é sobre a viabilidade do diagnóstico de indistinção.

Próximo passo: medir se as margens pareadas e o fallback conceitual
generalizam num conjunto experimental maior, antes de projetar uma
política operacional ou integrar produção. O conjunto de 27 condições
é finito e determinístico; não fornece confiança estatística ou prova
para todas as fases/resoluções. Não escolher agora um cutoff pela
razão margem/amplitude, reduzir condições por conveniência ou ocultar
os trade-offs independentes. Nenhuma expansão foi executada nesta rodada.

**196 testes Python passaram sem skips: 191 preservados + cinco novos.**
36/36 SVGs de produção idênticos por hash nas três coleções existentes,
sem regenerar produção. Rust, src/, fitter e parâmetros públicos
inalterados. Sem gate 54+12, 130 subtrechos, commit ou push.

Novos arquivos: tools/splice_raster_sampling_audit.py e
tests/test_splice_raster_sampling_audit.py. Atualizados somente os
dois documentos de checkpoint além deles. Artefatos em
outputs/backend-investigation/splice-raster-sampling/:
protocol.json, controls-report.json, report.json, tables.md,
catálogos e resultados por caso. Desvios estatísticos são descritivos;
não foi adicionada política ao pipeline. Dirty state anterior preservado.

## 2026-10-02 — Oracle com integração na grade nativa: parcialmente robusto (B)

### Hipótese própria e reaproveitamento do checkpoint

A decisão C anterior continua válida para MSE aplicada diretamente
contra prepared expandida. Esta rodada avalia a hipótese autorizada de
observar todos os candidatos na mesma grade nativa depois de integrar
a cobertura. Fórmula RGB MSE, referência, pesos e candidatos mantidos.

Usaram-se exclusivamente os 17 candidatos e 68 renders 1/2/4/8× já
existentes. Antes da análise, verificaram-se hashes de todos os PNGs,
SVGs candidatos e imagens preparadas contra os registros anteriores.
Os scores integrados salvos foram reutilizados; nenhuma nova seleção
de cortes, fit, estimador, variante ou render foi necessária.

Redução fixa: média exata dos blocos 2×2, 4×4 ou 8×8 em float64,
sem requantização, filtros adicionais ou conversão de espaço de cor.
Depois, a mesma MSE RGB na imagem inteira contra prepared nativa.
1× é uma observação de referência; não se exige concordância com ela.
Não se criaram média de scores, votação, thresholds ou abstensão.

### Convergência dos scores e das escolhas

Todos os 17 conjuntos de quatro scores estão em
`outputs/backend-investigation/splice-raster-integrated/tables.md`.
O report.json registra mudanças assinadas/absolutas e relativas
entre fatores, contra 1× e até 8×. O percentual usa como denominador
o score do fator anterior, não a margem entre candidatos.

| Caso | Ranking 2×→1× | Ranking 4×→1× | Ranking 8×→1× | Margens 2/4/8×, RGB² |
| --- | --- | --- | --- | --- |
| arcs-384 .5 | F<N<I<A | F<N<I<A | F<N<I<A | 0,119056 / 0,120938 / 0,110956 |
| arcs-192 .5 | N<F<A<I | N<F<I<A | N<F<I<A | 0,000615 / 0,000443 / 0,000181 |
| thin-neck-192 .5 | F<N | F<N | F<N | 4,868790 / 4,800413 / 4,763252 |
| curved-stroke-192 .5 | N único | N único | N único | sem segundo colocado |
| seam-384 0 | N<F<I<A | N<F<I<A | N<F<I<A | 0,233584 / 0,246186 / 0,247580 |
| triple-junction-384 0 | I<N | I<N | I<N | 0,043828 / 0,043721 / 0,041393 |

N=normal, I=inicial, F=final, A=ambas. Aliases geométricos continuam
thin-neck N=I/F=A; curved todos=N; triple N=F/I=A.
**Vencedores iguais nas três escalas em seis de seis casos; ranking
completo igual em cinco de seis.** A exceção é somente I/A de arcs192.

Evidência de estabilização numérica, sem afirmar limite matemático:

- arcs384 F: scores 76,707477 / 79,476107 / 81,341315 / 82,103677;
  passos 2→4 e 4→8: +1,865208 e +0,762362, ou +2,346878% e
  +0,937238%. O último passo tem ~40,9% da magnitude do anterior.
- thin-neck F: 75,784713 / 75,722954 / 76,826102 / 76,832768;
  último passo +0,006666 (+0,008676%), muito menor que +1,103148.
- seam N: 25,774966 / 25,676830 / 25,822036 / 25,762836;
  último passo −0,059200 (−0,229261%), versus +0,145206 anterior.
  Não é sequência monotônica; ranking e margem permanecem estáveis.
- triple I: 54,772361 / 53,321820 / 52,897849 / 52,787087;
  último passo −0,110762 (−0,209388%), ~26,1% do passo anterior.
- curved N único: 217,597918 / 208,734773 / 206,047677 / 205,683600;
  último passo −0,364077 (−0,176695%), ~13,5% do passo anterior.
- arcs192 N: 85,912896 / 92,329177 / 93,671440 / 95,367608;
  passos +1,342263 (+1,453780%) e +1,696168 (+1,810763%).
  O último passo cresce: este caso **não demonstra estabilização
  monotônica do score absoluto**. A distância N/F, porém, diminui.

Scores podem aumentar com supersampling. A hipótese exige consistência
da comparação entre candidatos, não diminuição automática da MSE ou
igualdade com 1×. Só três fatores ampliados não provam convergência
ao limite contínuo nem autorizam um threshold de estabilidade.

### arcs-384: cobertura integrada versus variação intra-pixel

F vence com o mesmo ranking completo em 2/4/8×→1×. Margens próximas,
mas não idênticas: 2→4 aumenta 1,580623%; 4→8 diminui 8,253453%.
A diferença de ~0,01 RGB² não muda a preferência nem a validação
independente. Não se escolheu um fator para favorecer F.

Decomposição F−N da identidade já validada:

| Fator | Erro da cor média integrada | Variação intra-pixel | Diferença direta |
| --- | ---: | ---: | ---: |
| 1× | −0,172559950087 | 0 | −0,172559950087 |
| 2× | −0,119056136520 | +0,155368663647 | +0,036312527127 |
| 4× | −0,120937965534 | +0,102861104188 | −0,018076861346 |
| 8× | −0,110956407807 | +0,101649994651 | −0,009306413156 |

MSE direta = MSE da média + variância RGB interna dos blocos.
A média representa a cor integrada de cobertura observável no pixel
nativo; a variância registra como essa cor se distribui entre seus
subpixels. O protocolo integrado elimina o segundo termo sem mudar
a fórmula da métrica. Em 2× esse termo superava o ganho da média;
na grade comum F permanece melhor em todos os fatores. Resíduos da
identidade das diferenças no caso: no máximo 1,4211e−14 RGB².
Isso sustenta a causa protocolar da inversão anterior, não uma
alegação de que toda preferência da MSE representa melhora geométrica.

### arcs-192: equivalência prática permanece sem resolução

1× prefere A; todos os fatores integrados preferem N. Dentro dos
fatores ampliados, I/A trocam de ordem de 2 para 4×. A margem N/F
encolhe 28,02% e depois 59,04%: 0,000615438 → 0,000442999 →
0,000181454. Não é evidência de preferência geométrica inequívoca.

Diferenças RGB integradas A−N na imagem inteira:

| Fator | Pixels nativos diferentes | Maior delta de canal | Soma de deltas absolutos RGB | Rótulos diferentes |
| --- | ---: | ---: | ---: | ---: |
| 1× | 7 | 1 | 14 | 0 |
| 2×→1× | 14 | 0,5 | 7,5 | 0 |
| 4×→1× | 39 | 0,1875 | 7 | 0 |
| 8×→1× | 52 | 0,09375 | 4,953125 | 0 |

F−N em 8×→1×: 15 pixels diferentes, maior delta 0,03125 e soma
0,59375 níveis RGB. Mais pixels podem ter diferenças fracionárias
enquanto a magnitude total diminui; não se arredondou para esconder
isso. Todos os candidatos mantêm os mesmos rótulos binários depois
da integração. Classificação: **equivalência prática**, com ranking
residual instável; não empate exato, nem regra nova de desempate.

### Regret independente, cobertura, contato e topologia

Cada escolha feita em 2/4/8×→1× foi confrontada com todas as variantes
em referências ideais independentes 4× e 8×: 36 confrontos. Valores
de área local são recortes do render completo, não os antigos
viewports que diferiam ocasionalmente por 1/16 px².

| Caso | Escolha integrada | Área local 4× / regret (px²) | Área local 8× / regret (px²) |
| --- | --- | ---: | ---: |
| arcs-384 | F | 15,625 / 0 | 15,671875 / 0 |
| arcs-192 | N | 43,125 / 0,0625 | 42,03125 / 0 |
| thin-neck | F | 17,1875 / 0 | 17,03125 / 0 |
| curved-stroke | N único | 177,0625 / 0 | 176,453125 / 0 |
| seam | N | 19,375 / 0 | 18,921875 / 0 |
| triple | I | 417,1875 / 0 | 416,203125 / 0 |

Regret de área da imagem inteira é igual ao regret local nesta tabela.
Não se repetiu a afirmação anterior de zero para todos em 4×: arcs192
N tem excesso 0,0625 px² versus I/A, e de borda média 0,000334680 px.
Em 8×, área e borda são iguais entre todos os candidatos desse caso.

Arcs384 F reduz área completa 8× de 732,25 para 729,0625 px²,
borda média local 0,183757→0,155161 px e falta local de foreground
6,21875→0. Thin-neck F reduz área completa 260,921875→252,546875,
borda média 0,220924→0,149306 e falta local 11,125→2,125 px².
Regret de borda média/máxima dessas escolhas é zero por região;
ponte, componentes e ausência de furos continuam preservados.

Medidas individuais não são todas mínimas: regret de intrusão completa
8× é 3,03125 px² em arcs384 F e 0,59375 em thin-neck F, enquanto
o erro total de cor e a falta de cobertura diminuem. São trade-offs
dos candidatos existentes, explicitados separadamente; não entraram
em um score combinado. Cobertura opaca do canvas não foi confundida
com foreground correto. Todas as decisões continuam cobrindo o canvas.

Triple I mantém ganho de área, melhora a borda média da região azul
2,778743→2,766749 px e seu máximo 35,5→35,375 em 8×; a média da
silhueta piora 0,000023596 px. Intrusão adicional relativa ao mínimo:
0,015625 px²; contato azul/coral 236,875→236,625 px. Não declarar
melhora de toda medida. Sem novo furo; contagem azul 4-connected
23→24 em 4× e 32→32 em 8×, 8-connected igual nas duas variantes.
A prova vetorial anterior foi reaproveitada: segmento azul contínuo
do pixel aparentemente isolado até o componente principal, sem
cruzamento de contorno. A integração não resolve a franja preexistente,
mas também não seleciona uma nova ilha vetorial comprovada.

Seam preserva N e tem regret zero em área/borda/cobertura. Curved
permanece candidato único; suas falhas preexistentes não foram
investigadas ou consideradas resolvidas. Contatos completos, furos,
componentes e regrets por região estão no report.json, sem agregação
em uma regra de escolha.

### Decisão B, limites e próximo checkpoint

**B — protocolo parcialmente robusto.** A grade comum resolve a
inversão material de arcs384 e mantém as escolhas úteis em todos os
fatores ampliados. Ainda há equivalência prática sem tratamento em
arcs192: ranking completo varia, margem diminui, score absoluto não
mostra contração monotônica e existe regret raster de 1/16 px² em 4×.
Por isso não se declara A nem prontidão para expansão irrestrita.
Também não se repete C para esta hipótese: não surgiu troca material
do vencedor entre os fatores integrados nem perda topológica vetorial
nova comprovada. A classificação é sustentada apenas pelos seis
contrastes atuais, não por um limite contínuo ou pela coorte ampliada.

O menor próximo estudo é caracterizar equivalência observacional e
significância da margem na grade nativa usando os mesmos candidatos,
antes de formular abstensão e ampliar. Esta rodada não implementa
tolerância, veto, voto, filtro ou peso adicional. A variante direta
rejeitada permanece rejeitada; o protocolo integrado fica experimental.

**191 testes Python passaram sem skips; 36/36 SVGs de produção
idênticos por hash** nas coleções existentes, sem regeneração.
Rust, fitter, src/ e pipeline inalterados. Não foram executados gate
54+12, 130 subtrechos ou novos fits/renders; sem commit/push.

Único código novo: tools/splice_raster_integrated_audit.py. Os testes
existentes de média exata, identidade da variância e ausência de
tolerância implícita já cobrem as operações reaproveitadas. Alterados
apenas este documento e docs/next-steps.md além da nova ferramenta.
Artefatos em outputs/backend-investigation/splice-raster-integrated/
(protocol.json, report.json, tables.md), com hashes das fontes e
68 renders verificados. Alterações anteriores preservadas.

## 2026-10-02 — Robustez do oracle RGB: conflito material de resolução, não expandir

### Escopo, dados reutilizados e protocolo

Continuação do oracle anterior, não uma nova busca de variantes. Os mesmos
17 candidatos geometricamente distintos nos seis contrastes: 4/4/2/1/4/2.
Normal/inicial/final/ambas são N/I/F/A abaixo. MSE RGB na imagem composta
inteira, canais com pesos iguais, sem normalização por 255, sem ajuste de
pesos, tolerância de empate, voto ou veto. Critérios independentes nunca
entram na escolha. A referência primária continua sendo prepared.png.

Para comparar diretamente em s=1/2/4/8, cada pixel preparado é repetido
em um bloco s×s (zero-order hold). Isso explicita a extensão da referência
nativa: não se dispõe de verdade subpixel na entrada e não se inventou
referência ideal para selecionar. Para escala comum, aplica-se a média
exata de cada bloco s×s do render, em float64, sem arredondar de volta
para uint8; calcula-se a mesma MSE contra prepared nativa. Ambos os
procedimentos foram fixados e registrados antes de comparar vencedores.

SVG completo, fill, ordem e sobreposição reais preservados. Renders 1×,
4× e 8× reutilizados; somente 17 candidatos e seis referências ideais
faltantes foram renderizados em 2×. As referências ideais são exclusivas
da validação independente. Os subarcos, controles salvos e resultados
da retração já existente foram reutilizados; zero novo fit/candidato.

### Rankings completos e margens

Cada célula mostra ranking crescente de MSE e margem do primeiro para
o segundo, em RGB². Aliases: thin-neck N=I, F=A; curved todos=N;
triple N=F, I=A. Um único candidato não tem segundo colocado/margem.

| Caso | Nativo (direto=comum) | Direto 2× | Direto 4× | Direto 8× |
| --- | --- | --- | --- | --- |
| arcs-384 .5 | F<N<I<A; 0,172560 | **N<F<I<A; 0,036313** | F<N<I<A; 0,018077 | F<N<I<A; 0,009306 |
| arcs-192 .5 | A<I<F<N; 0,001248 | F<N<A<I; 0,001164 | F<N<I<A; 0,000097 | N<F<I<A; 0,000131 |
| thin-neck-192 .5 | F<N; 5,033565 | F<N; 4,254487 | F<N; 4,026880 | F<N; 4,048693 |
| curved-stroke-192 .5 | N único | N único | N único | N único |
| seam-384 0 | N<F<I<A; 0,221167 | N<F<I<A; 0,234711 | N<F<I<A; 0,260393 | N<F<I<A; 0,258292 |
| triple-junction-384 0 | I<N; 0,038278 | I<N; 0,045217 | I<N; 0,047618 | I<N; 0,046240 |

| Caso | Render 2× → nativo | Render 4× → nativo | Render 8× → nativo |
| --- | --- | --- | --- |
| arcs-384 | F<N<I<A; 0,119056 | F<N<I<A; 0,120938 | F<N<I<A; 0,110956 |
| arcs-192 | N<F<A<I; 0,000615 | N<F<I<A; 0,000443 | N<F<I<A; 0,000181 |
| thin-neck | F<N; 4,868790 | F<N; 4,800413 | F<N; 4,763252 |
| curved-stroke | N único | N único | N único |
| seam | N<F<I<A; 0,233584 | N<F<I<A; 0,246186 | N<F<I<A; 0,247580 |
| triple | I<N; 0,043828 | I<N; 0,043721 | I<N; 0,041393 |

Todos os scores individuais (68 candidato×escala), bordas da silhueta
e de cada cor, área incorreta, falta de foreground, cobertura opaca,
componentes/furos e contatos estão lado a lado em
`outputs/backend-investigation/splice-raster-stability/tables.md`,
com precisão completa e rastreabilidade dos renders em report.json.
Cobertura opaca não significa cobertura correta do foreground.

### arcs-384: inversão material em 2× e causa quantitativa

Direto 2×: MSE N=114,387901589; F=114,424214116. A seleção prefere N,
mas a área local incorreta ideal é **18,5 versus 15 px²**: regret
independente de **3,5 px²**. Não é apenas um empate como arcs-192.
Após média para nativo: MSE N=79,595163275; F=79,476107138, escolhe F.

Para a referência repetida, vale exatamente:

`MSE_direta = MSE_após_média + variância_RGB_interna_dos_blocos`.

Em 2×, F−N no termo da média = −0,119056136520; F−N na variância
= +0,155368663647; soma = +0,036312527127, que inverte a decisão.
A identidade foi conferida nos 68 estados, erro máximo 2,8422e−14.
Portanto, não é ruído aritmético: a comparação direta com referência
nativa expandida também penaliza distribuição subpixel dentro de cada
pixel, e não apenas a cor integrada que esse pixel observa.
Conclusão limitada a este protocolo explícito; não se testaram outros
interpoladores nem se escolheu um deles depois de conhecer vencedores.

Área local N/F nos recortes do render completo em 1/2/4/8×:
16/19; 18,5/15; 18,6875/15,625; 18,859375/15,671875 px².
Borda média N/F: 0,134199/0,150215; 0,159813/0,130401;
0,172587/0,145501; 0,183757/0,155161 px. O máximo não piora.
A melhora média de borda também depende da resolução: não vale em 1×.

O saldo nativo +3 não significa três pixels novos isolados: são
**seis novos erros menos três corrigidos**. Coordenadas globais 0-based:

- novos: (191,158), (192,158), (193,158), (194,158), (204,160), (206,161);
- corrigidos: (199,159), (200,159), (203,160).

Há deslocamento geométrico real, não arredondamento de uma unidade.
Nos seis novos, a referência antialiasada é classificada como fundo;
F cruza o meio da mistura branco/coral, passando a ser classificado
como coral. Exemplo (191,158): referência [248,185,172], N [251,221,215],
F [247,174,159]. F aproxima a cor contínua mas recebe rótulo binário
incorreto. Esses seis rótulos continuam N=fundo/F=coral após reduzir
2/4/8×. Os blocos de subpixels mostram outra informação: em 8×,
erros N→F nos seis blocos são 16→0, 16→0, 20→0, 20→4, 19→12,
**12→15**. O último é piora local real, não foi escondido na análise.
Nos três corrigidos: 29→8, 29→8, 26→11. O ganho agregado não implica
melhora em todo ponto. Relatório de pixels registra RGB, projeção da
mistura, MSE individual, rótulos e rastreio completo em cada escala.

### arcs-192: preferência fraca, empate visual prático

Os sete pixels nativos N→A são (84,24), (78,25), (74,26), (67,28),
(68,28), (50,39), (49,40). Delta RGB=[0,+1,+1], exceto (67,28),
onde é [0,−1,−1]. Nenhum rótulo binário muda. Em 2×, seis dos sete
blocos ficam exatamente iguais entre N/A; o residual em (67,28)
permanece de uma unidade. Em 4/8×, diferenças integradas podem trocar
de sinal: em (84,24), G de A−N é −0,0625 em ambas as escalas.
A deixa de vencer em todas as escalas ampliadas e após downsample.

Área local igual em 1× (37), 2× (42,75) e 8× (42,03125 px²).
No recorte do render completo 4×, N/F=43,125 e I/A=43,0625;
o render antigo do viewport local tinha 43,125 para todos. Esse
1/16 px² revela sensibilidade do rasterizador ao contexto de viewport,
não um novo fit. Comparações atuais usam sempre recorte do render
completo. Algumas áreas de thin-neck também diferem 1/16 px² do
viewport antigo; números históricos não foram sobrescritos.

Preferência por A **não robusta**; empate visual prático, não igualdade
exata de pixels. Nenhuma tolerância de empate foi implementada.

### Triple: falso isolamento por conectividade 4, ligação vetorial mantida

Componentes azuis N/I em 1/2/4/8×: 5/5, 16/16, 23/24, 32/32.
Com conectividade 8: 1/1, 2/2, 2/2, 2/2. Sem furo novo. A referência
ideal possui um componente azul sem furos em todas as escalas.
Logo já existem franjas/fragmentações diferentes da referência; esta
rodada não as resolveu nem declarou toda a topologia correta.

O pixel 4× (887,886), centro nativo (221,875;221,625), já é azul
[20,61,105] tanto em N como I. O vizinho acima muda de
[123,80,90] para [130,81,88], cruza a classificação azul/coral e
desliga o contato lateral. Contagem 4-connected transforma o pixel
em componente de área 1. O vizinho diagonal superior esquerdo ainda
pertence ao componente principal (746381 subpixels na variante I).

Verificação antes de rasterizar: resolveram-se as interseções de todas
as cúbicas com o segmento entre os dois centros. **Zero interseções**
em N e I; classificação pelo winding/fill/ordem real permanece azul
em ambas. Portanto há uma ligação vetorial contínua, não apenas uma
suposição por contato diagonal no raster. O diagnóstico considera
os subpaths e fechamento; tolerância numérica das raízes 1e−9, sem
relação com seleção. Testes sintéticos cobrem curvas, furos e pintura.

A ilha nova é artefato da classificação antialiasada com conectividade
4; a franja azul subjacente é real e preexistente. Na referência,
esse pixel é coral. Não se atribuiu o artefato à própria referência.
I mantém ganho pequeno de área em 8×: 416,625→416,203125 px²,
mas borda média da silhueta 0,0738371→0,0738607 e contato azul/coral
236,875→236,625 px não são melhora unânime. Máximo de borda igual.
Não se implementou veto nem se alegou garantia topológica global.

### Concordância e invariância

| Caso | Classificação desta rodada |
| --- | --- |
| thin-neck | Concordância forte: F vence em todas as escalas/protocolos, área/borda melhoram; ponte e topologia preservadas |
| seam | Concordância forte: N sempre vence; restauração não recebe preferência espúria |
| curved-stroke | Empate exato: único resultado, nenhuma preferência inventada; falhas preexistentes intactas |
| arcs-192 | Empate visual prático; ranking fraco/instável, não ganho geométrico comprovado |
| arcs-384 | Conflito de resolução material; escolha direta 2× pior por área |
| triple | Conflito topológico raster aparente esclarecido; escolha estável, ganho pequeno de área e borda mista |

Margens thin-neck >4 RGB² em todas as comparações; arcs-192 <0,00125.
Seam tem margem ~0,22–0,26, arcs-384 decai/inverte na avaliação
direta. Isso não autoriza um threshold universal de margem: área do
canvas e extensão da mudança também influem na média global.

Reutilizadas as 120 representações já existentes (cinco origens × dois
sentidos × com/sem colineares × seis casos), recuperando ajustes do
cache e emitindo as mesmas geometrias. 88 renders faltantes dessas
representações foram gerados, sem novos candidatos. **960/960 rankings
idênticos, diferença máxima de score zero**, nos dois protocolos e
quatro escalas. 1440 comparações candidato restaurado×representação×
escala com RGB byte-identical. O normal é o resultado salvo fixo em
todas as representações, não um novo refit. A invariância comprovada
é da decisão sobre esses subarcos físicos, não de find_splice_points.

### Decisão, validação e retomada

**C — oracle inseguro para expansão com a robustez exigida.**
Arcs-384 tem uma inversão material, portanto abstensão apenas nos
empates de arcs-192 não basta para aprovar. A versão de comparação
em escala comum é um diagnóstico promissor e estável nos contrastes
relevantes, não uma correção aprovada por ter vencido esta análise.
Não rejeitar toda comparação raster como ideia; rejeitar a alegação
de robustez à escala do oracle atual e não expandir agora.

Menor próximo estudo, se autorizado: formalizar a medida de observação
de um pixel nativo (cor integrada versus amostra subpixel repetida)
e verificar o protocolo de escala comum como hipótese própria nos
mesmos dados, antes de qualquer seleção/abstensão ou expansão.
Não empilhar pesos, thresholds, votos ou exceções e não reabrir a
restauração global de tangentes/álgebra P5/P1 encerradas.

**191 testes Python passaram, sem skips: 187 anteriores + quatro novos.**
36/36 SVGs de produção idênticos por SHA-256, nas coleções baseline,
retida e última geração anterior; não se regenerou produção nesta
rodada. Rust/fitter/fontes de produção inalterados; suíte Rust não
repetida. Sem gate 54+12, 130 subtrechos, commit ou push.

Arquivos desta rodada: tools/splice_raster_stability_audit.py,
tools/splice_raster_representation_audit.py, tools/splice_raster_pixel_audit.py,
tests/test_splice_raster_stability_audit.py e estes dois documentos.
Artefatos: outputs/backend-investigation/splice-raster-stability/
(protocol.json, report.json, tables.md, relatórios por caso),
splice-raster-representations/report.json e splice-raster-pixels/report.json.
Dirty state anterior preservado; nenhuma edição em src/ ou produção.

## 2026-10-02 — Oracle de seleção pelo raster composto: acerta área 8×, gate incompleto

### Pergunta, protocolo fixado e isolamento

A restauração global de tangentes permanece rejeitada. Não se investigou
estimador novo. Esta rodada compara somente quatro estados **já salvos**:
normal = B do oracle anterior; inicial = start; final = end; ambas = both.
O original completo A não é candidato, não houve novo fit, reinserção,
seletor, threshold, regra geométrica ou execução Rust/backend.

**Métrica primária fixada antes de comparar vencedores:** MSE RGB no
tamanho original, três canais com pesos iguais:
sum((SVG_composto_RGB − prepared_RGB)²) / (3 × largura × altura).
O domínio é a imagem completa, inclusive o contexto real dos paths;
o score do patch anterior é mostrado separadamente, sem influir na
escolha. Comparar a imagem inteira evita excluir por janela uma
alteração da mesma curva ou de seu antialias. O fator de normalização
é igual entre candidatos do mesmo caso; não comparar scores absolutos
entre fixtures como se fossem equivalentes em dificuldade.

O ranking usa a soma inteira exata dos quadrados RGB, evitando
arredondamento da média. Empate exato mantém normal, depois inicial,
final, ambas. Nenhuma tolerância, threshold ou peso foi ajustado após
o resultado. O protocolo está persistido em metric.json e no código.

A prepared.png de cada caso é **byte a byte igual** à input.rgba que
alimentou a sonda; alpha = 255 em todos os pixels. Essa é a referência
da seleção. **Não** se usou a referência vetorial ideal ampliada,
segmentação limpa ou erro de área anterior para escolher o vencedor.

### Composição e equivalência dos candidatos

Renderizados em 1× os SVGs completos já existentes, preservando path
inteiro, fill, transformações, ordem, vizinhos e sobreposição.
Reutilizados os renders compostos 4×/8× e a referência geométrica
salva somente na validação independente. A sonda confirma o hash do
script/relatório anterior, registra hashes das imagens/SVGs, e verifica
igualdade do SVG completo nos grupos de equivalência, não apenas C1/C2.

São **17 candidatos geométricos distintos**, não 24:
arcs384 4; arcs192 4; thin-neck 2 (normal=inicial, final=ambas);
curved-stroke 1 (todos iguais); seam 4; triple 2 (normal=final,
inicial=ambas). O agrupamento usa os controles **emitidos**, após
retract_handles. Nenhuma variante nova foi criada. O primeiro passe
produziu 17 renders nativos; a consolidação posterior reutilizou
todos com hash conferido, zero render adicional.

### Scores e escolhas

MSE em unidades RGB², imagem completa 1×; menor é melhor.
Identidades exatas dos casos continuam as da coorte anterior:
arcs384 .5/c4/s10, arcs192 .5/c1/s13, thin-neck192 .5/c1/s16,
curved192 .5/c3/s6, seam384 0/c3/s9, triple384 0/c3/s10.

| Caso | Normal | Inicial | Final | Ambas | Escolhido |
| --- | ---: | ---: | ---: | ---: | --- |
| arcs-384 | 76,88003653 | 76,90261276 | 76,70747658 | 76,95972810 | final |
| arcs-192 | 85,91289605 | 85,90141240 | 85,90416124 | 85,90016457 | ambas |
| thin-neck-192 | 80,81827799 | 80,81827799 | 75,78471318 | 75,78471318 | final (=ambas) |
| curved-stroke-192 | 217,59791848 | 217,59791848 | 217,59791848 | 217,59791848 | normal (todos iguais) |
| seam-384 | 25,77496564 | 26,12107340 | 25,99613218 | 26,36539714 | normal |
| triple-junction-384 | 54,81063956 | 54,77236147 | 54,81063956 | 54,77236147 | inicial (=ambas) |

Diferença MSE escolhido − normal:
arcs384 −0,17255995; arcs192 −0,01273148;
thin-neck −5,03356481; curved-stroke 0; seam 0;
triple −0,03827809.
O regret no próprio score é zero por construção do argmin:
**isso não é evidência de validação independente**.

### Validação independente e regret

Área local de cor incorreta contra a referência geométrica em 8×,
já utilizada nas rodadas anteriores. O ranking desta tabela não foi
consultado pelo oracle. Valores em px².

| Caso | Normal | Escolhido | Melhor disponível | Delta vs. normal | Regret |
| --- | ---: | ---: | ---: | ---: | ---: |
| arcs-384 | 18,859375 | 15,671875 | final: 15,671875 | −3,187500 | 0 |
| arcs-192 | 42,031250 | 42,031250 | todos: 42,031250 | 0 | 0 |
| thin-neck-192 | 25,390625 | 17,031250 | final/ambas: 17,031250 | −8,359375 | 0 |
| curved-stroke-192 | 176,453125 | 176,453125 | um único candidato: 176,453125 | 0 | 0 |
| seam-384 | 18,921875 | 18,921875 | normal: 18,921875 | 0 | 0 |
| triple-junction-384 | 416,625000 | 416,203125 | inicial/ambas: 416,203125 | −0,421875 | 0 |

Regret de área é escolhido − mínimo disponível, sem selecionar o
oracle por essa área. **Zero nos seis casos em 4× e 8×**, tanto na
janela local quanto na imagem completa. No thin-neck, o delta de área
completa 8× é −8,375000; a diferença de 0,015625 frente à janela vem
da rasterização na margem. Em arcs192, a área completa em 4× melhora
0,062500, mas em 8× todos empatam; não chamar isso de ganho estável.

Borda é medida separadamente com geometry_metrics: distância simétrica
entre bordas de máscaras, média/p95/máximo por cor e silhueta, em
pixels da entrada. É aproximação raster, não Hausdorff vetorial exato.
O oracle não consultou essas medidas. Regret do pior máximo de borda
também é zero em 4×/8×; os detalhes por região estão no relatório.

- arcs384, coral 8×: média 0,18375671→0,15516125 px;
  máximo 0,67314559 permanece. A melhora de área tem suporte de borda.
- thin-neck, azul 8×: média 0,22033587→0,14930557;
  máximo 0,79056942→0,67314559 px.
- arcs192: média 0,26328811 e máximo 0,79056942 iguais.
- curved-stroke e seam: sem alteração, pois o vencedor é normal.
- triple, azul 8×: média 2,77874327→2,76674938;
  máximo 35,5→35,375 px. Coral: média 0,82130438→0,82028794;
  máximo 9,48683262 igual. Persistem grandes erros preexistentes;
  essa melhora mínima não resolve a triple.

**Contraexemplo entre medidas/resoluções:** em arcs384, a área binária
local contra a própria prepared em 1× piora **16→19 pixels** ao escolher
final, mesmo melhorando MSE, área ideal 8× e média de borda 8×.
Em thin-neck, essa área nativa melhora 17→11; nos outros fica igual
(arcs192 37; curved 196; seam 19; triple 427).
Assim, zero regret na medida ampliada não significa vitória em toda
métrica independente. Não se ajustou o score para remover essa
discordância.

### Seam, sobreposição e controles negativos

**Seam crítica:** mantém normal. Todas as restaurações têm MSE pior;
o oracle preserva a melhora anterior e evita tanto os +4,453125/
+4,703125 px² de inicial/final quanto os +8,843750 de ambas em 8×.
Não há exceção por nome/caso, apenas a mesma comparação RGB.

**Arcs192:** a geometria mascarada não é diretamente pontuada.
Contudo, os compostos não são exatamente RGB idênticos: ambas versus
normal altera **7 pixels nativos**, com máximo de **1 unidade por
canal**; em 8×, 2,406250 px² mudam em RGB, também no máximo uma unidade.
Nenhum rótulo de paleta muda em 1×/8×, nem as medidas de borda 8×.
A MSE prefere ambas por essa diferença residual de antialias/
quantização; não por aproximar a curva original.
Portanto:
- imagem RGB exatamente igual tem score exatamente igual;
- equivalência de área/borda não garante indiferença do score RGB;
- a preferência mínima de arcs192 não tem ganho geométrico/visual
  independente demonstrado.
Não foi criada faixa de empate, tolerância perceptual ou limiar
para forçar normal. Este é um limite da hipótese se “equivalente”
significar também ignorar diferenças de uma unidade RGB.

**Curved-stroke:** um único candidato final; scores/renders iguais,
normal por desempate. Não se inventou diferença entre aliases.
Seu erro preexistente continua, pois não há opção melhor disponível
nesta lista.

### Triple: retração e segurança topológica separadas

O relatório conserva controles brutos, emitidos e deslocamento da
retração de cada candidato; o score é calculado **somente no composto
final**. A intervenção inicial/both tem retração ~50,656644 px
(normal/final ~50,666667). A curva bruta continua distinta do fit
original, enquanto a emitida recupera o resultado original até
arredondamento. Não se usou erro do fit bruto para escolher.

A escolha inicial melhora área, mas recupera também a ressalva anterior:
em 4×, azul passa de **23 para 24 componentes**, incluindo um componente
de um pixel; na janela da junção, de 10 para 11. Sem furo novo.
Em 8×, ambos têm 32 componentes azuis e um coral, sem furos.
A sonda não escondeu essa diferença nem penalizou topologia no score.

Contato azul/coral da janela de junção 8× continua presente, comprimento
93,375 px, sem fresta nova. Na diagonal, a intrusão aumenta
0,015625 px² em 8× (0,062500 em 4×), e contatos mudam 0,25 px.
O gate de ausência de regressão topológica **não passou estritamente**,
mesmo com regret de área zero. Trata-se de candidato preexistente
agora escolhido pelo oracle; isso não neutraliza o efeito na escolha.

### Cobertura, ponte e decisão de expansão

União dos preenchimentos continua cobrindo toda a janela em todos
os estados. Thin-neck mantém ponte conectada, um componente azul sem
furos, contatos/áreas da janela do pescoço inalterados. O excesso
preexistente de 42 px² nessa janela permanece. Nos outros cinco casos
componentes/furos não mudam; a ressalva é a triple em 4× descrita acima.

**Decisão: oracle promissor para erro composto, gate completo ainda
inconclusivo/não aprovado para expansão.** A mesma MSE acerta as
escolhas de área nos seis contrastes, preserva seam, melhora arcs384/
thin-neck e respeita aliases exatos. Isso é evidência favorável à
seleção baseada no resultado. Porém não satisfaz ainda a garantia
estrita de equivalência visual/topologia: reage ao residual RGB de
arcs192, seleciona o componente extra da triple em 4×, e não melhora
a área binária nativa de arcs384.

Não rejeitar a capacidade de distinguir bons/maus candidatos por área
8×, mas também não chamar a rodada de aprovação universal. Não
expandir ainda para 54+12, 130 subtrechos ou produção. Não empilhar
pesos, exceções, thresholds nem filtros geométricos. O próximo passo
mínimo é esclarecer, usando os mesmos casos/candidatos, o significado
da equivalência composta perante esse residual de quantização e a
origem/estabilidade do componente extra da triple. Esta rodada não
iniciou tal investigação nem reformulou a métrica.

### Validação, arquivos e evidências

**187 testes Python passaram sem skips**: 184 existentes + três novos
(verificam discordância RGB/área, deduplicação após geometria final
e indiferença/desempate para composto idêntico).
Rust/fitter não alterados nem executados; os resultados anteriores
131 Rust + 2 doctests + 1 observador não foram reexecutados aqui.
**36/36 SVGs idênticos por hash** na baseline e nas duas coleções
já salvas; zero execução de produção.

Arquivos desta rodada: tools/splice_raster_oracle_audit.py,
tests/test_splice_raster_oracle_audit.py, docs/experiments.md e
docs/next-steps.md. Dirty state anterior preservado.
Dados em outputs/backend-investigation/splice-raster-oracle:
metric.json (protocolo fixo), report.json, tables.md, manifesto dos
17 renders nativos, PNGs e relatórios individuais.
Os SVGs/renders 4×/8× anteriores são apenas lidos/reutilizados.
Nenhuma alteração em src/, Rust, fitter, seleção, find_splice_points,
curvature-back ou retract_handles. Sem gate ampliado, commit ou push.

## 2026-10-01 — Oracle de tangentes pré-seleção: hipótese isolada rejeitada

### Escopo e dados reutilizados

A linha algébrica P5/P1 permanece **encerrada**. Esta rodada muda somente
a origem das tangentes na sonda, sem seletor, reinserção, threshold ou
mudança de fitter. A = ajuste original completo; B = seleção inicial
normal; C_start/C_end/C_both = mesmas amostras e mesmos parâmetros
nativos de B, com a tangente inicial/final/ambas obtidas antes da seleção.

Reutilizados os controles A/B e os parâmetros de
`splice-frozen-weight/report.json`, os estados compatíveis B→D de
`splice-pre-gap-fit/report.json` e os contornos/SVGs já salvos.
A sonda confirma igualdade exata das amostras/t de B em todas as
intervenções. Os renders locais A/B reproduzem os anteriores pixel a
pixel em 4× e 8×. Não houve novo leave-one-out, par ou decomposição
matricial. Os casos são os seis subarcos da coorte diagnóstica existente,
não critérios de runtime. A resposta parcial do endpoint final em
arcs-384 motivou executar os cinco contrastes previstos, sem presumir
que o oracle completo havia passado.

### Comparação composta com a referência

Área local classificada incorretamente, px², render 8×; menor é melhor.
Fases/subarcos: arcs384 .5/c4/s10, arcs192 .5/c1/s13,
thin-neck192 .5/c1/s16, curved192 .5/c3/s6, seam384 0/c3/s9,
triple384 0/c3/s10. Não confundir esses alvos com outros arcs de fase 0.

| Caso | A original | B seleção | C_start | C_end | C_both |
| --- | ---: | ---: | ---: | ---: | ---: |
| arcs-384 | 17,781250 | 18,859375 | 18,953125 | 15,671875 | 20,359375 |
| arcs-192 | 42,031250 | 42,031250 | 42,031250 | 42,031250 | 42,031250 |
| thin-neck-192 | 18,281250 | 25,390625 | 25,390625 | 17,031250 | 17,031250 |
| curved-stroke-192 | 169,140625 | 176,453125 | 176,453125 | 176,453125 | 176,453125 |
| seam-384 | 26,562500 | 18,921875 | 23,375000 | 23,625000 | 27,765625 |
| triple-junction-384 | 416,203125 | 416,625000 | 416,203125 | 416,625000 | 416,203125 |

A conferência 4× mantém todas essas conclusões qualitativas. São erros
contra a referência original, não apenas diferença entre dois SVGs.
O relatório separa pixels RGB/antialias, classificação de paleta,
path isolado e composição; igualdade da área classificada não implica
SVG nem raster RGB idênticos.

### arcs-384: o endpoint final ajuda, ambas as tangentes não

C1/C2 no referencial local, mantendo endpoints (19,2) e (51,4):

| Estado | C1 | C2 | Comprimentos dos handles |
| --- | --- | --- | --- |
| A | (29,069299; −2,172362) | (41,564321; −1,314146) | 10,899513 / 10,829229 |
| B | (30,714068; −1,904689) | (39,871131; −0,451547) | 12,347712 / 11,986158 |
| C_start | (30,283836; −2,675623) | (40,269710; −0,292116) | 12,214189 / 11,556876 |
| C_end | (29,890114; −1,630038) | (40,763489; −1,765172) | 11,479188 / 11,748335 |
| C_both | (29,458034; −2,333439) | (41,157097; −1,543494) | 11,320299 / 11,296596 |

Restaurar a inicial gira −0,071077474 rad; restaurar a final gira
+0,132412417 rad em relação a B. Vetores, ângulos, derivadas e perfis
completos estão salvos. Nenhuma amostra volta ao least-squares.

Erro máximo contra a polilinha física de entrada:
A 0,295237; B 0,803259; start 0,746971; end 0,359507; both 0,403357 px.
Esse erro geométrico não é o erro da composição contra a referência.
Com ambas, a diferença do path isolado frente a A cai de 11,359375 para
2,562500 px² (~77,44% menor), mas **nenhuma regressão composta é
recuperada**: B→both piora 1,500000 px², ficando 2,578125 acima de A.

Área assinada antes da lacuna / dentro dela, relativa a A:
B = −7,180783 / −4,107129;
start = −2,167919 / −3,718838;
end = −2,239348 / +0,315353;
both = +2,065865 / +0,508793 px².
Ambas atravessam o perfil original e expandem a borda: B→both adiciona
13,921875 px² ao path, não encobertos. O erro máximo dentro da lacuna
cai 0,803259→0,221222, enquanto antes dela cai 0,756798→0,403357.
Melhorar o ajuste à polilinha e recuperar a forma de A não garante
melhorar a borda de referência.

C_end melhora B em 3,187500 px² e A em 2,109375; C_start piora B em
0,093750. Portanto o mecanismo causal de P1 não implica que preservar
apenas a tangente inicial seja o remédio. Não foi criada regra para
escolher endpoint.

### Contrastes e composição

- **arcs-192:** both reduz o erro máximo físico 0,733007→0,545885 px.
  B remove 11,921875 px² do path versus A, dos quais 11,906250 ficam
  ocultos; both adiciona 1,625000 versus A, com 1,500000 ocultos.
  B→both muda 13,546875 px² no path; 12,187500 não aparecem nem em RGB.
  A composição muda em antialias, mas não na classificação da paleta
  em 4×/8×. Não declarar recuperação visual por controles apenas.
- **thin-neck:** a inicial já era igual à original; só a final atua.
  End/both reduz o erro máximo físico 1,096769→0,508561 px e melhora
  o erro local em 8,359375 px², ficando 1,25 melhor que A. O subarco
  auditado é o c1/s16 já medido, no círculo esquerdo; isso não resolve
  por inferência todas as junções/todos os ajustes do thin-neck.
  Na imagem completa, a melhora é 8,375000 px² (a pequena diferença
  frente à caixa local é de rasterização na borda da janela).
- **curved-stroke:** ambas as tangentes já são iguais a A. Todos os C
  são exatamente B em controles e render. Persistem +7,312500 px²
  de erro local versus A e máximo físico 0,819276 versus 0,660619.
  A mudança do conjunto reduzido ainda modifica o ajuste mesmo com
  direções preservadas; desacoplar tangentes não pode corrigir isso.
- **seam:** a seleção melhora A em 7,640625 px². Start devolve
  4,453125 desse erro; end devolve 4,703125; both devolve 8,843750,
  destruindo 115,75% do ganho e ficando 1,203125 pior que A.
  Esses 8,843750 px² B→both são expansão do path, visíveis na
  composição, não mascarados. Mesmo assim o erro máximo físico
  melhora 0,707710→0,496048. Contraexemplo direto a usar fidelidade
  à polilinha pré-seleção como substituto da qualidade do SVG.
- **triple-junction:** só a inicial muda. Start/both recupera A no
  render e nos controles emitidos até arredondamento, melhorando
  0,421875 px² versus B; não recupera o fit bruto. O erro físico bruto
  é ~7,518172 contra 4,021225 de A, mas após a retração existente fica
  9,536206 como A (B: 9,541004). A retração move controles em
  ~50,656644 px no oracle contra ~34,445371 em A. Essa distinção já
  pertence ao mecanismo existente; não se alterou retract_handles.

### Topologia, continuidade e limites

Endpoints e todas as outras curvas, paths, fills e ordem permanecem
inalterados. A união de preenchimentos cobre integralmente as janelas
em todos os estados. Componentes/furos da classificação completa
permanecem iguais a B em 4×/8×, **exceto a contagem raster da triple em
4×**: azul A/start/both 24 componentes, B/end 23; na janela da junção,
11 contra 10. Há um componente de um pixel a mais ao recuperar A.
Em 8× todos têm 32 componentes azuis; são detalhes raster preexistentes,
não evidência de que a junção esteja topologicamente perfeita. Coral
permanece um componente sem furos; não surgiu furo novo.

No thin-neck, a ponte continua conectada da esquerda à direita em
todos os estados, azul com um componente sem furos. A janela física
do pescoço mantém exatamente 42 px² de excesso, zero fresta em 8×:
a melhora do círculo não é correção desse excesso preexistente.
Na triple, o contato azul/coral da janela continua presente e com
93,375 px de fronteira raster em 8×; frestas permanecem zero,
intrusão contra fundo 28,546875 px². A área azul que invade coral
na junção volta de 303,296875 para os 302,937500 px² de A.
Não declarar a triple resolvida por essa recuperação mínima.

### Invariância e fidelidade da intervenção

Para cada caso: cinco origens cíclicas × dois sentidos × com/sem
inserção de pontos colineares no contorno-fonte = **20 representações**.
Total 120 representações e 360 comparações dos três oracles.
O trecho físico é recuperado por endpoints e testemunhas interiores
geométricas; a identidade da tangente não é um índice da lista.
Na reversão, endpoints/tangentes trocam de lado e t passa a 1−t
em ordem reversa, conservando o mesmo problema geométrico.

Máximo desvio das tangentes: 1,11e−16; dos controles emitidos:
3,91e−14 px. **360/360 renders locais 8× idênticos** às respectivas
intervenções canônicas. Tolerâncias 1e−9 para identificação geométrica
e 1e−12 para conferência de tangentes são tolerâncias de diagnóstico,
não thresholds de seleção. A/B também coincidem com renders salvos.

Escopo preciso: mesmos cortes/subarco físico, mesma seleção reduzida;
pontos colineares são adicionados somente à geometria-fonte das
tangentes. Isso não demonstra invariância do find_splice_points nem
da seleção nativa em outro contorno, que não foram reexecutados.

### Validação e decisão

**Rejeitado como solução isolada.** O oracle demonstra influência
causal e é estável à representação, mas preservar a tangente antiga
não é uma meta universal de qualidade: both piora arcs-384 e seam,
enquanto curved-stroke não responde. End-only também piora seam.
Não há evidência para avançar à escolha de estimador de tangente
desacoplado: a condição da Parte I não foi satisfeita. Não foram
comparadas novas vizinhanças/estimadores nem adicionadas exceções.

O próximo checkpoint não deve reabrir álgebra P5/P1 nem procurar
threshold para salvar esse oracle. Uma eventual nova linha precisa
primeiro de objetivo geométrico compatível com a borda de referência
e com composição; preservar a polilinha/tangente original isoladamente
não serve como critério. Nenhuma nova investigação foi iniciada aqui.

Passaram **184 testes Python sem skips** (180 existentes + quatro da
sonda), **131 Rust + 2 doctests**, e **1 teste do observador de fits**.
Avisos Rust existentes de lifetime/imports, sem falhas.
**36/36 SVGs de produção idênticos por hash**, baseline e duas coleções
já salvas; não foram regenerados. Sem gate 54+12, commit ou push.

Arquivos desta rodada: `tools/splice_tangent_oracle_audit.py`,
`tests/test_splice_tangent_oracle_audit.py`, este documento e
`docs/next-steps.md`. Dirty state anterior preservado. Produção, src/,
fontes Rust, fitter, splice, curvature-back, retração e limite de 100
intactos. Evidências em
`outputs/backend-investigation/splice-tangent-oracle/report.json`,
`tables.md` e diretórios dos seis casos: observações deduplicadas,
controles, perfis, métricas B×C, topologia, SVGs e renders 4×/8×.

## 2026-10-01 — Localização do termo misto tangente × parametrização

### Escopo e reconstrução dos estados existentes

Rodada concluída no mesmo `arcs-384-phase0.5_c4_s10`, usando T0P0/T1P0/
T0P1/T1P1 já salvos para P5, P1 e P5+P1. Nenhum novo fit, render,
leave-one-out, par, caso ou análise de sobreposição. A auditoria anterior
de canais com P0 também foi reutilizada. Nenhuma regra ou correção.

Os doze sistemas foram reconstruídos: a00/a01/a11, b0/b1, determinante,
inversa, soluções e controles C1/C2 constam do JSON. Maior diferença
contra os controles salvos: **7,105427357601002e−15 px**. A tangente final
é fixa, e Δbeta representa exatamente ΔC2 projetado nesse eixo unitário.
Não estamos usando normas de vetores como se fossem efeitos assinados.

### A interação aparece antes da solução, em a01 e b0

Para cada coeficiente x, I(x)=x11−x10−x01+x00. Os índices são T/P,
independentes dos rótulos dos pontos. Valores calculados dos sistemas:

| Remoção | I(a00) | I(a01) | I(a11) | I(b0) | I(b1) |
| --- | ---: | ---: | ---: | ---: | ---: |
| P5 | 0 | 0 | 0 | 0 | 0 |
| P1 | −2,22e−16 | +0,000013216090898 | 0 | +0,000727516948174 | 0 |
| P5+P1 | 0 | +0,000009800312972 | 0 | +0,000600475001612 | 0 |

a00 está no arredondamento: as tangentes são unitárias; a11 e b1 usam
a direção final, que não muda. P5 sozinho não altera as tangentes, logo
seu termo misto é nulo. Os termos relevantes são a01 e b0, não apenas
um efeito de inverter a matriz após combinar coeficientes aditivos.

### Separação entre interação de coeficientes e solução não linear

Usamos z=(a00,a01,a11,b0,b1) e f(z)=beta. Construímos o sistema aditivo
z*=z10+z01−z00 e a interação explícita i=z11−z*.
O sistema z* é um contrafactual algébrico, não um fit ou curva nova.

```text
N = f(z*) − f(z10) − f(z01) + f(z00)
I_final = N + [f(z* + i) − f(z*)]
```

N mede o termo misto que existe **mesmo sem interação nos coeficientes**.
Depois dividimos i em i_A e i_b e calculamos f(z*), f(z*+i_A),
f(z*+i_b), f(z*+i_A+i_b). A média das duas ordens dá as parcelas simétricas
de A/b. Não atribuímos N nem a interação entre i_A/i_b ao último termo
substituído. O fechamento é verificado com tolerância absoluta 1e−12 px.

| Remoção | Interação explícita de A (px) | Interação explícita de b (px) | N: solução aditiva (px) | I_final (px) |
| --- | ---: | ---: | ---: | ---: |
| P5 | 0 | 0 | 0 | 0 |
| P1 | −0,000272246217 | +0,000476576371 | +0,001049551912 | +0,001253882067 |
| P5+P1 | −0,000218046891 | +0,000429366601 | +0,000962167434 | +0,001173487144 |
| **Contraste conhecido P5+P1 − P1 − P5** | **+0,000054199326** | **−0,000047209771** | **−0,000087384478** | **−0,000080394923** |

O terceiro canal domina o saldo deste contraste; os dois efeitos explícitos
se compensam parcialmente. Isso é a solução racional A⁻¹b já conhecida,
não sinal de fallback, nova etapa ou regra escondida. Esta atribuição tem
uma definição explícita de contrafactual: não é uma decomposição única
independente da pergunta causal.

### Matriz: a01, numerador e determinante

Dentro da parcela explícita de A, calculamos as seis ordens entre
a00/a01/a11 nos dois contextos de RHS e tomamos a média. a01 explica
toda a contribuição significativa; a00 contribui só ~1,78e−15 px e a11,
zero. A correção via a01 foi subdividida nas duas ordens de N/D em
beta=(a00*b1−a01*b0)/(a00*a11−a01²), também com média dos contextos de RHS:

| Remoção | Via numerador (px) | Via determinante (px) | Parcela a01 (px) |
| --- | ---: | ---: | ---: |
| P1 | −0,000074137055 | −0,000198109162 | −0,000272246217 |
| P5+P1 | −0,000057345157 | −0,000160701734 | −0,000218046891 |
| Contraste conhecido | +0,000016791898 | +0,000037407428 | +0,000054199326 |

Ambos os caminhos participam; o determinante continua maior. Aqui a
interação explícita aumenta a01 (torna-o menos negativo), produzindo
correção negativa de beta em cada conjunto. O sinal positivo na última
linha decorre da diferença entre duas correções negativas.
Esse domínio de a01 diz respeito à **parcela explícita da matriz**;
não elimina o canal N nem atribui todo o termo final a um único coeficiente.

### RHS: somente b0; mesma projeção, pesos e resíduos diferentes

A decomposição simétrica b0/b1 atribui toda a parcela explícita do RHS
a b0: +0,000476576371 px em P1 e +0,000429366601 px em P5+P1.
I(b1)=0; seu valor pode variar com t, mas essa variação é igual com as
duas tangentes iniciais e cancela no contraste misto dos coeficientes.

Para cada amostra, as identidades verificadas são:

```text
I(a01_i) = dot(ΔTinicial,Tfinal) * Δ(B1(t_i)*B2(t_i))
I(b0_i)  = dot(ΔTinicial, Δ[B1(t_i)*r_i(t_i)])
r_i(t)   = p_i − (B0+B1)*P0 − (B2+B3)*P3
```

A tangente continua entrando por uma projeção linear. Os novos t alteram
tanto B1 quanto o resíduo relativo aos endpoints; não é somente mudança
do peso com resíduo congelado. Decompondo esse produto simetricamente:

```text
parcela peso    = dot(ΔT, ΔB1 * (r0+r1)/2)
parcela resíduo = dot(ΔT, (B1_0+B1_1)/2 * Δr)
```

| Remoção | Peso: contribuição a I(b0) | Resíduo: contribuição a I(b0) | Soma |
| --- | ---: | ---: | ---: |
| P1 | −0,000196490553 | +0,000924007501 | +0,000727516948 |
| P5+P1 | −0,000174855201 | +0,000775330203 | +0,000600475002 |

Estas unidades são as do coeficiente b0, **não deslocamentos de C2**.
As fórmulas conferem com os termos salvos por amostra em até 1e−14.
Somatórios completos conferem com os coeficientes em até 1e−13.

### Conferência complementar com os canais da rodada anterior

Também calculamos a mudança da atribuição de tangente de P0 para P1:
Shapley_A(T0P1→T1P1)−Shapley_A(T0P0→T1P0), e analogamente para b.
Usamos o resultado anterior em P0, sem refazer nenhum ajuste:

| Remoção | Mudança no canal completo A (px) | Mudança no canal completo b (px) |
| --- | ---: | ---: |
| P1 | +0,000775785859 | +0,000478096208 |
| P5+P1 | +0,000752063345 | +0,000421423799 |
| Contraste conhecido | −0,000023722514 | −0,000056672409 |

A soma é novamente −0,000080394923 px. Essa tabela já distribui a resposta
não linear entre os canais completos; a tabela de três parcelas separa
explicitamente essa resposta das interações dos coeficientes. Elas respondem
a perguntas diferentes e **não devem ser somadas entre si**. a01 também
responde pela mudança do canal completo da matriz, mas isso inclui a
mudança de contexto do sistema, não só I(a01).

### Localização nos somatórios, sem novas remoções

Para todos os estados, o JSON guarda t original/nativo, termos de cada
amostra em a00/a01/a11/b0/b1, diferenças P1−P0 com T0 e com T1, interação
mista, somas positivas/negativas e ranking pela magnitude absoluta.
O ranking descreve somatórios; não é score de utilidade ou regra de seleção.

Nas diferenças de parâmetros com T0, os três maiores apoios por coluna são:

| Coeficiente | Sem P1, P5 presente | Sem P1 e P5 |
| --- | --- | --- |
| a00 | P2, P6, P7 | P2, P6, P7 |
| a01 | P3, P2, P4 | P3, P2, P4 |
| a11 | P5, P4, P6 | P4, P6, P3 |
| b0 | P4, P5, P3 | P4, P3, P6 |
| b1 | P6, P7, P5 | P6, P7, P8 |

O termo misto de a01/b0 participa em todos os 11 apoios interiores
restantes de P1 e nos 10 de P5+P1. Endpoints têm contribuição zero.
P2/P3/P4 são os maiores: representam respectivamente 57,04%/60,84% da
soma dos módulos de I(a01)/I(b0) em P1; 62,55%/72,78% em P5+P1.
Há concentração maior no começo, mas também contribuição distribuída
e cancelamento de sinais pelo restante da curva.

**O contraste entre os conjuntos tem outra distribuição.** Alinhando os
índices já salvos, a ausência do termo de P5 contribui
−3,415295712e−6 a I(a01) e −0,000127040410 a I(b0). As somas do contraste
são −3,415777926e−6 e −0,000127041947: P5 responde por mais de 99,98%
da soma dos módulos em ambos. Os apoios comuns mudam pouco, pois a remoção
de P5 quase não altera a parametrização. Essa é a consequência da remoção
já existente, não um novo evento geométrico localizado descoberto.
Não se pode atribuir todo o −8e−5 px final a esse ponto: a resposta de
A⁻¹b depende dos somatórios completos e não é aditiva por amostra.

### Significância numérica e encerramento

Resultado usual: **−0,00008039492262845727 px**. Reavaliando a solução
fechada com 80 dígitos decimais, a partir dos mesmos coeficientes binários
salvos: **−0,00008039492262902310577 px**. Diferença: 5,66e−16 px.
Essa conferência mede a aritmética dos dados salvos; não cria precisão
que não existia nos coeficientes originais.

O efeito é 1,13e10 vezes o maior erro observado de reconstrução
(7,11e−15 px), 8,04e6 vezes a tolerância de reconstrução (1e−11 px) e
8,04e7 vezes a tolerância de fechamento algébrico (1e−12 px). Os termos
de a00 da ordem de 1e−16 são arredondamento; o saldo de 8e−5 px não é.

**Linha de decomposição encerrada.** A interação pequena está localizada
nos coeficientes a01/b0 e na solução não linear já conhecida. Seus
somatórios são distribuídos com a distinção de contraste acima; nenhum
mecanismo adicional relevante apareceu. Não há indicação de outro
microexperimento algébrico, proteção de ponto, threshold ou correção.
Não retomamos outros casos nem a investigação geométrica ampla.

Passaram **180 testes Python sem skips** (178 existentes + dois novos,
que distinguem coeficientes aditivos com resposta não linear de interação
de RHS com matriz fixa). **36/36 SVGs preservados**, conferidos por hash
na baseline e nas duas coleções de produção já salvas. Nenhum SVG foi
regenerado para esta auditoria. Rust/fitter não mudaram; testes Rust
anteriores não foram repetidos. Sem gate 54+12, commit ou push.

Novos arquivos: `tools/splice_pair_mixed_audit.py` e
`tests/test_splice_pair_mixed_audit.py`; atualizados este documento e
`docs/next-steps.md`. Dirty state anterior preservado; src/, produção,
Rust, fitter, tangentes e parametrização intactos.
Artefatos: `outputs/backend-investigation/splice-pair-mixed/report.json`
e `tables.md`, com todas as grandezas, contrafactuais, somatórios,
checagens numéricas e hashes dos dados de origem.

## 2026-10-01 — Canais da matriz e do RHS na resposta de C2

### Retomada, dados e reconstrução

Rodada exclusivamente algébrica de `arcs-384-phase0.5_c4_s10`, P5/P1.
Após a interrupção, a inspeção confirmou que havia leituras e cálculos
exploratórios, mas nenhum novo arquivo de auditoria algébrica. Foram
reaproveitados esses resultados e o relatório `splice-pair-factorial`.
Não foi repetido o experimento T/P: **zero novos fits e zero renders**.

Nesta seção A é a matriz normal (campo C do observador); b é o RHS
(campo X). O vetor solução [alpha,beta] contém os comprimentos dos handles.
C2=P3+beta*Tfinal; Tfinal é unitária e fica idêntica, portanto Δbeta é o
deslocamento assinado de C2 nesse eixo. Híbridos de coeficientes são
contrafactuais matemáticos, não resultados consumidos pelo fitter nativo.

Reconstruídos o original e os doze estados lógicos salvos. Para cada um,
o JSON guarda a00/a01/a11, b0/b1, determinante, inversa, condicionamento,
solução fechada, solução por álgebra linear e controles reconstruídos.
Maior diferença nos controles: **7,105427357601002e−15 px**, dentro da
tolerância diagnóstica 1e−11. As matrizes originais não foram modificadas.

Estados principais, com t original congelado:

| Estado | a00 | a01 | a11 | b0 | b1 | determinante |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Sem P1, T original | 1,104948060360 | −0,570878360712 | 1,207219038618 | 5,851641657186 | 6,849001524708 | 1,008012232420 |
| Sem P1, T nova | 1,104948060360 | −0,621134193006 | 1,207219038618 | 5,289555113781 | 6,849001524708 | 0,948106649429 |
| Sem P5/P1, T original | 0,927185037944 | −0,489848639781 | 1,110226380953 | 4,824925620281 | 6,728361147747 | 0,789433599255 |
| Sem P5/P1, T nova | 0,927185037944 | −0,532971225578 | 1,110226380953 | 4,337353434728 | 6,728361147747 | 0,745326961856 |

As inversas antes da rotação são:

```text
com P5: [[1.197623401572, 0.566340707336],
         [0.566340707336, 1.096165328973]]
sem P5: [[1.406358156025, 0.620506449489],
         [0.620506449489, 1.174494015480]]
```

As soluções [alpha,beta] passam de [10,886931354310;10,821660884676]
a [11,222155946825;11,447356163589] com P5; sem P5 passam de
[10,960564984963;10,896317367702] a [11,272189956586;11,471637012380].
Todas as treze inversas e soluções constam do relatório, sem arredondamento
para a precisão das tabelas do texto.

### O que a rotação muda

| Remoção | Δa00 | Δa01 | Δa11 | Δb0 | Δb1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| P1 | +2,22e−16 | −0,050255832293 | 0 | −0,562086543405 | 0 |
| P5+P1 | +2,22e−16 | −0,043122585798 | 0 | −0,487572185552 | 0 |

Direções unitárias mantêm as diagonais; Δa00 é arredondamento numérico.
Com r_i como resíduo em relação aos endpoints e Bernstein B1/B2:

```text
K = sum(B1_i*B2_i); H = sum(B1_i*r_i)
a01 = K * dot(Tinicial,Tfinal)
b0 = dot(Tinicial,H)
Δa01 = K * dot(ΔTinicial,Tfinal)
Δb0 = dot(ΔTinicial,H)
```

Reconstruir K/H com pontos e t já salvos reproduz Δa01/Δb0 em até 1e−13.
Com P5: K=0,925101490526, H=(2,455779545796;−9,359703331148).
Sem P5: K=0,793793806141, H=(1,894945349366;−8,031079822797).
A mesma rotação de 0,071077473989 rad age sobre somas diferentes.
Logo a tangente altera simultaneamente matriz e RHS, e as perturbações
de coeficientes não são iguais nos dois conjuntos de pontos.

### Seis híbridos e duas ordens de substituição

Δbeta relativo ao estado de tangente original de cada conjunto, em px:

| Substituição | Com P5 (sem P1) | Sem P5 e P1 |
| --- | ---: | ---: |
| A original / b original | 0 | 0 |
| Apenas a01 novo | +0,993935678605 | +0,923974608997 |
| A completa nova / b original | +0,993935678605 | +0,923974608997 |
| A original / b novo | −0,318332490576 | −0,302541685726 |
| a01 novo / b novo | +0,625695278912 | +0,575319644678 |
| A completa nova / b novo | +0,625695278912 | +0,575319644678 |

As igualdades entre a01 e A completa valem até arredondamento; não foram
forçadas no cálculo. Os híbridos guardam também C2 cartesiano, ΔC2,
alpha/beta, matriz/inversa e determinante próprios.

As atribuições sequenciais são diferentes:

| Conjunto / ordem | Parcela A (px) | Parcela b (px) |
| --- | ---: | ---: |
| Com P5, A → b | +0,993935678605 | −0,368240399693 |
| Com P5, b → A | +0,944027769489 | −0,318332490576 |
| Sem P5, A → b | +0,923974608997 | −0,348654964319 |
| Sem P5, b → A | +0,877861330404 | −0,302541685726 |

A média das duas ordens é a atribuição simétrica Shapley:

| Conjunto | A simétrica | b simétrico | Total Δbeta |
| --- | ---: | ---: | ---: |
| Com P5 | +0,968981724047 | −0,343286445135 | +0,625695278912 |
| Sem P5 | +0,900917969700 | −0,325598325023 | +0,575319644678 |
| Sem menos com P5 | −0,068063754347 | +0,017688120112 | −0,050375634235 |

As interações A×b, antes da distribuição simétrica, são respectivamente
**−0,049907909117** e **−0,046113278593 px**. Elas já estão repartidas
metade/metade na tabela: somá-las novamente duplicaria sua contribuição.
O resíduo de fechamento da atribuição simétrica é zero na precisão usada.

### Quanto pertence especificamente a a01

Calculadas as seis ordens dos três componentes a00/a01/a11, primeiro com
RHS antigo e depois com RHS novo. A média entre os contextos de RHS reparte
internamente a contribuição simétrica de A; as duas etapas de atribuição
têm fechamento verificado. Não é uma atribuição escolhida por ordem.

| Conjunto | a00 (px) | a01 (px) | a11 (px) |
| --- | ---: | ---: | ---: |
| Com P5 | −4,44e−16 | +0,968981724047 | 0 |
| Sem P5 | −3,11e−15 | +0,900917969700 | 0 |

Praticamente toda a parcela de A é a01; as outras contribuições estão no
arredondamento. Isso não atribui toda a mudança total a a01: b0 cancela
parte importante desse efeito.

### Numerador e determinante

Com a=a00, c=a01, d=a11, p=b0 e q=b1:

```text
N = a*q−c*p
D = a*d−c²
beta = N/D
ΔN = −p*Δc
ΔD = −2*c*Δc−Δc²
```

Neste caso c e Δc são negativos, enquanto p é positivo: N aumenta e D
diminui, elevando beta pelos dois caminhos. Mantendo o RHS antigo:

| Conjunto | N antigo → novo | D antigo → novo |
| --- | --- | --- |
| Com P5 | 10,908366546859 → 11,202445668622 | 1,008012232420 → 0,948106649429 |
| Sem P5 | 8,601919038212 → 8,809982307240 | 0,789433599255 → 0,745326961856 |

Trocando apenas N ou apenas D na razão e calculando as duas ordens:

| Conjunto, RHS antigo | Só N (px) | Só D (px) | Interação N×D (px) | N simétrico (px) | D simétrico (px) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Com P5 | +0,291741620096 | +0,683760529069 | +0,018433529440 | +0,300958384816 | +0,692977293789 |
| Sem P5 | +0,263560189513 | +0,644817568294 | +0,015596851190 | +0,271358615108 | +0,652615993888 |

São intervenções algébricas nos canais N/D: ambos dependem de c, portanto
não são duas alterações físicas independentes. Repetindo com RHS novo e
tomando a média dos contextos, obtemos a decomposição compatível com a
parcela simétrica de a01 acima:

| Conjunto | Via numerador (px) | Via determinante (px) | Soma (px) |
| --- | ---: | ---: | ---: |
| Com P5 | +0,286503923305 | +0,682477800743 | +0,968981724047 |
| Sem P5 | +0,257647842814 | +0,643270126887 | +0,900917969700 |

O determinante responde por aproximadamente **70–71%** dessa parcela;
o numerador responde pelo restante. Ambos importam. Essa repartição é
condicionada à convenção simétrica explícita, não uma importância absoluta
da variável independente de contexto ou de agrupamento.

### P5: sensibilidade a coeficiente versus resposta à rotação

Retirar P5 subtrai exatamente sua contribuição já salva às equações:
Δ(a00,a01,a11,b0,b1)=
(−0,177763022416; +0,081029720932; −0,096992657665;
−1,026716036905; −0,120640376961). Essa identidade foi conferida.
O determinante inicial cai de 1,008012232420 para 0,789433599255,
mas o condicionamento melhora de **2,966528481 para 2,915231787**.
Determinante menor, isoladamente, não demonstra instabilidade numérica.

Derivadas locais no estado anterior à rotação:

```text
d beta / d c  = (−p*D + 2*c*N)/D²
d beta / d b0 = −c/D
d beta / d b1 = a/D
```

| Conjunto | ∂beta/∂a01 | ∂beta/∂b0 | ∂beta/∂b1 |
| --- | ---: | ---: | ---: |
| Com P5 | −18,062623769484 | +0,566340707336 | +1,096165328973 |
| Sem P5 | −19,634353183450 | +0,620506449489 | +1,174494015480 |

O módulo da primeira derivada aumenta cerca de 8,7%. Porém a mesma
rotação produz |Δa01| menor (0,050256 → 0,043123) e |Δb0| menor
(0,562087 → 0,487572), pois K/H mudaram. A resposta angular local total,
incluindo os dois canais, **diminui de 8,784063675 para 8,110468305 px/rad**.
A resposta finita também diminui: 0,625695279 → 0,575319645 px.
Portanto a premissa “retirar P5 amplifica mais a mesma rotação” não se
confirma; aumenta a sensibilidade ao coeficiente a01, não à rotação completa.

Para separar esses fatos, aplicamos os dois incrementos de coeficientes
salvos às duas bases, sem executar o fitter:

| Sistema-base | Incremento medido com P5 | Incremento medido sem P5 |
| --- | ---: | ---: |
| Com P5 | +0,625695278912 | +0,528678508525 |
| Sem P5 | +0,681740419053 | +0,575319644678 |

Usar o mesmo incremento no sistema sem P5 aumenta a resposta. Porém
o incremento real é menor. A decomposição simétrica dessa comparação
atribui **+0,051343138147 px** à mudança da base e
**−0,101718772382 px** à mudança do incremento; soma **−0,050375634235 px**.
É uma confirmação algébrica da distinção entre sensibilidade e estímulo.

A aproximação local de primeira ordem prevê 0,589419700358 px com P5 e
0,544142394009 px sem P5. Os restos finitos são respectivamente
0,036275578555 e 0,031177250669 px. A solução fechada explica esses termos
não lineares e fecha a resposta total, sem resíduo causal pendente.

### Conclusão, próxima hipótese e verificações

Todo o efeito dominante de tangente no par está explicado pela matriz 2×2:
termo cruzado aumenta beta pelos canais N/D; b0 compensa; retirar P5 muda
a sensibilidade e simultaneamente reduz a perturbação gerada pela rotação.
Não há evidência aqui de qualidade, defeito, regressão visual ou necessidade
de proteger uma amostra. Os contrafactuais não foram renderizados e nenhuma
geometria experimental ou de produção foi substituída por eles.

Menor próxima checagem opcional: decompor **T0P1 → T1P1** nos mesmos dois
conjuntos, reutilizando os sistemas já salvos, para localizar o pequeno
termo tangente×parâmetro de −0,000080395 px nos canais A/b/cancelamento.
Não precisa de novo fit, render ou repetição do experimento anterior.
Esta rodada está concluída sem regra, threshold ou correção.

Passaram **178 testes Python, sem skips** (174 existentes + quatro testes
novos de Shapley, interação N/D e gradiente confrontado com solução linear
independente). Conferidos por hash **36/36 SVGs da baseline**, os 36 retidos
e os 36 gerados na rodada anterior; todos permanecem iguais aos hashes
registrados. Não houve nova execução de produção. Rust não mudou: seus
131 testes + 2 doctests e o teste do observador passaram na rodada anterior
e não foram reexecutados nesta rodada algébrica.

Novos arquivos: `tools/splice_pair_algebra_audit.py` e
`tests/test_splice_pair_algebra_audit.py`. Atualizados este documento e
`docs/next-steps.md`; alterações anteriores preservadas. Sem alterações
em src/, produção, Rust, fitter, tangentes ou parametrização; sem gate
54+12, commit ou push. Os rótulos P5/P1 identificam somente o experimento.

Evidência: `outputs/backend-investigation/splice-pair-algebra/report.json`
(sistemas, inversas, híbridos, todas as ordens, decomposições, derivadas,
hashes de origem e preservação) e `tables.md` (tabelas compactas).

## 2026-10-01 — Decomposição tangentes × parâmetros em arcs 384 P5/P1

### Escopo, retomada e estados reutilizados

Diagnóstico concluído exclusivamente no subarco já salvo
`arcs-384-phase0.5_c4_s10`, par P5/P1. Não é correção de arcs nem regra
de preservação de pontos. A inspeção de status, documentação, ferramentas
e outputs não encontrou um experimento fatorial concluído pela execução
interrompida; os resultados válidos de `splice-pair-weight` foram reutilizados.
Nenhum experimento anterior foi refeito nem alteração válida revertida.

Para cada remoção P5, P1 e P5+P1, medidos T0P0, T1P0, T0P1 e T1P1:
T0 são direções originais; T1 são direções nativas do conjunto reduzido;
P0 são os parâmetros originais restritos aos pontos restantes; P1 são os
parâmetros nativos desses mesmos pontos. Não renormalizar P0.
Seis fits salvos cobrem **oito estados lógicos** porque P5 não muda T:
T1P0=T0P0 e T1P1=T0P1, verificados por igualdade exata dos inputs.
Somente os **quatro cruzamentos faltantes** de P1 e P5+P1 foram ajustados.
Nenhum segundo par, 102 leave-one-outs ou gate 54+12 foi executado.

O observador Rust existente foi usado sem alteração. Os cruzamentos têm
overrides T/t e solução inicial, não uma alegação de fit recursivo nativo.
Nos estados T1P1 salvos, o resultado normal tem uma única cúbica e seus
controles coincidem com a solução inicial. Nos cruzamentos, os guards
confirmam que não haveria refinamento/divisão após a solução inicial.

### Definição dos contrastes e medições

Para cada remoção e grandeza f:

```text
T = f10 − f00
P = f01 − f00
TP = f11 − f10 − f01 + f00
total = f11 − f00 = T + P + TP
J_ab = f_ab(P5+P1) − f_ab(P5) − f_ab(P1) + f_ab(original)
```

Os vetores dos controles são decompostos antes de tomar normas. Normas,
máximos e área raster não são grandezas lineares: seus contrastes escalares
também são registrados, mas não substituem a soma vetorial. Para C2 a
direção do handle final é fixa em todos os estados, permitindo uma
decomposição escalar assinada exata nessa direção. Para C1 guardamos
vetores, normas, comprimentos, ângulos e projeções, sem confundi-los.

O relatório guarda para todos os doze estados: C1/C2 e endpoints,
comprimentos/direções, parâmetros e termos por ponto, condicionamento,
perfil vetorial e normal (1001 amostras, u comum e arco da curva original),
máximo contínuo do campo de diferença no mesmo u, distância bidirecional
amostrada entre curvas, erro contra a polilinha física, área assinada
antes/dentro/depois da lacuna e renders locais 4×/8×. As convenções de área
e referência são as da auditoria anterior. Máximo no mesmo u não é
confundido com distância entre loci geométricos.

### Tangentes: troca de amostra e acoplamento dos handles

O ajustador calcula a direção inicial por `(points[1]−points[0]).unit()`
e a final por `(points[n−2]−points[n−1]).unit()`. No conjunto original:

```text
P0 = (19, 2)
P1 = (21.828125, 0.828125)
P2 = (25, 0)
T inicial original = (0.9238301790699031, −0.38280256038808136)
T inicial sem P1   = (0.9486832980505138, −0.31622776601683794)
T final, sempre   = (−0.871315903151114, −0.4907225253806459)
```

P5 sozinho mantém ambas as direções. P1 e P5+P1 trocam o apoio inicial
de P1 por P2, com a **mesma rotação +0,071077473989 rad**; normas continuam
1 e o apoio final P12 não muda. Essas coordenadas são evidência do caso,
não condições de runtime.

Cadeia causal observada: **P1 sai → P2 define a tangente inicial → rotação
dos vetores B1(t)T inicial → mudam C01 e X0 → a solução acoplada muda os
dois comprimentos → C2 se desloca mesmo com sua direção inalterada.**
Com t congelado e direções unitárias, as diagonais de C ficam iguais
dentro do arredondamento (~2e−16); o termo cruzado e o RHS inicial mudam:

| Remoção, efeito T com P0 | ΔC01 | ΔX0 | ΔX1 | Δalpha final (px) |
| --- | ---: | ---: | ---: | ---: |
| P1 | −0,050255832293 | −0,562086543405 | 0 | +0,625695278912 |
| P5+P1 | −0,043122585798 | −0,487572185552 | 0 | +0,575319644678 |

A rotação é igual, mas P5 presente/ausente muda a matriz e sua inversa.
Logo o efeito da tangente no handle final difere em **−0,050375634235 px**.
Não existe interação dos ângulos de entrada: existe interação da mudança
da tangente com o conjunto de observações e a solução acoplada. Isso
conecta a amplificação à não linearidade da matriz já demonstrada.

### Parametrização: alteração distribuída e efeito isolado

Comprimento original da polilinha: `33,200401189454254 px`. Retirar um
ponto substitui duas cordas por uma. Com arco prefixado s_i, comprimento
L, perda de corda prefixada Δs_i e total ΔL:

```text
Δt_i = (s_i ΔL − L Δs_i) / (L (L − ΔL))
```

Essa identidade confere com os t nativos em até 5e−16. Endpoints continuam
0 e 1; a divisão pelo comprimento total espalha a alteração pelos apoios
interiores, não apenas pelos vizinhos do ponto retirado.

| Remoção | ΔL (px) | Máximo absoluto de Δt | Apoio |
| --- | ---: | ---: | --- |
| P5 | 0,000000340169 | 0,000000005235 | P6 |
| P1 | 0,014946640665 | 0,000364395528 | P2 |
| P5+P1 | 0,014946980833 | 0,000364393575 | P2 |

Sem P1, todos os apoios interiores restantes P2…P12 têm Δt negativo;
em P12 ainda vale −0,000032720442. Sem P5, os apoios anteriores deslocam
positivamente e posteriores negativamente, em ordem de 1e−9. Todos os
t originais/nativos e deltas por índice constam do JSON.

Não inferimos importância só por |Δt|. Os estados T0P1 isolam seu efeito
nos Bernstein, resíduos e termos least-squares. Para P1, por exemplo:
ΔC00=+0,000240968746; ΔC01=+0,000150127457;
ΔC11=−0,000579107894; ΔX=(+0,027718965682; −0,023163030186).
A soma dos termos por amostra foi confrontada com as diferenças de C/X.
O efeito de parâmetros em C2 é −0,007029167914 px sem P1 e
−0,006563365305 px sem P5+P1, parcialmente compensando o efeito de T.

### Resultados por remoção e interação entre remoções

Normas dos efeitos vetoriais em C1/C2 (px); não somar estas normas:

| Remoção | T: C1 / C2 | P: C1 / C2 | TP: C1 / C2 | Total: C1 / C2 |
| --- | --- | --- | --- | --- |
| P5 | 0 / 0 | 7,80e−8 / 2,33e−7 | 0 / 0 | 7,80e−8 / 2,33e−7 |
| P1 | 0,854016 / 0,625695 | 0,017607 / 0,007029 | 0,001481 / 0,001254 | 0,861972 / 0,619920 |
| P5+P1 | 0,849129 / 0,575320 | 0,018195 / 0,006563 | 0,001534 / 0,001173 | 0,856888 / 0,569930 |

Não aditividade J das remoções, por regime:

| Regime | Norma J(C1), px | J(C2) no eixo final, px | Máximo contínuo do campo J, px | J(área), px² |
| --- | ---: | ---: | ---: | ---: |
| T0P0 | 0,002627955 | +0,001243783 | 0,001030629 | +0,011507166 |
| T1P0 | 0,021395127 | −0,049131852 | 0,020072200 | −0,233968674 |
| T0P1 | 0,003216059 | +0,001709819 | 0,001245307 | +0,014492340 |
| T1P1 | 0,020793124 | −0,048746211 | 0,019969304 | −0,231410139 |

O aumento de módulo `0,001244 → 0,048746` esconde uma inversão de sinal.
Decomposição da **mudança de J**, T1P1−T0P0:

| Contribuição | C1 projetado no eixo original (px) | C2 no eixo final fixo (px) | Área assinada (px²) |
| --- | ---: | ---: | ---: |
| Tangentes | −0,023725953783 | −0,050375634235 | −0,245475840025 |
| Parâmetros | +0,000588103362 | +0,000466036047 | +0,002985173741 |
| Tangente × parâmetro | +0,000030313372 | −0,000080394923 | −0,000426639168 |
| Total | −0,023107537049 | −0,049989993110 | −0,242917305452 |

Portanto **a mudança da tangente domina**; parâmetros compensam uma parte
pequena, e o termo misto é ainda menor. Não atribuir o total à magnitude
de Δt ou a uma interação angular de P5/P1 inexistente. As decomposições
comutam: diferenciar entre remoções e depois entre T/P dá o mesmo resultado
que executar os contrastes na ordem oposta, verificado numericamente.

### Área, geometria e raster não são a mesma medida

Para P1, os efeitos T/P/TP em área são
`−3,340901848 / +0,031582269 / −0,005739929 px²`;
para P5+P1: `−3,586377688 / +0,034566538 / −0,006166568 px²`.
Para P5, somente P contribui: `−0,000000905 px²`.
O relatório também decompõe a área antes/dentro/depois da lacuna.

Erro máximo contra a polilinha física e variação do erro de cor composto
em relação ao SVG original (referência original: 17,78125 px², 8×):

| Remoção / regime | Máximo físico (px) | Área assinada (px²) | Δerro composto (px², 8×) |
| --- | ---: | ---: | ---: |
| P5 / 00 e 10 | 0,285876 | +0,421940 | +0,359375 |
| P5 / 01 e 11 | 0,285876 | +0,421939 | +0,359375 |
| P1 / 00 | 0,296924 | −0,059099 | −0,015625 |
| P1 / 10 | 0,387893 | −3,400001 | −3,234375 |
| P1 / 01 | 0,296146 | −0,027517 | −0,015625 |
| P1 / 11 | 0,387365 | −3,374159 | −3,218750 |
| P5+P1 / 00 | 0,284356 | +0,374348 | +0,343750 |
| P5+P1 / 10 | 0,384215 | −3,212030 | −3,093750 |
| P5+P1 / 01 | 0,285225 | +0,408914 | +0,359375 |
| P5+P1 / 11 | 0,383643 | −3,183630 | −3,078125 |

A melhora do erro de cor acompanha uma piora do máximo contra a polilinha:
nenhum desses contrastes é proposto como correção. Em todos os estados,
cobertura local completa, um componente e zero furos em 4×/8×.
O recorte anterior foi reutilizado; somente a cúbica investigada muda.
Demais comandos/subpaths/paths são conferidos iguais. Renders salvos
foram referenciados; apenas os quatro cruzamentos tiveram novos SVG/PNG.

### Decisões discretas, conclusão e menor próximo experimento

Condicionamento dos sistemas: aproximadamente 2,817–3,339; erros iniciais
0,285–0,399, abaixo do limite existente 10. Nenhum estado aciona fallback,
Newton, split ou mudança pela retração. Há uma **troca discreta de apoio**
quando P1 sai, mas a amplificação observada vem da resposta algébrica
acoplada, não de uma troca de ramo do ajustador. Não houve varredura de
interpolação; não alegamos ter validado todos os estados intermediários.

Objetivo causal desta rodada fechado. Menor continuação: com as matrizes
já salvas de P1 e P5+P1 em P0, resolver C novo/X antigo e C antigo/X novo,
comparando com T0P0/T1P0. Isso separaria a contribuição de ΔC01 e ΔX0
para C2, inclusive eventual cancelamento entre os canais, sem novos fits
ou render. Não repetir este 2×2 nem formular proteção de tangente,
threshold de Δt, score ou regra de preservação de amostra.

### Verificações e arquivos desta rodada

- **174 testes Python**, sem skips (quatro novos testes da auditoria).
- **131 testes Rust + 2 doctests**, mais **1 teste do observador**; somente
  avisos de compilação existentes, nenhum erro. Nenhuma fonte Rust editada.
- **36/36 SVGs retidos e 36/36 frescos** idênticos à baseline; não houve
  necessidade de repetir o input do VTracer bruto.
- Não executado o gate experimental 54+12; nenhuma promoção à produção.

Novos arquivos: `tools/splice_pair_factorial_audit.py` e
`tests/test_splice_pair_factorial_audit.py`; atualizados este documento e
`docs/next-steps.md`. Dirty state anterior preservado. Sem mudanças em
src/, produção, Rust, find_splice_points, curvature-back, retract_handles,
inserção adaptativa ou limite de 100. Sem commit ou push.

Evidência em `outputs/backend-investigation/splice-pair-factorial/`:
`report.json` (perfis completos), `summary.json` (mesmos dados sem vetores
longos), `cross-observations.json` (quatro fits novos), SVGs e PNGs 4×/8×.
O relatório registra hashes da ferramenta e do relatório anterior, origens
dos dados reutilizados e renders. Verificação de produção em
`outputs/backend-investigation/splice-factorial-production-audit/report.json`.

## 2026-09-29 — Interação entre pares de apoios no mesmo fit

Rodada diagnóstica concluída, sem regra, seletor ou correção. Reutilizados os
estados originais e leave-one-out de `splice-frozen-weight`; somente as novas
remoções conjuntas e os contrastes normais selecionados foram ajustados.
São **17 pares congelados e 6 pares com fit normal**, em cinco subarcos:
arcs 384/192, thin-neck 192, curved-stroke 192 e triple-junction 384.
Há 94 estados de geometria/render (incluindo bases, previsões e guards),
comparados em 4× e 8×; não foi executado o gate 54+12.

### Seleção dos pares e quatro estados

O primeiro par de arcs 384 é **P5/P9**, já indicado no checkpoint anterior,
antes de conhecer o ajuste conjunto. São os dois apoios de maior influência
com sinais opostos nos dois comprimentos: cosseno das variações
`−0,993233`. Retirar P5 aumentava excesso/erro composto; retirar P9
reduzia. Não houve procura por cancelamento perfeito, otimização de pares
ou escolha baseada no resultado conjunto.

Além dele, arcs 384 usa P7/P8 (opostos próximos), P5/P6 (alinhados próximos),
P9/P10 (alinhados negativos próximos), P5/P1 (alta + baixa influência,
distantes). Identificadores são somente sujeitos do diagnóstico salvo,
nunca decisões em runtime. As coortes adicionais usam os três tipos:

- arcs 192: P5/P12, P5/P6, P5/P1;
- thin-neck 192: P3/P11, P6/P7, P6/P15;
- curved-stroke 192: P19/P27, P18/P19, P19/P1;
- triple-junction 384: P3/P4, P2/P3, P4/P1.

Para cada par: **A original, B sem P, C sem Q, D sem ambos**.
Endpoints, direções T0/T1, ordem e t dos pontos restantes mantidos exatos
na análise congelada. B/C vêm dos relatórios anteriores; a sonda original
recebe overrides somente para D, sem recálculo de tangentes/t nem fit recursivo.
Também construída a cúbica **pred = B+C−A**, contrafactual de soma dos controles,
não novo resultado de ajuste nem regra de produção.

### Previsão aditiva e causa matemática da interação

Cada observação tem peso explícito **1**. Não há mudança de pesos, normalização
ou novo score. Os termos removidos são estritamente aditivos:
`M=C−Cp−Cq`, `Xpq=X−Xp−Xq`. Mas resolver o sistema envolve a inversa
de uma matriz diferente em cada estado.

Com alpha original e deltas das remoções individuais:

```text
delta_p  = (C−Cp)^−1 (Cp alpha − Xp)
delta_q  = (C−Cq)^−1 (Cq alpha − Xq)
delta_pq = (C−Cp−Cq)^−1 ((Cp+Cq) alpha − Xp − Xq)

interacao = delta_pq − delta_p − delta_q
          = (C−Cp−Cq)^−1 (Cq delta_p + Cp delta_q)
```

As duas formas da interação conferem nos 17 pares, dentro de 1e−9; C/X e
overrides enviados também foram verificados. Há interação mesmo em matriz
bem condicionada: não é necessário aproximar singularidade.
O relatório separa os canais diagonal e cruzado da inversa, identificando
explicitamente a contribuição de um handle sobre o outro. O peso relativo/
leverage restante muda porque o conjunto e sua matriz mudam, não porque
o ajustador tenha reponderado alguma observação.

No primeiro par, o condicionamento **melhora**:
A `2,891586`, B `2,817338`, C `2,906728`, D `2,776430`.
Logo o resíduo não vem de deterioração numérica.

```text
C_D = [[.9328733678937539, -.4341255714147879],
       [-.4341255714147879, .9133670661945489]]
X_D = [5.475866420921556, 5.1612640375325665]
rhs_interacao = [-.005000813940043306, .007767600862831469]
canal direto  = [-.006883125506076108, .01091966311743506]
canal cruzado = [ .005081616812812027, -.003271566168785542]
```

### Arcs 384: compensação parcial, não soma exata

Valores assinados dos comprimentos dos handles (px); as direções congeladas
permanecem iguais. Os vetores cartesianos completos e orientações estão no JSON.

| Estado P5/P9 | Δalpha0 | Δalpha1 | Área assinada total (px²) | Δerro composto (px², 8×) |
| --- | ---: | ---: | ---: | ---: |
| B, sem P5 | +0,071006 | +0,073413 | +0,421940 | +0,359375 |
| C, sem P9 | −0,055196 | −0,072256 | −0,373013 | −0,328125 |
| Soma escalar B+C | +0,015810 | +0,001157 | +0,048927 | +0,031250 |
| Cúbica prevista pelos controles B+C−A | +0,015810 | +0,001157 | +0,050011 | +0,062500 |
| D, sem ambos | +0,014009 | +0,008805 | +0,066874 | +0,093750 |
| Resíduo D−B−C | −0,001802 | +0,007648 | +0,017947 | +0,062500 |

Os módulos de D são 11,10%/6,04% da soma dos módulos individuais: existe
compensação forte, mas não total. C2 seria quase cancelado pela soma,
porém o resultado conjunto é ~7,61 vezes esse pequeno saldo previsto.
Esse fator relativo não é threshold: o erro absoluto em C2 é `0,007648 px`.

A diferença máxima **contínua no mesmo t** entre D e a cúbica prevista é
`0,003676912 px`, calculada pelos pontos estacionários do polinômio da
norma ao quadrado; não depende da malha de render. Perfis também amostrados
em 1001 t, indexados por arco físico da curva original. Distância entre
loci é estimada separadamente, sem confundir deslocamento tangencial
no mesmo t com erro normal.

Em D: área antes da lacuna `+0,053729 px²`, na lacuna `+0,013145`,
depois zero. RMS à polilinha sobe de `0,163577` para `0,163912 px`,
mas o máximo cai de `0,295237` para `0,293325 px`: métricas de qualidade
também não são intercambiáveis. A máscara do path ganha `0,062500 px²`;
erro de cor final passa de `17,781250` para `17,875000 px²`.
Compensação de controles não garante restauração da geometria/referência.

A área possui sua própria não linearidade, mesmo com controles somados:

```text
area(D)−area(B)−area(C) = .017947268398
                      = .016863416619 [D contra cúbica prevista]
                      + .001083851778 [cúbica prevista contra soma das áreas]
```

O segundo termo é geométrico (a integral de área depende bilinearmente
dos controles), não um defeito adicional do least-squares. O raster acrescenta
quantização/antialias/composição: soma das áreas de erro não é render de uma
cúbica somada. Em 192, a sobreposição continua escondendo mudanças do path.

### Tipos de par e proximidade

| Par arcs 384 | Separação no arco | Interação alpha0 / alpha1 (px) | Interação de área (px²) |
| --- | ---: | ---: | ---: |
| P5/P9, opostos distantes | 0,248922 | −0,001802 / +0,007648 | +0,017947 |
| P7/P8, opostos próximos | 0,062501 | +0,000118 / +0,001444 | +0,004675 |
| P5/P6, alinhados próximos | 0,064234 | +0,017203 / +0,012544 | +0,085614 |
| P9/P10, alinhados negativos | 0,093517 | −0,011184 / −0,032270 | −0,128174 |
| P5/P1, alta + baixa | 0,332640 | +0,002628 / +0,001244 | +0,011507 |

Dois pares com separações quase iguais (~6,25%/~6,42%) têm amplitudes de
interação muito diferentes; o par mais distante não é o mais interativo.
A distância isolada não explica a interação. A fórmula envolve os termos
de cada amostra (t/bases/tangentes) e forças/resíduos, não uma distância
entre apoios como variável independente. Este conjunto é observacional:
trocar o par também troca resíduos e leverage; não demonstra um efeito
causal isolado da proximidade nem autoriza critério por distância.

Nas outras coortes, a interação máxima de controle nos três tipos
opostos/alinhados/alta-baixa é, respectivamente:

- arcs 192: `0,008421 / 0,036689 / 0,002881 px`;
- thin-neck 192: `0,008317 / 0,013089 / 0,002040 px`;
- curved-stroke 192: `0,001902 / 0,005548 / 0,000123 px`;
- triple-junction 384, solução formal: `15,696991 / 3,736138 / 1,011137 px`.

Em arcs 192, os três erros compostos congelados continuam iguais. Em
thin-neck, D dos opostos melhora `−0,140625 px²`, mas D alinhado piora
`+0,875000`; em curved-stroke, o alinhado piora `+2,500000`.
São contrastes do mecanismo, não soluções ou reabertura dessas fixtures.

### Fit normal: camada adicional separada

Somente seis pares foram repetidos com tangentes/t nativos e fallback
normal: arcs 384 P5/P9 e P5/P1; arcs 192 P5/P1; thin-neck P6/P15;
curved-stroke P19/P1; triple-junction P3/P4.
Foram preservadas todas as curvas retornadas; os 17 novos inputs normais
retornam uma curva, sem Newton/reparametrização iterativa ou split. Os
chords iniciais são recalculados normalmente. A saída consumida corresponde
ao smooth.rs existente: controles da primeira curva, endpoints externos
e retração já existente. Nenhuma implementação Rust foi alterada.

| Par | Interação congelada C1/C2 (módulos, px) | Interação normal C1/C2 (módulos, px) |
| --- | ---: | ---: |
| arcs 384 P5/P9 | 0,001802 / 0,007648 | 0,001810 / 0,007364 |
| arcs 384 P5/P1 | 0,002628 / 0,001244 | 0,020793 / 0,048746 |
| arcs 192 P5/P1 | 0,002881 / 0,001104 | 0,011401 / 0,010737 |
| thin-neck P6/P15 | 0,000380 / 0,002040 | 0,001874 / 0,003298 |
| curved-stroke P19/P1 | 0,000123 / 0,000018 | 0,008231 / 0,018854 |
| triple-junction P3/P4 | 15,696991 / 13,471289, formal | 10,421105 / 14,132058, fallback |

Para P5/P9, T0/T1 permanecem iguais e t comum muda no máximo
`0,000189412` em D: fit normal fica próximo do congelado.
Para P5/P1, retirar P1 muda T0 de `−0,392828` para `−0,321751 rad`;
t comum muda no máximo `0,000364394`. A interação normal da área
é `−0,231410 px²`, contra `+0,011507` congelada, e a diferença
contínua entre D e previsão sobe de `0,001031` para `0,019969 px`.
A matriz agora também depende da direção/parametrização recalculadas.
O contraste total foi medido; não atribuir todo seu valor a T ou t sem
uma nova intervenção que os separe.

No curved-stroke, o apoio de baixa influência no sistema congelado é
usado pela estimação da tangente inicial: removê-lo muda o fit normal
muito mais do que o peso puro sugere. No thin-neck, P15 modifica a
direção terminal. São mudanças observadas, sem nova regra por posição.

### Decisões discretas e resultado real da triple-junction

A remoção conjunta P3/P4 leva det(C) a `2,6680665e−7` e condição
`1000,329745`; P4/P1 leva a `5,0354928e−5`. Ambas acionam o
guard de determinante **preexistente**. A solução formal permanece
calculável e separada dos estados `*-helper`.

Para P3/P4 congelado, a interação formal é grande:
`−15,696991/−13,471289 px`; erro composto formal de D
`324,234375 px²`, contra baseline `416,203125`. O helper real,
entretanto, usa segment/3 e dá `1029,281250 px²`, perdendo
`614,843750 px²` do path. Não apresentar o contrafactual formal
como uma melhora emitida.

No fit normal, além do fallback, a tangente terminal muda com o apoio
restante: sem P4, T1=`(0,169038;0,985610)`; sem P3/P4,
`(0,211548;0,977368)`. D perde `1398,187500 px²` do path e
chega a `1812,578125 px²` de erro composto. Esse contraste inclui
mudança de ramo e não é o erro comum de uma aproximação linear.

P2/P3, sem fallback, também tem forte interação formal, mas a retração
existente colapsa os controles na mesma interseção das tangentes e o
render fica igual. Há portanto três níveis distintos: sistema normal,
guard/retração e painter. Nenhum deles foi corrigido nesta rodada.

### Entrega, validação e próximo incremento

Novos arquivos: `tools/splice_pair_weight_audit.py` e
`tests/test_splice_pair_weight_audit.py` (seis testes). Alterados somente
estes documentos; nenhuma fonte Rust, src/ ou ferramenta anterior mudou.
O primeiro ensaio da sonda encontrou um erro de tipo list/array ao medir o
fit completo; corrigido na ferramenta nova, antes de concluir qualquer caso.
Capturas/checkpoints por caso permitem retomar sem refazer ajustes concluídos.

Artefatos em `outputs/backend-investigation/splice-pair-weight/`:
`report.json` contém os perfis completos; `summary.json` mantém os
escalars, matrizes, vetores, estados e comparações sem os perfis densos.
Cada pasta tem capturas Rust, relatório próprio, SVGs isolados/compostos/
cobertura e renders 4×/8×. Dados dos controles previstos são explicitamente
contrafactuais; guards/formal e normal/congelado estão separados.

Passaram **170 Python sem skips**, **131 Rust + 2 doctests** e
**1 teste do observador Rust**. Os 94 estados preservam cobertura e
topologia **dos recortes** (1 componente/0 furos) em 4×/8×; a ausência
de alteração topológica não impede perdas geométricas grandes.
Produção: os 36 SVGs retidos e uma única execução fresca estão **36/36
idênticos à baseline**, em `splice-pair-production-audit/report.json`.
Sem gate 54+12, commit/push ou mudanças em find_splice_points,
curvature-back, retract_handles, inserção adaptativa ou limite de 100.

**Conclusão:** a soma de efeitos individuais é uma aproximação, não
identidade. A interação congelada é prevista exatamente pela mudança
da inversa e pelos termos cruzados acima; não requer explicação heurística.
Oposição pode compensar boa parte dos controles sem restaurar geometria,
área ou cor. Proximidade isolada não prediz acoplamento. Fit normal pode
amplificar a interação por T/t e, na triple-junction, por guard discreto.
Não há candidata para produção.

**Menor próximo experimento:** no par arcs 384 P5/P1, observar somente
três estados adicionais B/C/D com **t nativo já salvo e tangentes originais
congeladas**. Comparar sua interação com o congelado e o normal já salvos
para separar a contribuição de t com T fixo e a contribuição de T nesse
mesmo contexto. Essa decomposição tem ordem/contexto explícitos, não assume
aditividade entre T e t e não refaz o experimento anterior de uma amostra.
Sem expandir coorte/gate ou criar regra de preservação.

## 2026-09-29 — Peso puro das observações: tangentes e t congelados

Rodada concluída sem seletor, threshold ou correção. Os experimentos anteriores
de tangentes e composição não foram refeitos. Reutilizados os estados originais
e reduzidos salvos de arcs; quatro contraexemplos receberam a mesma instrumentação.
Foram observados **102 leave-one-out e 154 reinserções individuais**, em seis
subarcos. Com três bases por caso, são 274 estados e 548 comparações locais em
4×/8×. Não foi executado o gate experimental 54+12.

### Estado congelado e integridade da intervenção

Em `arcs-384-phase0.5:c4:s10`, preservados os 14 pontos físicos e sua ordem,
endpoints locais `P0=(19;2)`, `P3=(51;4)`, direções das derivadas terminais
`−0,39282802838561964 / +0,512918794182781 rad`, e todos os t originais.
O arquivo de captura conserva os valores completos; aproximação apenas nesta
transcrição:

O vetor T1 usado para construir C2 aponta de P3 para C2, portanto é oposto
à derivada terminal; o JSON conserva ambos os vetores sem ambiguidade.

```text
t = [0, .092206837, .190946547, .303880565, .363378275, .424846747,
     .489080312, .553229340, .615730436, .673768317, .767285346,
     .849207712, .927352054, 1]
C = [[1.1569137131868399, -.5741355785489459],
     [-.5741355785489459, 1.2077551670257034]]
X = [6.39235100767893, 6.82125838591023]
alpha = [10.899513315969175, 10.829228577581224]
C1 = (29.0692993385; -2.1723616043)
C2 = (41.5643209215; -1.3141463955)
```

Cada remoção elimina somente uma observação interior e seu termo. Cada t
remanescente e cada direção são iguais aos valores enviados, sem recomputação
de chord/tangente, Newton, fit recursivo ou split. A sonda Rust auxiliar foi
ajustada para **não chamar fit_curve** quando recebe overrides; chama o
`generate_bezier` original incluído diretamente da dependência para observar
também seus guards. Nenhum helper/dependência de produção foi modificado.

As reinserções usam duas bases, explicitamente separadas:

- **reduced-original:** seleção inicial com tangentes e t do original; o ponto
  reinserido recupera seu próprio t original. Comparação matemática direta.
- **reduced-native:** tangentes/t da seleção inicial nativa congelados; o novo t
  é interpolado por posição no arco físico entre os t retidos. Todos os t comuns
  continuam exatos, mas essa convenção NÃO é o t original nem reparametrização
  dos pontos existentes.

### Contribuição individual e causalidade do sistema

Com `Ai=[B1(ti)T0, B2(ti)T1]`, cada observação contribui
`Ci=AiᵀAi` e `Xi=Aiᵀri` para `C alpha = X`. O ri aqui é relativo
à parte da cúbica independente dos comprimentos dos handles. O relatório
também registra o resíduo efetivo `Pi−Q(ti)` e sua força
`Aiᵀ(Pi−Q(ti))=Xi−Ci alpha`.

```text
remoção:   (C−Ci) delta_alpha = Ci alpha − Xi
reinserção: (Cbase+Ci) delta_alpha = Xi − Ci alpha_base
```

As identidades de subtração/adição de C/X e delta_alpha foram verificadas
contra todos os estados, com tolerâncias numéricas de 1e−12/1e−11/1e−10.
Repor o termo na própria base leave-one-out restaura a solução original,
dentro de 1e−10. Isso é diferente de inserir numa base que omite vários pontos.
O acoplamento entre os dois handles vem da inversa de C, e a força de uma
observação depende do resíduo da **base inteira**, não só de sua posição.

Para a amostra causal de arcs 384, `P1=(21,828125;0,828125)`,
`s=0,09220683684416568`:

```text
Ci = [[.05196565283, -.003257217836],
      [-.003257217836, .000536128408]]
Xi = [.540709350493, -.027743138797]
delta_alpha = [-.012581961659, -.007567692905]
C1 sem P1 = (29.05767574257; -2.16754519720)
C2 sem P1 = (41.57091477267; -1.31043275814)
```

As direções não mudam; os handles encurtam `0,012582/0,007568 px`.
O leverage é `0,055863`, abaixo da média `2/12=0,166667`;
é o **11º de 12**, não uma observação de influência excepcional.
Condicionamento original `2,891586`; faixa LOO `2,765848–3,052353`,
sem amplificação por quase singularidade. Isso confirma que a importância
anterior de P1 vinha principalmente da estimação da tangente, não de peso puro.

### Perfil leave-one-out: arcs 384 × arcs 192

Ranking diagnóstico pelo maior deslocamento de C1/C2; índices são apenas
identificadores das observações salvas, nunca condições de execução:

- arcs 384: `[5,9,10,6,4,11,2,7,8,3,1,12]`;
- arcs 192: `[5,6,4,12,13,14,11,10,3,7,9,15,2,1,16,8,17]`.

| Caso / observação | s físico | ΔC1 / ΔC2 (px) | Δerro de cor composto a 8× (px²) |
| --- | ---: | ---: | ---: |
| arcs 384 / P1 | 0,092207 | 0,012582 / 0,007568 | −0,015625 |
| arcs 384 / P5 | 0,424847 | 0,071006 / 0,073413 | +0,359375 |
| arcs 384 / P9 | 0,673768 | 0,055196 / 0,072256 | −0,328125 |
| arcs 192 / P1 | 0,043395 | 0,007305 / 0,003179 | 0 |
| arcs 192 / P5 | 0,277345 | 0,104132 / 0,054053 | 0 |
| arcs 192 / P6 | 0,350719 | 0,086477 / 0,050094 | 0 |

Em arcs 192, há 19 pontos, comprimento físico `53,969052 px`, contra 14
e `33,200401 px` em arcs 384; lacunas e direções também diferentes. Não
são escalas da mesma curva. Seu condicionamento é `3,094622`, faixa LOO
`2,958459–3,268650`; P1 tem leverage `0,013215`, rank 14/17.

O relatório de **cada amostra** contém C/X, condicionamento, delta_alpha,
controles, comprimentos/ângulos/derivadas, resíduos, leverage, perfil de
diferença da cúbica, erro total e por região, áreas assinadas e render.
Há três medidas distintas, que não devem ser confundidas:

1. SSE nos **mesmos pontos e t originais**: o original já minimiza esse
   objetivo. Toda remoção aumenta-o exatamente em `delta_alphaᵀ C delta_alpha`.
   Para P1: `+0,000142980 px²` em 384 e `+0,000055885 px²` em 192.
2. Fidelidade à polilinha física em 1001 posições uniformes no arco: RMS,
   máximo, integral de distância (px²) e de distância ao quadrado (px³),
   total/antes/lacuna/depois. Projetar para medir distância NÃO altera t do fit.
3. Cor/área contra a referência da fixture, depois do preenchimento/composição.

Para P1 em 384, a integral de erro quadrático físico muda
`−0,008259 px³` antes, `+0,005349 px³` na lacuna, zero depois.
As áreas assinadas são `−0,047496 / −0,011604 / 0 px²`; diferença
máxima entre cúbicas `0,003314 px`. O path perde `0,015625 px²`
a 8×; erro composto cai de `17,781250` para `17,765625 px²`.
Em 4×, essa diferença de máscara é zero: não confundir o pequeno efeito
quantizado com uma melhora contínua garantida.

Para P1 em 192, áreas `+0,044032 / +0,003412 / 0 px²`, diferença
máxima de cúbica `0,001671 px`; o path ganha `0,093750 px²`,
integralmente sem diferença RGB nesses pixels de máscara. O erro composto
permanece `42,031250 px²`. P5 chega a alterar `0,781250 px²` do
path, também ocultos. As 17 remoções não alteram o erro de cor classificado;
pequenas diferenças RGB de antialias podem existir.

Em arcs 384, P5 e P9 têm influência semelhante, mas efeitos opostos:
P5 aumenta excesso e piora a referência; P9 retrai e melhora. Spearman entre
influência e **magnitude da diferença da cúbica** é `0,993007`;
com **variação assinada do erro composto**, `0,003503`; com variação
do RMS físico, `0,006993`. Em 192, a primeira correlação é `0,995098`,
a segunda é **indefinida**, pois o erro composto é constante, não zero.
Logo influência mede sensibilidade, não utilidade. Não é evidência para seletor.

### Reinserção: simetria somente na mesma base

Em arcs 384, reinserir P1 em reduced-original dá
`delta_alpha=[−0,050549049;−0,005030646]`: os dois controles se movem
no **mesmo sentido** da remoção no original, não no sentido inverso.
Na base nativa reduzida, os módulos são `0,294562/0,099764 px` e o
erro composto piora `+0,625 px²`; remover do original melhorava
`−0,015625 px²`. Na base reduced-original, reinserir melhora
`−0,125 px²`. A força muda com o resíduo da base, mesmo com t/T fixos.

Em arcs 192, reinserção na reduced-original dá
`[−0,032577470;−0,014553473]`: sentido inverso à remoção, mas módulos
~4,46/4,58 vezes maiores. Na reduced-native,
`[−0,088006083;−0,043290983]`; erro composto permanece igual.
O resultado é fortemente dependente do conjunto de observações, não uma
operação local simétrica por identidade do ponto.

### Contraexemplos e fronteira entre matemática e backend

| Subarco diagnóstico | LOO | Maior ΔC1 / ΔC2 (px) | Δerro composto dessa remoção (px², 8×) |
| --- | ---: | ---: | ---: |
| thin-neck 192, fase 0,5 / P6 | 15 | 0,013274 / 0,117540 | +0,312500 |
| curved-stroke 192, fase 0,5 / P19 | 37 | 0,059287 / 0,065022 | +1,156250 |
| seam 384, fase 0 / P4 | 17 | 0,119049 / 0,035708 | +0,593750 |
| triple-junction 384, fase 0 / P4, **solução formal** | 4 | 21,324405 / 4,083717 | −132,734375 |

No thin-neck, a segunda observação mais influente (P3) melhora
`−0,265625 px²`, contrariando o sinal da primeira. Em curved-stroke,
a remoção principal tem áreas assinadas `+0,469897/+0,773374/+0,406300 px²`:
o efeito também ultrapassa a lacuna. Na seam, a principal dá
`+0,536839/+0,044326/0 px²`. Correlações influência/erro composto são
baixas: `0,132379 / −0,151809 / 0,110565`, respectivamente. Esse pequeno
conjunto não valida generalização nem resolve essas fixtures.

A triple-junction expõe dois mecanismos existentes, não um novo conserto:

- Remover P4 reduz det(C) de `0,006911227` para `0,000052141`,
  abaixo do guard **já existente** `abs(det)<0,0001`. A matriz ainda
  é invertível: condição `13,115856 → 143,192520`. O backend usa o
  fallback segment/3, não a solução normal. A sonda registra ambas:
  alpha formal `82,261018/149,069555`, perda de path `0,125 px²`,
  erro composto `283,468750 px²`; fallback real perde
  `614,843750 px²` e chega a `1029,281250 px²`.
  A linha formal da tabela é **contrafactual matemático**, não melhora emitida
  pelo backend. Nenhum guard foi desativado ou ajustado.
- Remover P1/P2/P3 muda controles brutos, mas `retract_handles` existente
  colapsa C1 e C2 na mesma interseção das retas das tangentes congeladas:
  `(0;152,0193382170)`. Os controles emitidos ficam **exatamente iguais**
  à base e as diferenças de máscara/RGB são zero. Assim, o efeito pode
  desaparecer **antes** da composição; não atribuí-lo ao painter.

Essa única exceção está explicitamente marcada no relatório, separando
`controls/formal_alpha` de `backend_helper_controls/backend_helper_raster`.
Os demais estados coincidem com o helper original dentro de 1e−10.
Nenhuma dessas observações autoriza alterar fallback ou retração nesta rodada.

### Artefatos, verificações e decisão

Sonda: `tools/splice_frozen_weight_audit.py`; oito testes novos:
`tests/test_splice_frozen_weight_audit.py`; mudança auxiliar Rust somente em
`tools/fit_terms_probe/src/main.rs`, para impedir fit automático com overrides.
Também atualizados este documento e next-steps.md. Mudanças válidas anteriores
e seus artefatos foram preservados.

Dados completos em `outputs/backend-investigation/splice-frozen-weight/report.json`;
cada pasta de caso contém `report.json`, `influence.svg/png`, SVGs isolados/
compostos e renders 4×/8×. O relatório registra hashes da fonte original de fit
e do executável observador. Na única exceção, arquivos `backend-helper`
preservam o fallback real separadamente.

Passaram **164 testes Python, sem skips**, incluindo as 36 integrações WASI
existentes com a sonda salva `target-junction-tip` indicada no README. A execução
sem essas variáveis também passou (128 testes, 36 opcionais ignorados).
Passaram **131 Rust + 2 doctests**, e **1 teste do observador Rust**. Todos os 274 estados
matemáticos preservam cobertura e topologia **do recorte auditado** (1 componente,
0 furos) em ambas as escalas; isso não é gate global de topologia.
Os 36 SVGs retidos e uma execução fresca completa são byte a byte idênticos
à baseline: `splice-frozen-production-audit/report.json`, 36/36 em ambas.
A ressalva anterior sobre oscilação do VTracer bruto permanece documentada:
uma rodada coincidente não prova determinismo. Nenhum src/, Rust de produção,
splice/curvature/retract, inserção adaptativa ou limite de 100 foi alterado.
Sem gate 54+12, commit ou push.

**Conclusão:** o peso puro da amostra causal é pequeno; a matriz explica
quantitativamente o acoplamento global e a dependência do contexto. Influência
e magnitude da mudança geométrica estão relacionadas, mas influência e
melhora não. Rodada diagnóstica concluída, sem candidata para produção.

**Menor próximo experimento:** adicionar apenas um estado a arcs 384:
retirar conjuntamente dois apoios com influência semelhante e forças opostas
(P5/P9 neste registro diagnóstico), mantendo T/t. Reutilizar os LOO já salvos
e medir compensação/não aditividade de C/X, controles, perfil assinado e
referência física antes do raster. A pergunta é se a compensação sustenta
geometria útil ou apenas redistribui peso. Não transformar o par, seu ranking
ou seus índices em seletor/regra; não expandir a coorte/gate antes da resposta.

## 2026-09-29 — Amostra anterior à lacuna: tangentes e mínimos quadrados

Rodada concluída exclusivamente nos dois subarcos salvos de `arcs`, sem
novo seletor, threshold ou regra. Foram reutilizados os pontos físicos,
eventos, endpoints e contexto SVG do checkpoint de decomposição. Os estados
A/B/C reproduzem exatamente os controles anteriores e seus seis renders
locais a 8× (três por caso). Não foi executado o gate experimental 54+12.

### Amostra isolada e estados controlados

Em `arcs-384-phase0.5:c4:s10`, a primeira amostra omitida antes da lacuna
é o vértice físico **1**, entre os eventos preservados 0 e 2:

- ponto local `(21,828125; 0,828125)`, global `(180,828125; 159,828125)`;
- arco físico `3,061304 px`, posição normalizada `0,092207`;
- distâncias aos eventos: `3,061304` e `3,278198 px`;
- distâncias aos endpoints: `3,061304` e `30,139097 px`;
- está `19,308074 px` antes da lacuna, cujo comprimento é `10,831023 px`;
- giro local `0,137445 rad`; endpoints da cúbica `(19; 2)` e `(51; 4)`.

As coordenadas/índices acima são evidência do diagnóstico, não condições de
execução. A sonda obtém a primeira omissão comparando a seleção salva com
os vértices físicos. Também ablou separadamente todas as outras omissões
anteriores; não afirma que o primeiro vértice explique sozinho todo o erro.

| Estado | Pontos em 384 | Intervenção |
| --- | ---: | --- |
| A | 14 | ajuste original completo |
| B | 4 | seleção inicial: eventos 0, 2, 9, 13 |
| C | 5 | B + amostra física de 75% da lacuna |
| D | 5 | B + vértice anterior 1 |
| E | 6 | B + ambas as amostras |
| F | 13 | A removendo somente o vértice 1 |

F é uma intervenção válida com endpoints/ordem/conectividade preservados,
mas **não** uma representação geometricamente exata da polilinha original:
remover a quina troca dois lados por uma corda, com afastamento local máximo
`0,217407 px` em 384 (`0,065076 px` em 192). Essa diferença fica explicitada,
em vez de atribuir sua consequência exclusivamente à contagem de pontos.

### Controles, handles e cadeia causal

P0 `(19; 2)` e P3 `(51; 4)` permanecem fixos em todos os estados. Os dois
controles interiores, em coordenadas locais:

| Estado | C1 | C2 | Comprimentos dos handles |
| --- | --- | --- | --- |
| A | `(29,069299; −2,172362)` | `(41,564321; −1,314146)` | 10,899513 / 10,829229 |
| B | `(30,714068; −1,904689)` | `(39,871131; −0,451547)` | 12,347712 / 11,986158 |
| C | `(29,911359; −1,637120)` | `(40,842731; −1,629236)` | 11,501582 / 11,612856 |
| D | `(30,029358; −2,570176)` | `(40,346451; −0,261420)` | 11,938729 / 11,474224 |
| E | `(29,430478; −2,322021)` | `(41,172251; −1,446614)` | 11,290471 / 11,236114 |
| F | `(29,663685; −1,554562)` | `(41,030769; −1,614641)` | 11,240511 / 11,441581 |

**Primeira decisão que muda:** `start_tangent(points)` usa os dois primeiros
pontos recebidos. Em A/D/E, usa 0→1, com ângulo `−0,392828 rad`. B/C
omitiram 1 e usam 0→2, com ângulo `−0,321751 rad`: diferença de `0,071077 rad`.
C recupera apoio perto do fim da lacuna, mas não muda os dois primeiros
pontos. Portanto a direção inicial errada permanece mesmo quando o perfil
terminal quase coincide com A.

A amostra de 75% tem ponto `(48,632095; 2,687689)` e arco normalizado
`0,918442`. Ela também passa a ser o penúltimo ponto usado por `end_tangent`:
a orientação do handle final muda de `0,380506 rad` em B para `0,506068 rad`
em C/E, próxima dos `0,512919 rad` originais. Ou seja, nenhuma das duas
amostras é apenas uma observação interior: ambas participam da estimação
das tangentes nas extremidades.

O ajustador calcula as tangentes antes dos mínimos quadrados. Depois forma
`A0 = b1(t)·T0`, `A1 = b2(t)·T1`, soma a matriz 2×2 C e o vetor X e resolve
simultaneamente os comprimentos dos dois handles. Não há um controle que
seja resolvido temporalmente antes do outro. A direção de C1 muda primeiro
na montagem do problema; o termo cruzado não nulo acopla a solução de C2.

Exemplo C→E, com a direção final fixa:

- matriz C: `[[0,187115; −0,089610], [−0,089610; 0,247965]]` →
  `[[0,239456; −0,085804], [−0,085804; 0,248520]]`;
- X: `[1,111493; 1,848923]` → `[1,739467; 1,823633]`;
- alpha: `[11,501582; 11,612856]` → `[11,290471; 11,236114]`.

### Instrumentação do fit, sem reimplementação

`tools/fit_terms_probe` inclui **sem modificar** o `fit.rs` local original
de flo_curves 0.3.1. Chama diretamente seus helpers privados de tangente,
chord-length, geração de Bézier e erro. Observa as somas de C/X, determinante,
alpha e contribuição de cada ponto. Verifica os controles tanto contra a
API original da dependência como contra a sonda `fit_sampling_probe` existente.
Fonte e binário são identificados por SHA256 no relatório.

Todos os **122 estados físicos** retornam uma única curva, exatamente igual
à solução inicial de `generate_bezier`. Erro máximo observado: `0,850956 px`
em 384 e `0,864967 px` em 192, abaixo do limite original de 10 px. Não há
Newton/reparametrização, split, fallback de alpha nem bloco de 100 pontos.
Condição das matrizes: `2,087–4,172` em 384 e `3,095–4,657` em 192.

A parametrização é a soma das distâncias entre as **amostras recebidas**,
normalizada, não o arco completo da polilinha física original. Inserir 1
altera os t dos pontos comuns C→E em no máximo `0,000364918` em 384.
Cada observação tem peso 1 nos mínimos quadrados; não há compensação por
densidade de arco. O relatório contém t, termos individuais e leverage
estatístico (soma 2, correspondente às duas incógnitas dos handles).

Para separar mecanismos, foram feitos oito contrafactuais por transição
B→D, C→E e F→A: tangentes antigas/novas × t antigos/novos × peso da amostra
inserida 0/1. Ao congelar t, todos os pontos comuns mantêm seu parâmetro
exato; o novo recebe interpolação física entre os t vizinhos. Esses
contrafactuais são somente observadores, nunca estados promovidos.

Em C→E de 384, partindo do mesmo estado C:

| Único fator alterado | Deslocamento C1 | Deslocamento C2 |
| --- | ---: | ---: |
| direção inicial | 0,822453 px | 0,373470 px |
| parametrização dos pontos comuns | 0,028066 px | 0,002841 px |
| contribuição da amostra, mantendo direção e t | 0,096880 px | 0,009089 px |
| três fatores juntos, E real | 0,836861 px | 0,376742 px |

Os fatores **não podem ser somados como efeitos independentes**: ao mudar
a direção, mudam a matriz e a influência da observação inserida. A interação
das duas amostras `E−D−C+B` mede `0,204751 px` em C1 e `0,145992 px` em C2;
na área, `+0,176649 px²` antes e `−0,008182 px²` dentro da lacuna.

### Perfil não local e path preenchido

O relatório amostra 1001 posições uniformes no comprimento do Bézier
original e projeta na curva comparada por Newton sobre a geometria exata.
Registra distância, deslocamento normal assinado, integral acumulada,
posição/coordenada do máximo, distância acumulada e contribuições separadas de C1/C2.
Também contém perfis causais B→D, C→E, A→F, B→C e D→E.

Com endpoints fixos, a identidade é:

`ΔQ(t) = 3t(1−t)²·ΔC1 + 3t²(1−t)·ΔC2`.

Ela foi conferida numericamente (resíduo < `7e−14 px`). Os coeficientes
são não nulos por todo o interior: o efeito começa imediatamente após
P0, não no ponto onde a amostra foi inserida. A derivada inicial muda
por `3·ΔC1`. Em C→E, esse vetor é `(−1,442645; −2,054704)`; divergência
máxima `0,285587 px`, em `s=0,272`, ponto global `(186,730145; 158,903691)`,
ainda antes da lacuna. F, removendo somente 1, difere de A em até
`0,243065 px`, máximo em `s=0,238`.

Áreas assinadas contra A, obtidas pela integral exata da faixa entre as
cúbicas com caps de atribuição que se cancelam; negativo = retração:

| Estado em 384 | Antes da lacuna | Lacuna | Depois | Erro de cor local 8× |
| --- | ---: | ---: | ---: | ---: |
| A | 0 | 0 | 0 | 17,781250 px² |
| B | −7,180783 | −4,107129 | 0 | 18,859375 px² |
| C | −2,858295 | −0,005935 | 0 | 14,859375 px² |
| D | −2,983003 | −3,880419 | 0 | 19,218750 px² |
| E | +1,516133 | +0,212593 | 0 | 19,562500 px² |
| F | −3,388663 | +0,014504 | 0 | 14,562500 px² |

E aproxima a cúbica de A (máximo `0,105946 px`), mas adiciona
`1,781250 px²` de coral ao path isolado e aumenta o erro de cor. Não é
correção, nem evidência para “preservar sempre a primeira amostra”. C
compensa parte do excesso original, embora difira mais da geometria de A.
A composição não foi usada para explicar o fit; só foi confirmada depois.

### Reposicionamento físico e contraste 192

Foram testados o ponto original, 25/50/75% do intervalo entre eventos,
máximo giro local e uma varredura diagnóstica de 19 posições, tanto sem
como com a amostra da lacuna. O máximo giro em 384 é o próprio ponto
original; em 192 é o vértice 2, uma intervenção distinta.

Em 384 com apoio de 75% na lacuna, a área total assinada muda de
`+1,856930 px²` no primeiro quarto para `+1,414522` no meio e
`−1,591830` no terceiro quarto. Até alcançar o primeiro vértice físico,
a direção inicial é exatamente constante (`−0,392828 rad`), mas os
comprimentos dos handles continuam variando com o peso/posição do apoio.
Depois, a direção gira continuamente em direção à corda do evento seguinte.
Não existe salto de decisão do ajustador na varredura; há mudança de
derivada ao atravessar vértices da polilinha. Portanto “qualquer ponto
nessa região estabiliza os controles” é falso; não foi procurado um ótimo.

Em 192 há uma amostra **funcionalmente correspondente**: primeira omissão
física 1, local `(24,25; 17,375)`, global `(48,25; 41,375)`, giro `0,055380 rad`,
arco `2,342008 px`, s=`0,043395`, eventos 0/3. O segmento tem 19 vértices,
arco `53,969052 px`, seleção com 7 pontos e lacuna de `12,259199 px`.
Em 384 são 14 vértices, arco `33,200401 px`, seleção com 4 pontos.
São porções e paths diferentes: branco quase uniforme em 192, coral em
384. As coordenadas globais reduzidas à mesma escala não coincidem;
**não são o mesmo subarco duplicado**, nem uma comparação de escala linear.

Apesar disso, o mecanismo é o mesmo: C usa tangente inicial
`−0,764061 rad`; E recupera `−0,831411 rad`. Alterar somente a tangente
desloca C1 `1,412103 px` e C2 `0,904776 px`; alterar somente os t desloca
`0,011145/0,001849 px`. F difere de A até `0,164292 px`. C→E tem máximo
`0,403390 px` em s=`0,249`, antes da lacuna. A interação das duas amostras
mede `0,078004/0,078191 px` nos controles, novamente não aditiva.

Áreas antes/lacuna em 192: B `−10,603900/−1,289914`; C
`−8,452071/+0,054156`; D `−0,786925/−1,219664`; E
`+1,247450/+0,096576`; F `−4,022448/−0,027560 px²`. A área depois
é zero nos dois casos porque a lacuna termina no endpoint. A composição
mascara essas mudanças e todos A..F ficam com erro de cor `42,031250 px²`;
isso não torna seus fits equivalentes.

### Validação, ressalva de repetibilidade e entrega

Foram 60 estados físicos em 384 e 62 em 192. Quarenta e seis estados
foram confirmados por raster em 4×/8×: **92 comparações**. Todas preservam
cobertura e topologia local de 1 componente/0 furos. Controles, tangentes,
orientação/deslocamento e derivadas constam para todos os estados.

Passaram **120 testes Python** (156 na suíte, 36 opcionais ignorados),
131 testes Rust anteriores, 2 doctests e 1 teste novo do observador Rust.
Os **36 SVGs anteriores permanecem byte a byte iguais** à baseline;
a verificação completa fresca também coincidiu em 36/36, com os três
estágios das 12 entradas. Não é o gate experimental 54+12.

Ressalva preservada: a primeira execução do comparador abortou no VTracer
direto do cubo, com SVG bruto diferente; preparado/final eram iguais.
Chamadas repetidas com a mesma entrada produziram versões brutas distintas
na checagem inicial. Uma nova execução completa coincidiu nos 36, mas isso
não apaga a oscilação observada. O SVG divergente, hashes e chamadas
adicionais permanecem no relatório de produção. Não foi investigada nem
“corrigida” essa questão independente; não atribuir sua causa a esta sonda
nem afirmar determinismo absoluto do comparador bruto.

Artefatos: `outputs/backend-investigation/splice-pre-gap-fit/report.json`,
seus SVGs/renders 4×/8× e `splice-pre-gap-production-audit/report.json`.
O diretório `splice-pre-gap-production-check` conserva a tentativa abortada.
Arquivos desta rodada: `tools/splice_pre_gap_fit_audit.py`,
`tests/test_splice_pre_gap_fit_audit.py`, `tools/fit_terms_probe/{Cargo.toml,
Cargo.lock,src/main.rs}` e os dois documentos de checkpoint. Mudanças
anteriores do usuário foram preservadas. Sem alterações em `src/`, backend
Rust de produção, thresholds/parâmetros existentes, commit ou push.

**Conclusão:** a recuperação terminal não fixa a direção inicial nem a
solução global dos handles. O mecanismo dominante é a estimação das
tangentes a partir dos vizinhos recebidos, seguida do acoplamento dos
mínimos quadrados; há contribuições menores de t e peso. Não há decisão
discreta oculta nesses estados. Nenhuma correção/regra é proposta.

**Menor próximo experimento:** com tangentes e t dos pontos comuns
explicitamente congelados aos originais, ablar uma única observação
interior anterior à lacuna. Separar somente sua contribuição na matriz
C/X e nos comprimentos dos handles, sem alterar as direções. Isso mede
o suporte faltante que ainda distingue E de A, sem confundir de novo
remoção de amostra com reestimação de tangente ou compensação do excesso.

## 2026-09-29 — Decomposição causal de arcs: lacuna, restante da cúbica e pintura

**Conclusão:** a diferença dos dois casos tem causas identificadas em
estágios distintos. Em `arcs-384-phase0.5:c4:s10`, recuperar a lacuna
não recupera a **parte anterior da mesma cúbica**, que ainda muda quando
os dois handles são reajustados. Em `arcs-192-phase0.5:c1:s13`, a mudança
geométrica do path quase branco permanece, mas é coberta pelo anel azul
posterior e tem contraste muito baixo com o fundo. As pequenas sobras RGB
dependem também de antialiasing/arredondamento. Não foi criado seletor,
threshold ou regra nova.

### Procedimento e controles

`tools/splice_arcs_decomposition.py` usa os **24 estados já existentes**:
original, inicial, 25/50/75%, maior afastamento à corda, maior giro,
primeiro/último vizinho e cada um dos três vértices físicos internos,
em cada caso. Alguns estados são aliases geométricos; todos permanecem
identificados. Não houve novo fit Rust nem nova inserção adaptativa.
Comparação em 4× e 8×, sem gate experimental 54+12.

As etapas observadas são: Bézier da lacuna em outline; cúbica inteira;
subpath completo em outline e preenchido; path preenchido isolado;
prefixos da pilha de paths; SVG local final. Outlines usam stroke
diagnóstico de 1 px: sua área divergente é **pegada do traço**, não área
perdida pela região preenchida. Há ainda remoção individual de camadas,
target desenhado por último, fill verde de contraste e nonzero↔evenodd.
Esses SVGs são somente observadores/contrafactuais da sonda.

Os limites da lacuna são os dois eventos físicos já registrados. Sua
projeção mais próxima em cada cúbica fornece os parâmetros de corte;
subcurvas exatas são extraídas por subdivisão Bézier. Faixas fechadas
entre original e variante medem a área vetorial assinada por integração
polinomial. Os segmentos retos nos limites são tampas de atribuição;
cancelam na soma lacuna+restante. Erro máximo dessa soma nos 24 estados:
`1,3e-12 px²`. Positivo é expansão do fill-alvo frente ao original;
negativo é retração. Isso **não** é automaticamente ganho/perda ante a
referência controlada.

Para o raster, cada pixel é atribuído à lacuna ou ao restante por sua
projeção no comprimento de arco da polilinha física original. Essa partição
contabiliza todos os pixels alterados exatamente, mas não é numericamente
idêntica à partição por faixas vetoriais e tampas. As duas medições são
guardadas separadamente. A exposição vetorial usa as curvas dos paths
superiores amostradas geometricamente, incluindo winding/furos; a integral
da faixa é calculada em 513×16 posições e confirmada em 1025×32 para
inicial/75%, com contornos adjacentes também refinados. É aproximação
numérica de clipping vetorial, independente dos pixels do render.

Nos **24/24 estados**, somente o comando cúbico investigado muda: fills,
transforms, demais comandos, outros subpaths e demais paths permanecem
iguais. Todos os 24 SVGs locais finais de 8× reproduzem os renders salvos
**pixel a pixel**. Nos dois alvos há um único subpath no path modificado:
subpath-fill e path-fill são iguais em **48/48 comparações** (24×2 escalas).
Não há cancelamento novo entre subpaths do próprio alvo.

### 1. Quanto pertence à lacuna e quanto à mesma curva fora dela

| Caso/estado | Área vetorial assinada na lacuna | Antes da lacuna, na mesma cúbica | Total da cúbica |
| --- | ---: | ---: | ---: |
| arcs 192 inicial | −1,2899 | −10,6039 | −11,8938 px² |
| arcs 192 50% | −0,1933 | −9,2017 | −9,3950 px² |
| arcs 192 75% | +0,0542 | −8,4521 | −8,3979 px² |
| arcs 384 inicial | −4,1071 | −7,1808 | −11,2879 px² |
| arcs 384 50% | −1,1194 | −4,0280 | −5,1474 px² |
| arcs 384 75% | −0,0059 | −2,8583 | −2,8642 px² |

Ambas as lacunas são terminais da cúbica; a contribuição posterior é zero.
Nada disso vem de outros comandos do path.

No arcs 384 a 75%, a diferença geométrica bidirecional da **lacuna** é
~0,0063 px, mas a parte anterior ainda difere até ~0,2219 px. Contra o
original, os controles mudam por `C1=(+0,8421;+0,5352)` e
`C2=(-0,7216;-0,3151)` px; as âncoras externas ficam exatamente iguais.
Os termos dos dois handles quase se compensam na lacuna terminal, mas
não na parte anterior. O corte físico é reidentificado em t=0,672856 no
original e t=0,677249 na variante. Não houve movimento de um corte do
backend: são parâmetros de diagnóstico sobre as mesmas estações físicas.

Em 8×, a variante 75% muda **2,953125 px²** do path preenchido:
0,046875 pertencem à lacuna e **2,90625** ao restante. A redução de erro
de cor 17,78125→14,859375 px² se decompõe em −0,015625 px² na lacuna
e **−2,90625 px²** no restante. Portanto a melhora composta vem quase
toda de fora da lacuna, removendo excesso preexistente naquele trecho.
Restaurar seu perfil local não implica restaurar a cúbica ou sua área.

Como contraste, no inicial de arcs 384 o erro aumenta 1,078125 px²:
**+1,046875** da lacuna e +0,03125 do restante (que perde e recupera
áreas de referência em proporções próximas). Em 50%, a melhora de
3,40625 px² se divide em 0,8125 na lacuna e 2,59375 no restante. Não
confundir a área bruta alterada com a mudança líquida de fidelidade.

### 2. Por que 11,91/11,92 px² ficam ocultos em arcs 192

O alvo é o path 1, fill `#FEFDFD`, sobre o fundo 0, `#FEFEFE`.
O anel azul é o path 2, `#173F6B`, com contorno externo e furo interno;
o coral é o path 3 e não cobre a janela investigada. Nenhum deles muda
de geometria entre os estados.

Na seleção inicial, o path isolado perde **11,921875 px²**, exatamente
763 pixels do render 8×. A partição física é **1,203125 px² na lacuna**
e **10,71875 px² no restante**. No composto, 762 desses pixels não
mudam de RGB: **11,90625 px² ocultos** e 0,015625 px² expostos na
máscara alterada. O RGB total do recorte muda 0,03125 px², pois há
também um pixel de antialias fora da máscara binária divergente. O erro
de classe contra referência permanece **42,03125 px²**.

A causa combina ordem, cobertura e fill de baixo contraste:

- **523 pixels = 8,171875 px²** ficam sob cobertura azul totalmente
  opaca; a mudança do branco inferior não pode aparecer nesses pixels.
- **240 pixels = 3,75 px²** ficam sob cobertura azul parcial. No fill
  original, 239 deles ficam com o mesmo RGB após composição; somente
  um ainda difere. A diferença de apenas um nível entre os dois brancos,
  misturada pelo antialias e arredondada para RGB de 8 bits, é suprimida.
- Com fill verde de contraste no alvo e a **mesma geometria/ordem**,
  os 240 pixels parcialmente cobertos passam a exibir diferença;
  os 523 opacos continuam ocultos. Isso separa ocultação geométrica
  de supressão de contraste/arredondamento.

Antes do azul, 570 dos 763 pixels já mostram diferença RGB e 193 não
mostram, devido ao fill quase igual ao fundo. Acrescentar o azul suprime
569 dos 570 detectáveis. A comparação dos prefixos cai de 11,84375
px² RGB divergentes (incluindo antialias) para 0,03125; o coral posterior
não altera isso. Remover o azul recupera o prefixo anterior; colocar o
alvo quase branco por último expõe todos os 763 pixels da máscara alterada.
Nenhum desses contrafactuais é uma correção proposta.

Na geometria contínua, a faixa inicial tem ~11,8938 px². A integração
refinada encontra apenas ~`0,000012 px²` fora dos fills superiores;
quase tudo está geometricamente coberto. A incerteza de subdivisão/clipping
é maior que uma conclusão exata sobre essa sobra minúscula. A cobertura
raster parcial vem da amostragem das bordas, não de uma faixa contínua
ampla exposta. Em 75%, há uma pequena expansão geométrica fora do azul
(~0,055 px²), mas ela continua branca sobre branco e não muda a classe
final; assim a visibilidade também exige considerar o fill.

### 3. Em qual estágio os casos se separam

**Gap→cúbica inteira:** aqui aparece a explicação da área não restaurada
em arcs 384. A lacuna de 75% já está quase igual, mas o trecho anterior
continua diferente. O fill integra toda a curva, sem criar uma deformação
nova. Subpath→path não acrescenta diferença: as máscaras são idênticas.

**Path→composição:** este é o primeiro estágio que oculta a mudança
geométrica de arcs 192 e mantém exposta a de arcs 384. O primeiro é
um branco inferior coberto pelo azul; o segundo é o coral do último
path. No segundo, **toda** a alteração de máscara fica exposta. Remover
individualmente cada um dos três paths anteriores não altera seu render
local em nenhuma das **72 combinações** (12 estados×2 escalas×3 remoções).
Logo a área residual de arcs 384 não é criada por interação de camadas.
Para métricas de cor, o fill quase branco de arcs 192 já reduz contraste
antes mesmo de acrescentar o azul; por isso não existe um único estágio
de divergência que valha simultaneamente para geometria e cor.

Trocar nonzero por evenodd em toda a composição deixa os **48 renders
idênticos** aos respectivos controles. Os dois alvos têm subpaths simples;
o furo do path azul adjacente foi preservado na medição de winding. Não
foi encontrado mecanismo causal de fill-rule. A ordem de pintura importa
em 192; o preenchimento/antialias determina a pequena sobra RGB. Em 384,
o mecanismo dominante é a extensão da alteração **fora** da lacuna.

### Confirmação raster, limitações e isolamento

As direções principais se mantêm em 4×/8×: erro de classe do arcs 384
original/inicial/75% = **17,1875/18,6875/14,6875** em 4× e
**17,78125/18,859375/14,859375** em 8×. Em arcs 192 todos os 12
estados mantêm 43,125 px² em 4× e 42,03125 em 8×. Pequenas diferenças
RGB nas franjas não convergem pixel a pixel entre escalas e não devem
ser chamadas de mudança de classe ou silhueta nova.

Os híbridos somente-lacuna/somente-restante usam tampas retas e
subdividem a cúbica; são uma confirmação auxiliar. Mesmo o controle
subdividido, geometricamente equivalente, muda um pouco o antialias:
no arcs 384, erro original híbrido 17,734375 contra 17,78125 px² a 8×.
As diferenças são medidas contra o controle híbrido próprio. O residual
de aditividade de erro classificado é até 0,09375 px² em 8× (0,375 em
4×), ao contrário da soma **vetorial assinada**, exata até ~1e-12.
A atribuição raster por estações físicas soma exatamente a diferença
observada do path e do erro de cor; é a contabilidade principal de pixels.

A cobertura total do recorte permanece completa em todas as 48
comparações (2442 px² em 192, 1008 px² em 384), sustentada pelo fundo.
Topologia dos alvos preenchidos na janela: um componente, zero furos,
em todos os estados. Isso é uma auditoria **local**, não um novo gate
global de geometria.

Artefatos: `outputs/backend-investigation/splice-arcs-decomposition/report.json`
e SVGs/renders por estado/etapa/escala; comparação de produção em
`splice-arcs-production-check/report.json`. **150 testes Python:**
114 passaram e 36 integrações opcionais foram ignoradas; **131 Rust
e 2 doctests passaram**. Os quatro novos testes verificam geometria
exata da subcurva, área analítica, cancelamento das tampas e winding do
furo adjacente. **36/36 SVGs de produção idênticos byte a byte**.
Sem alteração em `src/`, Rust, cortes, curvature-back, retract_handles,
inserção adaptativa ou limite de 100; sem gate 54+12, commit ou push.

**Rodada concluída com decomposição causal; nenhuma regra nova.** Próximo
experimento mínimo: ablar uma amostra removida **antes** da lacuna de
arcs 384, mantendo os eventos e a lacuna, para rastrear como esse apoio
desloca C1/C2 e as duas contribuições de área. Medir toda a cúbica e sua
exposição, antes de propor qualquer preservação local. A investigação
dos outros defeitos independentes permanece fora desta rodada.

## 2026-09-29 — Perfil assinado da lacuna: lado e distribuição, sem seletor

**Resultado:** o lado do erro explica o contraste local thin-neck × seam,
mas não fornece por si só uma regra de amostragem. A seleção inicial recua
uma borda quase equilibrada para dentro no `thin-neck-192`, enquanto reduz
um excesso já existente na `seam-384`. `curved-stroke-192` é um terceiro
mecanismo: a seleção aumenta o excesso ao longo de toda a lacuna; uma
amostra central reduz esse deslocamento, sem anular o excesso original.
Nenhuma flag, threshold ou seletor foi alterado.

### Definição e método

`tools/splice_signed_gap_profile.py` lê as ablações já salvas. A abscissa
`s∈[0,1]` é o comprimento de arco **físico** entre os dois eventos
preservados, não o índice dos pontos. Em 201 posições, projeta a polilinha
no Bézier cúbico (8192 intervalos de avaliação). A normal para **fora da
região preenchida pelo path-alvo** vem da máscara do próprio path nos dois
lados da borda. Desvio positivo = borda avançou para fora dessa região;
negativo = recuou para dentro. Isso preserva o significado sob reversão do
percurso, inclusive quando o alvo é o fundo branco. O relatório guarda
201 valores de desvio assinado e absoluto (por meio de `abs`), deslocamento
frente ao ajuste original, média, RMS, integral, extremos com `s` e largura
física dos lobos positivos/negativos. Não há limiar de decisão.

Em paralelo, a distância à **referência vetorial** é medida para círculos,
elipses com stroke e cúbicas das referências controladas (16.384 amostras
vetoriais), com sinal verificado contra a cor-alvo do SVG renderizado a 8×.
O raster é uma verificação independente, não a única medida. A diferença
máxima entre as distâncias vetorial e raster de 8× foi até 0,126 px nos
casos principais, compatível com a discretização da borda. Os resultados
de cor de 4× e 8× mantiveram a mesma direção nos cinco contrastes
principais. Os perfis são locais à lacuna; as áreas classificadas são do
**recorte SVG composto**, portanto não devem ser igualadas à integral
geométrica da lacuna.

| Lacuna | Distância média assinada à referência, original → inicial → amostra | Erro de cor composto 8×, original → inicial → amostra |
| --- | --- | --- |
| thin-neck 192/fase0,5 | −0,001 → −0,380 → +0,033 px (75%) | 18,28 → 25,39 → 17,11 px² |
| seam 384/fase0 | +0,252 → +0,127 → +0,236 px (50%) | 26,56 → 18,92 → 22,05 px² |
| curved-stroke 192/fase0,5 | +0,885 → +1,036 → +0,916 px (50%) | 169,14 → 176,45 → 170,41 px² |
| arcs 384/fase0,5 | +0,181 → −0,202 → +0,076 px (50%) | 17,78 → 18,86 → 14,38 px² |
| arcs 192/fase0,5 | +0,015 → +0,121 → +0,031 px (50%) | 42,03 → 42,03 → 42,03 px² |

No thin-neck 192, a referência original alterna: médias por quartil
`[-0,286,-0,175,+0,047,+0,402]` px. A seleção passa a
`[-0,772,-0,667,-0,339,+0,243]`: o recuo ocupa 10,34 dos 13,16 px da
lacuna (antes 7,70), com mínimo −0,779 px. O deslocamento da curva
relativamente ao fit original chega a −0,505 px em `s≈0,27`, **não** no
ponto reinserido a 75%. A amostra terminal altera os dois handles e
redistribui a curva inteira: reduz o trecho interno a 7,43 px, erro médio
de referência +0,033 px e azul ausente 11,06→2,70 px². O ajuste físico
original já tinha média −0,324 px ante a polilinha: não era perfeito,
mas a referência vetorial revela o recuo prejudicial *adicional*.

Na seam 384, o fit original está fora da referência em **todos** os
11,53 px (distância vetorial +0,229 a +0,283 px). A seleção também fica
fora em toda a lacuna, mas reduz a média +0,252→+0,127 px, especialmente
no primeiro quartil (+0,273→+0,091). Portanto não troca excesso por
retração; corrige parte do excesso azul preexistente. A amostra em 50%
devolve a média a +0,236 px e piora a classificação visual, embora
aproxime a curva da polilinha de entrada (média assinada −0,220→−0,344
px do original para a seleção). **Fidelidade à polilinha e à referência
divergem** aqui.

Em curved-stroke 192, os quatro quartis do erro vetorial são positivos:
original `[+0,954,+0,931,+0,872,+0,783]`, seleção
`[+1,105,+1,089,+1,027,+0,926]` e reinserção central
`[+0,985,+0,964,+0,903,+0,813]` px. Há um **lobo amplo e persistente**,
não evidência de dois lobos independentes nem de que dois pontos seriam
necessários. A amostra em 50% condiciona os handles para reduzir o excesso
global, mas deixa +0,031 px de deslocamento médio frente ao original.
O fit original, por sua vez, já excedia a referência. A área composta
segue esse sentido, sem ficar idêntica à integral local. O maior
deslocamento da seleção fica em `s≈0,43`; a amostra de 50% cai perto
dele, enquanto a de 75% vem depois e corrige menos. Isso descreve o
condicionamento do fit, não prova que sempre se deve inserir no máximo.

Em arcs 384, a seleção remove excesso coral prévio, mas ultrapassa a
referência e cria retração: largura interna 0→8,55 dos 10,83 px. Inserir
em 50% recupera parte (média +0,076 px), mas ainda há mistura de
excesso/recuo. Inserir em 75% quase repõe o **perfil local original**
(+0,180 contra +0,181 px), porém a área errada composta melhora
17,78→14,86 px². Assim, o perfil da lacuna não explica sozinho todo o
recorte: o restante da cúbica, outras cores/ordem e raster de preenchimento
também participam. Em arcs 192, o perfil muda +0,015→+0,121 px e o path
isolado muda ~11,92 px², mas ~11,91 px² ficam sob outra camada; o erro de
cor composto permanece 42,03 px². É alteração matemática real, quase
totalmente invisível nesse composto.

### Escala, contraexemplos e invariância

Thin-neck 96/fase0,5 tem excesso +0,209→+0,250 px, mas erro de classe
quase estável 11,03→10,97 px². Thin-neck 384/fase0 tem excesso
+0,357→+0,158 px e melhora 33,28→28,11 px²; na **mesma escala** com
fase0,5, o excesso cresce +0,487→+0,593 px e o erro apenas
25,70→26,06 px². Curved-stroke 96/fase0 muda a distância vetorial
+0,258→+0,247 px sem mudar 54,83 px² de cor errada. Logo nem sinal
inicial, nem magnitude, nem escala isolada prediz ganho visual.

Os quatro pares com dez representações salvas (cinco inícios × dois
sentidos; 40 comparações) reconstruíram a mesma lacuna física com desvio
máximo de posição ~`4,1e-14` px e de normal exterior ~`2,3e-12`.
Inverter explicitamente a tangente deu diferença de normal zero nos nove
casos. Isso valida a **definição/medida**, não a invariância do fit ou do
seletor anterior. O sinal permanece ligado ao preenchimento, não ao índice
nem à ordem dos vértices.

Artefato: `outputs/backend-investigation/splice-signed-gap-profile/report.json`
(nove lacunas, estados original/inicial/25/50/75% e perfis completos).
Três testes unitários novos verificam reversão, arco físico e lobos
assinados. Passaram **146 testes Python** (36 integrações opcionais
ignoradas), **131 Rust e 2 doctests**. Reprocessadas as 12 entradas reais:
**36/36 SVGs de produção** foram comparados byte a byte e seguem idênticos
à baseline (`splice-signed-gap-production-check/report.json`). Não foi
executado gate experimental 54+12, como delimitado nesta rodada. Nenhum
`src/`, Rust, `find_splice_points`, `curvature-back`, `retract_handles` ou
inserção adaptativa mudou; sem commit/push. **Decisão:** nenhuma regra proposta; próximo
experimento mínimo deve decompor a diferença entre curva local e área
composta, sobretudo onde um perfil quase igual muda a área (arcs 384) e
onde o perfil muda sem exposição (arcs 192). Só então avaliar se uma
propriedade geométrica e de visibilidade anterior ao render justifica
amostragem conservadora.

## 2026-09-25 — Regressão visível da seleção inicial: ombro do thin-neck

**Resultado:** foi encontrada uma perda da seleção *inicial* que sobrevive ao
fit, `retract_handles`, fill e ordem dos paths, sem usar nenhum ponto
adaptativo. Ainda **não** há regra nova nem candidata aprovada. A sonda
`tools/splice_initial_event_screen.py` triou 15 dos 16 maiores aumentos do
proxy raster local entre os 130 subtrechos já catalogados; um foi ignorado
porque trace e comandos SVG não tinham correspondência exata. Substituiu
somente uma cúbica por vez no SVG experimental já salvo. O maior aumento de
erro RGB frente à referência controlada, após a pintura, foi
`thin-neck-192-phase0.5:c1:s16` (+4055,375 unidades RGB·px² a 4×).
`tools/splice_initial_event_ablation.py` refez exclusivamente esse subtrecho
com o mesmo probe Rust de `flo_curves`, o mesmo `retract_handles` e os paths
vizinhos intactos. Artefatos 4× e 8×:
`outputs/backend-investigation/splice-initial-event-ablation-thin-neck/` e
`splice-initial-event-ablation-thin-neck-final-8x/`; a triagem está em
`splice-initial-event-screen-v3/report.json`.

O ajuste original usa **17 vértices físicos**; o estado inicial escolhe
**seis** (índices 0,1,6,7,11,16). Os eventos preservados são picos de giro
1/6/11 e contatos exatos 7/11. O subtrecho e seus extremos **não mudam**:
esta é uma decisão sobre quais amostras entram no *fit*, não uma alteração
de `find_splice_points` ou da partição. O último evento obrigatório é o
contato/pico 11, em `s=0,69918`; até o extremo final, ficam de fora quatro
vértices de um ombro curvo. O vértice 15 fica em `(42,4)` no sistema local,
`(61,48)` no SVG composto, `s=0,92549`. Tem giro positivo 0,02261 rad,
arestas adjacentes 2,1732/3,2596 px, razão 1,4999, e está a 4 px do outro
contorno; não é contato nem máximo local de giro. A cauda omitida acumula
0,29210 rad de giro, embora cada giro caia progressivamente. A distância
normalizada do vértice 15 ao evento 11 é 0,22631 do arco; ao extremo final,
0,07451. Esses valores são **diagnóstico**, não limiares propostos.

| Estado (somente uma cúbica) | Amostras | Controle 1 local | Controle 2 local | Erro RGB frente à referência, relativo ao original, a 8× | Azul perdido frente ao original, a 8× |
| --- | ---: | --- | --- | ---: | ---: |
| Original | 17 | (16,6646; -2,6646) | (31,3806; -2,7578) | 0 | 0 px² |
| Eventos iniciais | 6 | (17,7115; -3,7115) | (29,8057; -1,5632) | +4031,72 | 7,2344 px² |
| Eventos iniciais + vértice 14 | 7 | (16,9135; -2,9135) | (31,1044; -2,7612) | -276,20 | 0,0781 px² |
| Eventos iniciais + vértice 15 | 7 | (16,8284; -2,8284) | (31,0474; -2,9698) | -688,47 | 0 px² |

**Cadeia causal observada:** a seleção não classifica os vértices 12–15 como
evento → o fit recebe uma cauda curva apenas com evento 11 e extremo 16 →
os controles se deslocam até 1,575 px → o próprio vértice 15 fica a
0,4103 px da cúbica, contra 0,1158 px no original → `retract_handles`
desloca **0 px** nos dois estados → a borda azul preenchida recua sobre o
fundo branco. A 8×, a área azul faltante frente à referência sobe de
4,9531 para 11,2188 px²; a área total de classe errada sobe de 18,9063
para **26,0313 px²**. Entre original e seleção inicial há 15,4531 px² de
pixels RGB alterados; a maior distância entre bordas do path na janela é
0,5154 px. A 4×, a área RGB alterada é 21,3125 px² e o erro aumenta
4055,375: a confirmação a 8× separa o efeito geométrico de antialias.
O azul é o path 1 (`#173F6A`) sobre fundo claro; o path coral posterior não
cobre essa janela. Assim a mudança no path permanece visível depois da
pintura. O path azul **completo** continua com um componente e zero furos
nos estados original, inicial e nas duas reposições: é regressão de
silhueta/cobertura, não ruptura demonstrada da ponte ou do contato.

Ablação unitária: retirar cada um dos quatro eventos internos da candidata
não elimina a perda; retirar o contato/pico 11 a amplia. Em contrapartida,
**acrescentar somente o vértice físico 15** à candidata reduz o erro de
referência até abaixo do original; acrescentar somente o 14 também recupera
quase toda a borda. A hipótese “um pico obrigatório específico é prejudicial”
foi refutada. A decisão causal demonstrada é deixar o **trecho terminal
curvo sem amostra interna**; o vértice 15 é um resgate suficiente, mas não
único. “Adicionar o evento ao original” não é intervenção distinta válida:
o original já contém todos os 17 vértices, e duplicá-lo só mudaria o peso
da amostra. Não há justificativa para fixar um desses índices como regra.

**Contraprovas procuradas, sem gate 54+12:** o catálogo anterior cobre 54
casos controlados e 12 imagens reais. Há caudas finais também em seams,
arcs, thin-neck e imagens reais, mas o mesmo formato não implica piora.
`seam-384-phase0:c3:s9` omite quatro vértices após `s=0,772`, e a seleção
inicial **melhora** o erro RGB em 2277,62; `arcs-192-phase0.5:c1:s13`
omite três após `s=0,773` e muda apenas 0,25 px² de RGB. As caudas têm
giro acumulado 0,104/0,077 rad, ante 0,292 rad no alvo; porém
`arcs-384-phase0.5:c4:s10` soma 0,278 rad e também piora (+378,69 RGB·px²).
Em `Logo Perflex`, `vaca` e `Cubo mágico` há caudas amostradas com giros
menores; não apareceu cauda dessa classe nos subtrechos selecionados do
Mickey. A busca é **somente nos 130 trechos do catálogo**, não nos SVGs
inteiros. Giro acumulado ou tamanho da lacuna, isoladamente, não servem
como veto universal; é preciso testar cobertura/fit exposto versus encoberto.

`tools/splice_initial_event_invariance.py` localizou o mesmo ponto físico
`(61,48)` nas **dez representações salvas** (cinco inícios × dois sentidos):
seu índice/subtrecho muda, mas ele nunca é pico de giro. Na subcurva alvo,
inverter a sequência preserva o conjunto físico de eventos iniciais; inserir
um ponto exatamente collinear em cada uma das **16 arestas**, separadamente,
deixa os vértices físicos iguais e continua omitindo `(42,4)`. Isso verifica
**identificação física**, não equivalência de fit/SVG sob reversão; a
assimetria posterior conhecida continua independente.

Validação desta rodada: **140 testes Python** (36 integrações opcionais
ignoradas), **131 Rust e 2 doctests**; a reconstrução de produção confirmou
**36/36 SVGs idênticos byte a byte** à baseline. Não houve gate de nova
variante em 54+12, porque não foi criada regra. Nenhum `src/`, Rust de
produção, `find_splice_points`, `curvature-back`, `retract_handles`, limite
de 100 ou ponto adaptativo foi modificado; sem commit/push. A intrusão ciano
adaptativa permanece um problema **separado**.

**Menor hipótese seguinte:** comparar, em mais subtrechos expostos e
encobertos, a qualidade do fit em intervalos *entre* eventos obrigatórios,
especialmente caudas curvas sem amostra. Procurar uma propriedade geométrica
que indique quando preservar uma amostra interna sem transformar o vértice
15, o giro 0,292 ou o fixture em exceção. Só depois formular e passar uma
candidata pelo gate completo.

## 2026-09-25 — Subtrecho isolado versus SVG composto (sonda localizada)

**Nenhuma regra nova foi criada ou aprovada.** `tools/splice_composite_context_audit.py`
substitui um único comando cúbico em cada SVG experimental já salvo e preserva
os demais contornos, buracos, fills, transformações e ordem dos paths. Mede
fit original → eventos iniciais → pontos adaptativos; na triple-junction e
no detalhe real também mede o primeiro ponto isoladamente. O SVG salvo é
um quarto controle, não confundido com o fit cru. A sonda reproduz somente
para diagnóstico o `retract_handles` existente, sem alterar o Rust: os
controles calculados coincidiram **exatamente** com todos os segmentos
gravados dos três casos. Máscaras de path e render composto a 4×; o detalhe
real foi repetido a 8×. Artefatos:
`outputs/backend-investigation/splice-composite-context-final/` e
`splice-composite-context-real-8x/`.
É um contrafactual **pós-fit de um único comando `C`**: não recalcula
segmentação, fits vizinhos ou simplificação de cor. Erros de referência
abaixo usam a cor mais próxima no raster, com antialias; topologia é da
janela local, não do SVG inteiro.

| Vizinhança | Original→eventos: área visível alterada | Eventos→final: área visível alterada | Alteração encoberta na segunda passagem |
| --- | ---: | ---: | ---: |
| Seam 192 fase 0,5, buraco branco sobre coral, azul depois | 0 px² | 1282 px² coral→branco | 8,9375 px² pelo azul |
| Triple-junction 384 fase 0, coral pintado depois de azul/branco | 0,4375 px² | 0,3125 px² | 0 px² |
| Detalhe real `small-regions-clean:c1:s55`, ciano sob azul-escuro | 0,1875 px² | 17,4375 px² branco→ciano | 9,1875 px² |

**Seam.** O SVG é a variante experimental `max-turn`, não a saída de
produção. A seleção inicial não muda o fit deste trecho. O ponto adaptativo
retira **1282 px² de coral exposto**; o erro classificado contra a referência
da ROI cai de **1307,9375 para 88,8125 px²**. O afastamento do contato no
traço isolado (0,065→0,790 px) não abre fresta composta: no disco de 4 px,
coral visível cai de 5,9375 a zero, azul permanece em 16,8125 px² e erro
frente à referência cai de 8,125 a 4,0625 px². O azul mascara 8,9375 px²
da expansão branca. Componentes/furos da máscara local ficam estáveis.
O máximo de distância entre bordas preenchidas do original ao final é
**15,25 px** a 4×, coerente com a retirada da grande faixa coral.

**Triple-junction.** No fit **cru**, a seleção inicial cria uma saliência
coral de 301,6875 px² e a adaptação a retira quase toda. Interpretar isso
como SVG final seria errado. `retract_handles` leva os dois controles à
interseção próxima de `(0,152)` local nos três estados. Move controles
entre ~24 e 36 px, mas a mudança composta fica em **0,4375 px²** do
original ao inicial, **0,3125 px²** do inicial ao final e **0,125 px²** do
original ao final. O primeiro ponto responde pelos 0,3125 px²; o segundo
não muda pixel classificado a 4×. O afastamento cru do contato
0,024→3,930 px não persiste: no disco de 4 px, erro frente à referência
fica em **22,5 px²** nos três estados. Na ROI inteira, o erro é
420,0625→420,375→420,1875 px²: mudança pequena, sem melhora ou regressão
relevante demonstrada. Nenhuma nova fresta, componente ou furo na máscara
local. A diferença é neutralizada principalmente **pela retração geométrica
anterior ao SVG**, e não pela ordem de pintura.
O máximo de distância entre bordas preenchidas do original ao final é
**0,25 px** a 4×.

**Detalhe real.** O path ciano é pintado antes do azul-escuro. Dos
9,375 px² mudados na seleção inicial, 9,1875 px² são encobertos; só
0,1875 px² aparecem. O primeiro ponto adaptativo expõe mais 4,25 px² de
ciano; os demais, mais 13,1875 px². O resultado final acrescenta
**17,625 px² de ciano visível** sobre área anteriormente branca
(**18,516 px² a 8×**). Na imagem preparada, **zero** dos novos pixels
se classificam como ciano a 8×; 15,375 px² vêm de área clara e 1,516 px²
de área escura. O render mostra faixa ciano fina junto à borda
azul-escuro/branco: intrusão objetiva, não apenas diferença de curva.
Não surgiu furo no path preenchido nem ruptura comprovada. A contagem de
fragmentos visíveis varia com antialias e escala, portanto não demonstra
nova topologia vetorial.
O máximo de distância entre bordas preenchidas do original ao final
também é **0,25 px** a 4×: deslocamento pequeno ainda pode revelar uma
cor inferior na sobreposição.

**Classificação:** seam — ganho visível, contato cru aparentemente pior
mas sem defeito composto; triple — perda crua de contato quase totalmente
suprimida pela operação geométrica posterior; real — seleção inicial
majoritariamente mascarada, adaptação gera intrusão visível. Nenhum caso
gerou mudança exclusiva da sobreposição sem mudança do path alvo. Máximo,
média ou raster do traço isolado não bastam: controle emitido, fill, painter
order e referência de imagem são necessários. Sem score ou veto novo.
As propriedades físicas já verificadas para cinco inícios, dois sentidos e
inserções collineares não foram alteradas; esta sonda **não** prova
invariância do SVG completo. Correspondências das dez representações em
`splice-initial-event-invariance/report.json`.

Passaram **140 testes Python** (36 integrações opcionais ignoradas),
**131 Rust e 2 doctests**. As 12 entradas de produção foram reprocessadas:
**36/36 SVGs idênticos byte a byte** à baseline. Não foi executado o gate
experimental 54+12. Sem alteração em `src/`, Rust de produção ou parâmetros;
sem commit/push.

**Menor próximo experimento sobre seleção inicial:** escolher entre as
perdas iniciais catalogadas um contorno cuja mudança sobreviva à retração e
à pintura (por propriedade geométrica, não por nome de fixture). Repetir
original→eventos só naquela vizinhança e localizar o evento físico causal,
contrastando um trecho exposto e um encoberto antes de propor aceitação.
A intrusão adaptativa do detalhe real é um mecanismo diferente e não deve
ser usada para justificar mudança dos eventos iniciais.

## 2026-09-24 — Eventos restritos, pontos adaptativos e validação independente (sonda)

**Decisão: não aprovar uma candidata para SVG completo nem para produção.**
Esta rodada cruzou eventos físicos obrigatórios com pontos opcionais do fit,
sem mudar cortes, Rust, `src/` ou `curvature-back`. `tools/splice_joint_event_audit.py`
comparou seis conjuntos (`all`, extremos de giro, contato exato, união de
extremos+contato, pico de mudança de regime e nenhum) nos **130 subtrechos**
selecionados dos **54 casos controlados + 12 imagens reais**. A proposta
adaptativa escolhe o ponto médio do maior intervalo de arco físico e só o
aceita quando o erro contínuo bidirecional curva↔polilinha cai. Limite
experimental de **80 amostras** deixa 20 de folga até a fronteira conhecida
de 100 pontos; não é parâmetro novo do produto. A validação reservada usa
área perdida+adicionada de um traço rasterizado a **4×** e **não participa**
da escolha. Ela ainda é apenas um proxy de linha local, não silhueta SVG
preenchida, componentes ou furos.

Preservar todos os eventos foi viável em **128/130** subtrechos (dois com
82 vértices ficaram fora): erro de escolha melhorou em 16, não piorou em
nenhum; contudo o raster independente melhorou em **24, piorou em 7 e ficou
igual em 97**. Com extremos+contato, todos os 130 couberam (máximo de 20
pontos), mas o erro contínuo melhorou/piorou em **54/45**, enquanto o raster
melhorou/piorou/empatou em **44/72/14**. Só contato deu **17/98/15** no
raster; nenhum evento, **17/99/14** e perdeu 62 contatos. O mesmo conjunto
geométrico pode, portanto, reduzir a métrica do seletor e deformar o desenho.

Na seam esquerda 192, manter o contato/canto e acrescentar uma amostra na
lateral longa em `s=0,50464` altera o controle responsável pelo extravasamento:
erro **15,187→0,756 px**, divergência raster **4574→316**. A tentativa
seguinte, `s` na posição física `(0,38,75)`, elevaria erro **0,756→3,568**
e raster para **4307**, então foi recusada. Na `triple-junction` 384, os
seis pontos obrigatórios preservam erro **4,011 px** e raster **4512**;
inserir `(0,76)` na cauda reta elevaria erro para **9,620 px** e raster
para **5403**, também recusado. Porém reduzir a junção a três pontos de
extremos+contato causa erro **7,518 px** e raster **4794**. O canto de
ambos é estrutural; o efeito da amostra extra depende do conjunto e do
trecho que recebe o ajuste. O raster sem eventos às vezes parece melhor,
mas elimina a garantia de contato/canto, logo não autoriza essa ablação.

`tools/splice_vertex_rescue_audit.py` testou uma segunda hipótese: manter
extremos+contato obrigatórios e oferecer **cada vértice físico omitido**
como amostra opcional, além do ponto médio do maior vão. A decisão continua
usando apenas o erro contínuo; o raster é medido depois. Em 130 trechos,
**13.306 ajustes candidatos**, todos couberam (máximo **37 pontos**), erro
contra o original melhorou/piorou em **95/2**, e raster melhorou/piorou/
empatou em **83/23/24**. As pioras contínuas foram
`arcs-384-phase0.5:c4:s10` (**0,29→0,36 px**) e
`inclined-neck-192-phase0.5:c1:s25` (**0,32→0,53 px**); neste último, a
divergência raster subiu **191→454** a 4× e **777→1851** a 8×. Também
pioraram `small-regions-clean:c1:s55` (**+220** pixels a 4×; **+793** a
8×) e `Mickey_Mouse:c8:s63` (**+17** a 4×; **+48** a 8×). O candidato
salva a seam e melhora a `triple-junction` 384 de erro **4,011→3,947 px**
e raster **4512→4466**, mas transfere erros para outras junções/curvas.

Nos dois `curved-stroke-384` com **82 vértices não collineares**, o seletor
restrito pôde usar **31/29 amostras**: erro **1,437→0,739** e
**1,754→1,044 px**, raster **3664→1999** e **5474→3906**. Há 80 giros
pequenos de mesmo sinal em cada um, sem quina natural demonstrada. Isso é
evidência de que nem todo vértice original precisa ser obrigatório para o
*fit local*, não prova que um Bézier represente corretamente toda a silhueta
final ou que a curva de 384 esteja resolvida. Lacunas da polilinha amostrada
frente à física original: **0,843/0,336 px**. Em uma checagem local a 8×,
ambos melhoraram, mas a regressão do pescoço inclinado também persistiu.

### Invariância de representação desta sonda

`tools/splice_joint_representation_audit.py` confrontou **457 contornos ×
dez representações** (cinco origens × dois sentidos). Conjuntos físicos
de eventos `all`, extremos, pico de regime e nenhum, mais o primeiro ponto
adaptativo, tiveram **zero divergências**. Em 130 trechos, reindexar e
inverter os polígonos vizinhos também produziu **zero divergências** na
classificação de contato. Isso verifica posições físicas, não o SVG final.
Inserções collineares exatas não alteraram o esqueleto/eventos nos 130.

Uma diferença forward/reverse restante apareceu após empatar dois vãos
iguais: escolher `np.argmax` selecionava o primeiro vão *na lista*, que
mudava com o sentido. A sonda agora desempata pela coordenada física do
ponto médio. Nova execução direta e inversa (cada uma com 13.306 ajustes)
deu **zero diferenças nos conjuntos físicos finais dos 130 trechos**. Isto
não corrige nem declara invariante o ajustador ou o pipeline de SVG.

Artefatos: `outputs/backend-investigation/splice-joint-event-audit/report.json`,
`representation.json` e `outputs/backend-investigation/splice-vertex-rescue-audit/`
(`report.json`, `report-reverse.json`). O primeiro relatório conjunto foi
gerado antes do desempate físico; a nova equivalência direta/inversa se
refere aos dois relatórios de resgate. **Não houve gate de SVG experimental**:
as **23 regressões locais independentes** já reprovam a candidata.
Validação: **135 testes Python, 131 Rust, 2 doctests**; as 12 imagens de
produção foram reprocessadas, e os **36 SVGs** ficaram byte a byte iguais
à baseline. Sem commit/push.

**Próximo menor experimento:** explicar por que pontos opcionais que reduzem
erro máximo aumentam área/contato em junções reais; comparar medidas
independentes de cobertura e restrições topológicas antes de aceitar um
conjunto de amostras. Não usar a própria métrica de escolha como aprovação.
Tratar separadamente o caso de curva longa se a geometria exigir mais de um
Bézier. Só uma candidata que passe essas contraprovas locais deve seguir
para SVG/renders completos dos 54+12 casos.

## 2026-09-24 — Taxonomia e ablação de eventos com orçamento finito (sonda)

**Conclusão: nenhum conjunto mínimo universal de eventos foi demonstrado.**
A hipótese de que a regressão da `triple-junction` vinha de preservar todos os
vértices foi **parcialmente refutada**: mesmo sem preservar vértice interno,
forçar 24 pontos piora esse trecho. O principal mecanismo é a redistribuição
das amostras que entram nos mínimos quadrados, e não só o número de eventos
marcados. Nenhum seletor/custo/threshold entrou na produção.

`tools/splice_event_budget_audit.py` conservou os 29 trechos da rodada anterior
e acrescentou, deterministicamente, um trecho de maior giro e um longo por
caso ainda não representado: **130 subtrechos dos 66 casos** (54 controlados,
12 reais). Todas as variações de seam, `triple-junction`, `thin-neck`,
`inclined-neck`, `arcs`, `curved-stroke` e casos reais ficaram no catálogo.
Isso é uma sonda representativa, **não** a ablação individual dos 5.822
segmentos. O registro contém posição física/`s`, sinal e módulo do giro,
giros vizinhos, comprimentos e razão de arestas, distância por arco aos
vértices vizinhos e distância a outros contornos. Contato exato com outro
contorno é só um **proxy** de junção, não uma prova de ownership/topologia.

### Taxonomia física e comparação causal

Nos 130 trechos há **2.256 vértices internos**: 476 extremos locais de
`|giro|`, 182 coincidências exatas com outro contorno e **nenhuma mudança
interna de sinal**. Assim, “somente mudança de sinal” equivale a “nenhum
evento” neste conjunto; não é um discriminador útil dentro desses trechos já
partidos. Os tipos observados são: (a) quina terminal de contato; (b) pontos
de progressão quase collinear antes de uma quina; (c) amostras de curva suave
de mesmo sinal, sem quina isolada. Não se pode chamar (b) de descartável só
porque seu giro é pequeno: ele ainda influencia o fit.

Na seam esquerda de 192 px, o contato está em `s=0,00928`, giro `-0,785398`
rad, arestas **1,414/151 px** (razão **106,77**), seguido de reta longa. Na
`triple-junction-384-phase0:c3:s10`, o contato principal está em `s=0,3127`,
giro `+0,784840` rad, arestas **44,53/152 px** (razão **3,41**); antes dele
há três pontos de progressão com giros `0,000024/0,000076/0,000170` rad.
Ambos são contatos e ambos giram aproximadamente 45°: contato ou giro sozinho
**não** separam as classes. Entre 96/192/384, a seam mantém 45° e sua razão
de arestas cresce **53,03/106,77/214,25**; na junção o canto principal
aproxima-se de 45° e a razão permanece aproximadamente **3,4–4,1**. Os
giros diminutos da progressão diminuem com a escala, mas não são todos
dispensáveis para o ajuste original.

Ablação **sem pontos de preenchimento**: a seam com canto preservado mantém
três pontos e erro **15,187 px**; removê-lo deixa dois pontos e erro numérico
**0,99 px**, mas elimina a quina física obrigatória do conjunto, portanto não
é solução. Na junção de 384, os seis pontos originais erram **4,01 px**.
Remover isoladamente o primeiro ponto minúsculo dá **3,95 px**; remover o
segundo dá **4,37**, o terceiro **6,15** e o canto principal **19,11 px**.
Em 100 combinações exaustivas de pequenos subconjuntos de seam/junção, ao
exigir o contato, a junção 384 atingiu **3,95 px** com os vértices `{2,3,4}`;
em 96/192 a preservação de todos os vértices foi a melhor das combinações
comparadas frente ao ajuste original (**1,20/2,57 px**). Não apareceu um
subconjunto mínimo que se transfira automaticamente entre escalas.

O teste causal de **uma só amostra adicional** esclarece a regressão. Na seam
192, o ponto médio da lateral longa `(0,76,5)` muda o primeiro controle de
`(-34,83,35,83)` para `(-0,70,1,70)` e reduz o erro **15,187→0,756 px**;
um segundo ponto já o sobe para **3,568 px**. Na junção 384, inserir o ponto
médio da longa reta final muda o segundo controle de `(0,153,15)` para
`(0,98,30)` e piora **4,011→9,620 px**. Os vários pontos anteriores já
representavam a aproximação curva ao canto; a amostra adicional dá peso
indevido à cauda reta. Logo, a premissa “preservar o canto da junção é
prejudicial” era incorreta: seu canto é necessário; **preencher a entrada
indiscriminadamente** é prejudicial.

### Orçamentos, trechos longos e candidatos rejeitados

Foram comparadas classes “todos”, “nenhum”, extremos de giro, mudanças de
sinal, união das duas, maior assimetria de arestas e contato exato, com
orçamentos totais **8/24/48/80**, além de evento puro sem preenchimento.
Os eventos obrigatórios entram primeiro; pontos restantes dividem o maior
intervalo de arco físico. Se os eventos excedem o orçamento, a sonda registra
**inviável**, sem eliminá-los silenciosamente. O teto 80 é apenas uma
contraprova com **20 pontos de margem** para a fronteira de 100, não um valor
proposto para produção. Foram **9.418 fits** nessa matriz.

Para “todos”, 8 pontos foram viáveis em **39/130** trechos, 24 em **101/130**,
48 em **121/130** e 80 em **128/130**. Entre os viáveis, comparados ao fit
original com tolerância diagnóstica de `0,01 px`, o orçamento 24 melhorou
19 e piorou **34**; o 80 melhorou 24 e piorou **37**. “Somente extremos” sem
preenchimento melhorou 37, piorou **62** e ficou estável em 31. “Somente
contato” também não generaliza. Nenhuma dessas classes isoladas é uma regra
segura. Todos os fits executados ficaram abaixo de 90 pontos; o teto evitou
cruzar 100, mas **não** demonstrou uma estratégia geométrica suficiente.

Dois `curved-stroke-384` tinham **82 vértices obrigatórios** sob “todos” e
não cabem em 80. São curvas suaves, com 80 giros pequenos de mesmo sinal e
sem mudança de regime claramente pontual. Uma grade de 80 sem eventos deu
**1,45 px** contra **1,44 px** do original num deles, e **1,77** contra
**1,75 px** no outro. Isso sugere que muitos vértices são amostras de curva,
não eventos obrigatórios; ainda não prova que 80 é suficiente para a
silhueta final. Nos segmentos originais auditados, nenhum chegava a 90;
no **contorno inteiro**, a rodada anterior mostrou 179/457 acima de 100 ao
preservar tudo com grade 24. Não há evento natural de subdivisão já
demonstrado nessas curvas suaves, portanto nenhuma partição global foi feita.

Como contraprova do preenchimento forçado, uma sonda **piloto**, ainda com
*todos* os eventos preservados, propôs um ponto no maior intervalo e o
aceitou somente quando o erro físico bidirecional estritamente caiu. Com
teto 80, ela cobriu **128/130** trechos; os dois de 82 ficaram explicitamente
fora. Em 39 trechos aceitou pelo menos um ponto (68 no total), em 16 houve
melhoria >0,01 px e nenhum piorou **segundo a própria métrica usada para
aceitar** — isto é esperado por construção, não evidência independente de
qualidade visual. As seis seams resegmentadas melhoraram: esquerda de
96/192/384 foi **7,23→0,66**, **15,19→0,76** e **31,11→0,69 px**; as
`triple-junction` regressivas mantiveram **1,20/2,57/4,01 px**, rejeitando
o primeiro preenchimento proposto. A rasterização *local de linha central*
a 4× na seam 192 foi de **578/626** pixels perdidos/adicionados para
**105/103**; na junção 384 permaneceu **793/683**. Não é silhueta preenchida
nem gate de SVG completo. O máximo final foi **73 pontos** nos 128 trechos,
sem aproximação a 100. O piloto **não** escolhe um conjunto mínimo de
eventos e não resolve os dois trechos longos; é hipótese de orçamento, não
candidata de produção.

### Representação, direção e limite da evidência

Nas inserções collineares exatas dos **130 trechos**, vértices físicos,
classes diagnósticas e entradas com orçamento foram equivalentes: zero
divergências. Nos **457 contornos × dez representações**, posição/`s`,
extremos e mudanças de sinal dos eventos tiveram zero divergências sob
âncora/direção geométrica. O proxy de contato com *outros* contornos ainda
não recebeu uma auditoria própria sob reindexação desses outros contornos.
No piloto dirigido, erro forward/reverse diferiu no máximo `1,1e-13 px`;
três trechos retos de `inclined-neck` mudaram controle em até **0,403 px**,
mas o lugar geométrico da reta mudou só `4,5e-15 px`. Isso **não refuta** a
diferença de 1,166 px da grade anterior nem prova invariância do fit/fill no
pipeline completo: são entradas e alocações diferentes. `retract_handles`
ficou desligado e não explica estas comparações.

**Decisão:** taxonomia e ablações esclarecem seam versus junção, mas a
escolha mínima de eventos continua **inconclusiva**. O piloto de orçamento
monotônico é promissor apenas na sonda local; não avançar ainda para o gate
SVG 54+12. Menor próximo teste: combinar subconjuntos físicos que retêm
contato/quina com alocação adaptativa em *mais de uma classe de junção*, e
usar um critério de validação independente da métrica que escolhe os pontos;
incluir os dois trechos de 82 pontos e testar se requerem divisão geométrica
real. Só então auditar SVG preenchido, componentes e furos. Não mexer em
`find_splice_points`, `curvature-back`, `flo_curves`, `retract_handles` ou
produção. `arcs-192-phase0` e `curved-stroke-384-phase0` continuam falhas
independentes.

Artefatos ignorados pelo Git: `outputs/backend-investigation/splice-event-budget-audit/`
(`report.json`, `subsets.json`, `pilot-80.json`). Validação final desta rodada:
**133 testes Python** com integrações, **131 testes Rust + 2 doctests**;
as 12 imagens de produção foram reprocessadas e os **36 SVGs** conferiram
byte a byte com a baseline. `git diff --check` não encontrou erro de espaço
(apenas avisos normais de LF/CRLF). Nenhuma mudança em `src/` ou no Rust de
produção. Sem commit/push.

## 2026-09-24 — Entrada canônica por arco e fronteira de 100 pontos (sonda)

**Decisão: normalizar a entrada resolve a dependência de inserções collineares,
mas esta variante não está aprovada como regra geral.** Nada foi conectado ao
pipeline, aos cortes ou ao Rust. `tools/splice_canonical_sampling_audit.py`
consome os mesmos 29 subtrechos da auditoria anterior. Remove somente pontos
collineares dentro de `1e-9 px`, cria uma grade de comprimento de arco com
8/24/64 posições e reinsere **todos** os vértices fisicamente não collineares
como eventos obrigatórios. O número de amostras final pode exceder a densidade
nominal; não há novo limiar de quina nem escolha de cortes. Ajusta com o
`flo_curves` bruto, tolerância 10, sem `retract_handles`.

Foram **724 fits** na sonda. Nas quatro variantes de inserção exata dos 29
trechos, as entradas canônicas correspondentes foram idênticas: **zero**
divergências; controles coincidiram exatamente no confronto direto e a maior
diferença numérica do erro recalculado foi `8,9e-15 px`. Sob inversão, a grade
se inverte fisicamente, mas o próprio fit ainda variou até **1,166 px** de
erro: invariância da amostragem não implica invariância do ajustador/fill.
Nos contornos fechados de **54 controlados + 12 imagens reais**, os **457
contornos × dez representações** deram zero diferenças das entradas canônicas
após fixar apenas para a sonda âncora e direção geométricas. Isso verifica a
representação nesses dados, não um seletor de cortes nem os SVGs finais.

Na seam esquerda de 192 px, o fit original de três pontos erra **15,187 px**.
Cinco pontos com amostra na lateral longa dão **0,744 px**; cinco concentrados
no chanfro curto mantêm **15,187 px**. Com evento preservado, as densidades
8/24/64 geram 9/25/65 pontos e erros **0,874/1,015/1,010 px**: as duas
variantes de cinco pontos agora dão rigorosamente a mesma entrada. Sem
preservar o canto, a mesma grade dá **0,936/2,736/6,657 px** e mantém um
controle inicial longo. Portanto equalizar pontos **sem** o evento não é
suficiente. Nas seis seams resegmentadas, as densidades testadas melhoraram o
erro original, mas em 96 px ainda deixaram cerca de **3,16–3,21 px**; em
192 px cerca de **0,87–1,02 px** e em 384 px **1,43–1,76 px**. O erro
normalizado pela escala não é constante entre 96/192/384.

Os controles legítimos impedem uma promoção: comparando cada densidade com o
fit original nos 29 trechos, em 8 houve **6 melhorias/8 pioras/15 estáveis**;
em 24, **8/10/11**; em 64, **9/10/10** (margem de 0,01 px). No
`triple-junction-384-phase0:c3:s10`, o erro subiu de **4,01** para
**8,82/9,58/9,83 px**. `triple-junction-192-phase0:c3:s10` subiu de
**2,57** para **5,40/5,62/5,68 px**. Portanto corrigir a seam apenas
redistribui o erro em junções genuínas. A comparação rasterizada local foi
feita como **linha central a 4×**: na seam esquerda de 192, pixels perdidos/
adicionados frente à linha física passaram de **578/626** para **543/544**;
em `triple-junction-384-phase0:c3:s10`, de **793/683** para **898/753**.
Esse proxy confirma a direção oposta dos efeitos locais, mas não é uma
silhueta preenchida nem mede componentes ou furos de um SVG completo.
Não há SVG final experimental deste candidato, pois nenhuma regra foi ligada
à cadeia geométrica. Este gate visual/topológico **continua pendente**.

### O segundo mecanismo: bloco de 100 pontos

Foi fixada a **mesma polilinha física** da seam de 192 px e apenas alterado o
número de amostras uniformes para 98, 99, 100, 101 e 102, nos dois sentidos.
O `flo_curves` cria blocos começando nos índices 0 e 100, de até 100 pontos;
bloco com menos de dois pontos é descartado. Com **101**, o último ponto
fica num bloco unitário descartado: o último endpoint retornado ficou a
**1,524 px** do endpoint real no sentido direto e **1,494 px** no inverso.
Com **102**, retorna duas curvas. O `visioncortex` consome somente os
controles da **primeira**, mas usa o endpoint do trecho inteiro: nesse exemplo,
o erro consumido foi **1,511 px** direto e **0,974 px** inverso, enquanto o
fit completo inverso errou **0,054 px**. Os resultados dependem da ordem,
mesmo sem mudar geometria nem evento. Em 24 pontos nominais, **179/457**
contornos fechados já ultrapassam 100 ao conservar todos os vértices; em 64,
dois dos 29 subtrechos representativos ultrapassaram 100. A grade não garante
um único bloco nem custo/complexidade estável.

**Próximo experimento mínimo:** estudar, ainda fora da produção, um conjunto
*restrito e justificado* de eventos geométricos/topológicos a preservar, com
amostragem e limite de pontos tratados juntos. A preservação indiscriminada
de todas as pequenas curvas causa regressões; retirar o canto físico causa
novamente a seam. Não ajustar `curvature-back`, `find_splice_points`,
`retract_handles` ou o limite de 100 para mascarar os sintomas. Exigir
primeiro melhora simultânea de seam e `triple-junction`, estabilidade por
direção e nenhuma transição indevida de bloco; só depois ligar uma candidata
ao gate de 54+12 SVGs/renders, silhueta/topologia.

Artefato: `outputs/backend-investigation/splice-canonical-sampling-audit/report.json`.
Passaram **131 testes Python** com integrações, **131 Rust e 2 doctests**.
As 12 imagens reais foram reprocessadas pela produção e os **36 SVGs
continuaram byte a byte idênticos** à baseline. Não houve commit/push.

## 2026-09-23 — Triagem de evento local circular e qualidade de ajuste

Esta continuação **não criou um novo seletor de cortes**. A hipótese testada
foi se uma descrição física local do vértice poderia fornecer candidatos
independentes do índice inicial e do sentido de percurso, e se a menor aresta
adjacente seria uma escala suficiente para julgar o ajuste de um trecho.
Nenhum threshold de `curvature-back` foi alterado.

### Invariância do descritor, não da partição

Para cada vértice do contorno suavizado, a sonda offline comparou a posição
física, o módulo do giro e os comprimentos menor/maior das arestas adjacentes.
A comparação foi feita como multiconjunto por coordenada, não por índice.
Nos **457 contornos dos 66 casos** (54 controlados e 12 reais), as **dez
representações** (cinco inícios em cada sentido) deram **zero divergências**.
Dois contornos degenerados de `curved-stroke-384` têm um único ponto `(0,0)` e
giro indefinido; registrar `NaN` como valor ausente, e não como chave numérica,
eliminou 18 falsas divergências de comparação. Isso prova a estabilidade do
**descritor local** nesses dados, mas não prova que uma seleção de cortes baseada
nele preserve geometria, silhueta ou topologia.

O produto simples `|giro| × (aresta maior/aresta menor)` **não** identifica uma
classe exclusiva de chanfros problemáticos: há **60.017 vértices** finitos,
**101** com escore >=40 em **29 casos**; os maiores incluem `triple-junction`,
`thin-neck`, `inclined-neck` e `seam`. O valor 40 foi apenas uma consulta de
distribuição, não um threshold proposto. Giro e contraste de comprimento
podem priorizar uma auditoria, mas não autorizam corte por si só.

### Contraprova do limite pela menor aresta

Nas 814 cúbicas canônicas de três amostras, o desvio dirigido máximo da curva
à polilinha dividido pela menor aresta foi **0,132**; nos três chanfros
esquerdos das seams resegmentadas foi **5,11 / 10,74 / 22,00** nas escalas
96/192/384. Isso parecia separar os tripletos resegmentados problemáticos
(os três direitos são retraídos posteriormente e ficaram em 0,35–0,44).
Porém a auditoria ampliada para os **5.822 segmentos canônicos com >=3
amostras** encontrou **oito** com razão >1, em `triple-junction`, `vaca` e
`Cubo mágico` (máximo **2,72**); nenhum chegou a 5. Alguns têm 26–63
amostras: a menor aresta depende da densidade de amostragem e não representa,
sozinha, a escala de todo o trecho. Assim, “desvio > menor aresta” **não é uma
regra global segura**. Os segmentos marcados podem ser bons ou ruins
visualmente; esta triagem não os alterou nem presumiu correção.

### Decisão desta triagem

O requisito geométrico é preservar eventos físicos ao percorrer o ciclo e
impedir que uma curva atravesse a escala local do detalhe que o corte deveria
isolar, sem punir trechos longos apenas por conterem amostras densas. Uma
partição circular guiada por qualidade precisa avaliar **trechos candidatos**
de modo simétrico à reversão, localizar qual subtrecho causa desvio e cobrar
qualquer corte adicional contra a complexidade/continuidade. Ainda não há
custo ou limite validado para isso. Não se implementou `find_splice_points`
novo, nem se repetiu o gate de render das âncoras `lex`/`max-turn` já
reprovadas. A dependência posterior de `retract_handles` permanece separada.

**Estado: inconclusivo para um novo seletor; sem promoção.** O próximo teste
mínimo é auditar o erro dirigido por **subtrecho local**, em várias densidades
de amostra do mesmo contorno, antes de propor uma partição do ciclo; então
repetir 10 representações, 54+12 renders e os gates de silhueta/topologia.

Auditoria reproduzível: `tools/splice_local_event_audit.py` lê os traces
salvos e gera `outputs/backend-investigation/splice-local-event-audit.json`.
Passaram **126 testes Python** com as integrações WASM ativas (incluindo dois
testes novos do diagnóstico), **131 testes Rust** e **2 doctests** da fonte
experimental existente. Os **36 SVGs de produção** foram recalculados e
comparados byte a byte com a baseline: todos idênticos. O controle anterior
com a flag de splice desligada conserva 66/66 SVGs e RGBA exatos; como esta
rodada não criou seletor nem SVG experimental novo, não há novo resultado de
render 54+12 ou de topologia que possa ser atribuído ao descritor.
`arcs-192-phase0` e `curved-stroke-384-phase0` seguem falhas independentes.

## 2026-09-23 — Qualidade dos cortes das seams e reversão do fit

**Conclusão: hipótese geométrica sustentada; nenhuma regra nova aprovada.**
Esta rodada não substituiu `find_splice_points`, não mudou thresholds nem
alterou Rust/produção. Foram criadas somente auditorias Python da sonda e
atualizada a documentação. As 54 entradas controladas e 12 reais já salvas
continuam sendo o contexto; não se confundiu estabilidade de cortes com
qualidade do ajuste nem com a dependência posterior de direção.

### O que os dois cortes antigos isolavam

Nas três `seam-{96,192,384}-phase0.5`, o **contorno 2** da região branca tem
oito cortes no seletor original e seis em `lex` ou `max-turn` antes da âncora
posterior. Os dois pontos perdidos são os cantos entre um pequeno chanfro de
45° e uma lateral longa: `(0,1)` e `(76/152/304,1)` em coordenadas locais.
Eles não isolavam uma inflexão: ambos separam duas **arestas retas com escalas
muito diferentes**. O giro no vértice é 0,7854 rad, sem troca de sinal.
As nove sondas com as proteções posteriores e as nove sem elas preservaram
exatamente o RGBA segmentado; a mudança é posterior à segmentação.

No baseline, cada lado do canto entra como um segmento independente de duas
amostras. O ajuste é exatamente uma reta; erro máximo de curva para polilinha
é ~0. Sem os cortes, cada lado vira uma cúbica de **três amostras** que tenta
representar, de uma só vez, o chanfro de 1,414 px e a parede de 75/151/303
px. `fit_from_points` retorna uma única curva, não há descarte de uma segunda.

| Escala | Razão entre as arestas esquerdas | Arco/corda | Desvio das amostras à corda | Curva à polilinha, máximo / RMS esquerdo | Máximo direito após `retract_handles` |
| --- | ---: | ---: | ---: | ---: | ---: |
| 96 | 53,0 | 1,0054 | 0,99 px | 7,23 / 4,72 px | 0,49 px |
| 192 | 106,8 | 1,0027 | 0,99 px | 15,19 / 9,95 px | 0,55 px |
| 384 | 214,3 | 1,0014 | 1,00 px | 31,11 / 20,44 px | 0,62 px |

As medidas são distâncias aproximadas do Bézier amostrado à polilinha de
entrada (128 amostras para a comparação com controles; 2.048 para os detalhes
das seams). Normalizadas pelo tamanho, as perdas do lado esquerdo são
0,0753/0,0791/0,0810: o mecanismo persiste nas três escalas. Já a distância
**das amostras à curva** é só 0,038/0,021/0,016 px. A cúbica passa pelos
três pontos e, entre eles, sai muito da borda. Por isso erro medido somente
nas amostras, razão arco/corda próxima de 1 e desvio da corda de ~1 px
**não** capturam o defeito.

No exemplo de 192 px, o trecho `(1,0) → (0,1) → (0,152)` gera controles
`(1,0), (-34,83;35,83), (0;101,33), (0;152)`. A direção da tangente inicial
acompanha o chanfro, mas seu comprimento é **35,83 vezes** o da primeira
aresta. O arco mede 152,414 px contra uma corda de 152,003 px. Esse controle
externo produz o abaulamento de 15,19 px. A proteção
`retract_handles` não atua desse lado; no canto simétrico direito ela colapsa
os dois controles em `(152,1)` e limita o desvio. A âncora posterior recupera
o corte direito, deixando **sete** cortes no SVG final da variante, mas não
recupera o esquerdo. Isso explica por que a regressão renderizada persiste.

`tools/splice_triplet_survey.py` examinou os traces canônicos dos **66 casos**:
8.857 segmentos, dos quais 814 têm três amostras. Nesses 814, a maior razão
entre arestas adjacentes foi **3,61** e o maior desvio dirigido da curva à
polilinha foi **0,371 px** (mesmas 128 amostras); nenhum tinha a combinação
53–215 e 7–31 px vista nas seams resegmentadas. Há quatro tripletos canônicos
com giro entre 0,7 e 0,9 rad e todos têm desvio ≤0,371 px. Assim, **giro de
45° isoladamente não distingue** bom/ruim. A combinação mensurável de
comprimentos de arestas muito desiguais com alto erro dirigido do ajuste é
promissora, mas os 66 casos não provam um limiar universal. Não foi criada
função de custo nem regra global.

### Primeiro ponto de divergência ao inverter o percurso

`tools/splice_direction_audit.py` comparou `forward:zero` e `reverse:zero` do
`thin-neck-192-phase0.5`, `seam-192-phase0.5` e Mickey, com cortes canônicos
e as regras posteriores desligadas. Polígono, amostras físicas, conjuntos de
cortes e subtrechos de amostras foram equivalentes; a sequência em cada
subtrecho foi exatamente invertida. O winding de todos os contornos mudou
de sinal, como esperado.

Os controles brutos às vezes mudam de coordenada por parametrização, mas o
**lugar geométrico de todas as curvas brutas** permaneceu equivalente dentro
de ~`1e-13` px. A primeira diferença **geométrica**, portanto, ocorre em
`retract_handles`, antes dos comandos SVG/fill. Sua decisão compara somente
os sinais dos ângulos `DAB` e `ABC`; essa comparação é dirigida e escolhe
outra extremidade após reversão. No chanfro esquerdo de 192 px, os ângulos
passam de `(-2,363; -1,274)` rad (sem retração) para `(3,135; -0,489)` rad
(retração). Os controles colapsam em `(0,1)` no percurso inverso. No canto
direito acontece o oposto: o percurso normal recolhe os controles em
`(152,1)`, o inverso não. A diferença entre as curvas finais desses dois
trechos chega a **15,22 e 15,33 px**.

No total, há quatro segmentos da seam com diferença geométrica final >0,05
px; em Mickey são 51, máximo 0,949 px; no `thin-neck`, nenhuma supera 0,05
px (máximo 0,0248), embora 22 pixels de render mudem. A mudança textual dos
comandos SVG e do winding não é, por si, a causa principal: uma ablação que
inverteu **somente** a ordem/direção dos mesmos subpaths cúbicos, conservando
exatamente sua geometria e ordem de camadas, produziu **zero pixels RGB >8**
de diferença nos três casos. O SVG usa o fill-rule `nonzero` padrão. Não se
afirma que winding jamais importe em outros SVGs; nestes três casos, a
primeira divergência causal é a proteção assimétrica dos controles.

### Validação e decisão

As duas âncoras invariantes continuam reprovadas pelas seams, triple-junctions
e casos descritos no checkpoint abaixo; não foram retestadas como se fossem
novas soluções. Os traces das **54 controladas + 12 reais** foram auditados,
incluindo todas as fases/escalas de `thin-neck`, seams, triple-junctions e
Mickey. O comparador salvo mantém 54/54 SVGs controlados e 12/12 reais
canônicos exatos com a nova flag de cortes desligada; o controle de 66
SVGs/RGBA também permanece exato. Nesta rodada passaram **124 Python
(integrações ativas, incluindo dois novos testes de diagnóstico), 131 Rust
e 2 doctests**; a verificação de produção confirmou **36
SVGs byte a byte iguais** à baseline. `arcs-192-phase0` e
`curved-stroke-384-phase0` continuam falhas independentes, não resolvidas.

**Hipótese sustentada para o próximo experimento:** tratar candidatos a corte
como delimitadores de eventos de direção **e de escala das arestas**; avaliar
o segmento resultante pelo desvio dirigido entre curva e polilinha, não
somente pelo resíduo nos pontos ou pelo giro acumulado. Antes de selecionar
uma partição circular, verificar se essa medida resiste à densidade de
amostragem, à escala e a curvas legítimas nos demais casos; manter o número
de segmentos e a topologia sob controle. O segundo problema requer uma
investigação separada de uma retração de controles geometricamente simétrica
à reversão; nenhum ajuste foi aplicado agora.

Artefatos em `outputs/backend-investigation/`: `seam-splice-quality{,-core}`,
`splice-triplet-survey-v2.json`, `splice-direction-audit-v3.json`,
`winding-only-probe-v2` e `seam-splice-production-check`. Ferramentas novas:
`tools/seam_splice_quality.py`, `tools/splice_triplet_survey.py`,
`tools/splice_direction_audit.py`, `tools/reverse_svg_winding_probe.py`;
testes: `tests/test_splice_diagnostics.py`.
Sem integração, commit ou push.

## 2026-09-23 — Cortes circulares: invariância comprovada, qualidade reprovada

**Decisão: as duas implementações testadas foram rejeitadas; nada foi promovido.**
Esta rodada tratou apenas a seleção de cortes de `find_splice_points`. Não
ajustou `curvature-back`, não investigou as causas de `arcs` ou `curved-stroke`
e não alterou `src/` nem a configuração pública. A instrumentação nova está
atrás de `CHROMAPATH_SPLICE_MODE=lex|max-turn` na cópia Rust isolada.

### Causa exata da dependência

`find_splice_points` calcula o giro assinado em cada vértice do ciclo, mas
percorre a lista do índice zero ao último. O primeiro sinal inicializa
`is_angle_increasing`; não há comparação circular explícita com o último
estado. `angle_disp` também começa em zero no índice zero e é zerado a cada
corte por mudança de sinal ou por atingir 45°. Portanto o corte anterior e a
fase do acumulador mudam se a lista for rotacionada. Inverter a sequência troca
o sinal dos giros e qual extremidade de uma transição é visitada primeiro.
O número/distribuição de amostras afeta onde o acumulado cruza 45°; nos casos
com zero ou um corte, o fallback do ajustador escolhe os índices `0` e/ou
`len/2`, outra dependência da representação. Não é um defeito da fórmula de
curvatura isolada.

Uma regra geral precisa decidir cortes por pontos **físicos** do ciclo, com
fase e orientação derivadas da geometria ou com uma partição circular sem
início privilegiado; preservar transições/trechos que sustentam o ajuste, não
somente igualar contagens. Também precisa respeitar o sentido/fill dos
contornos internos e manter a qualidade do fit Bézier.

### Experimentos e métricas

`tools/circular_splice_audit.py` reproduziu exatamente os cortes do Rust em
**4.570 execuções de contorno** (457 contornos × dez representações), sem
divergência da sonda e sem ciclos geometricamente diferentes. Foram usados os
cinco inícios `zero/one/quarter/half/last`, para frente e invertidos, nos
66 casos salvos: 54 controlados (incluindo todos os `thin-neck`, seams e
triple-junctions) e 12 reais (incluindo Mickey).

| Seleção dos cortes | Contornos instáveis entre 457 | Contornos com cortes físicos alterados vs canônico atual |
| --- | ---: | ---: |
| Algoritmo atual | 327 (em 60 dos 66 casos) | — |
| Âncora lexicográfica + orientação geométrica | 0 | 194 |
| Âncora de maior giro absoluto + orientação geométrica | 0 | 168 |
| Duas extremidades de cada mudança de sinal + giro acumulado | 0 | 320 |

Nas duas primeiras alternativas, a fonte experimental normaliza a orientação
pela área assinada, escolhe uma âncora geométrica, executa o acumulador antigo
e mapeia os cortes ao índice original. O fallback de zero/um corte também foi
ancorado no ciclo normalizado. Área nula, contornos autointersectantes e
empates geométricos continuam sem garantia geral além destes 457 contornos.
A terceira foi apenas uma triagem offline:
marcar as duas extremidades da mudança de sinal evita escolher um lado pelo
sentido de percurso, mas acrescenta muitos cortes e **ainda** elimina dois
cortes do contorno crítico das três seams de fase 0,5; não mereceu compilação
nem render completo. Invariância matemática, portanto, não equivale à escolha
de arcos adequada ao ajustador.

As duas âncoras foram compiladas e renderizadas nos **54 controlados e 12
reais**. Comparação com a baseline experimental `curvature-back` canônica:

| Variante | Renders controlados idênticos | Topologia controlada idêntica | Reais idênticos | Falhas no gate de 54 |
| --- | ---: | ---: | ---: | ---: |
| Maior giro | 30/54 | 48/54 | 1/12 | 7 |
| Lexicográfica | 26/54 | 48/54 | 1/12 | 7 |

Ambas falham nas três seams de fase 0,5: o contorno relevante passa de oito
para seis cortes, uma cúbica longa avança sobre a área azul e reaparece coral.
No tamanho 192, o máximo da silhueta sobe de **0,71 para 14,75 px** e o XOR
de **392,25 para 1.611,69 px²**; no 384, de **0,71 para 30,50 px** e de
**806,94 para 5.962,81 px²** (`max-turn`; `lex` chega a 5.964,12 px²).
Componentes/furos mudam também nas três triple-junctions de fase 0,5.
`max-turn` reprova ainda `arcs-192-phase0`, `arcs-192-phase0.5`,
`arcs-384-phase0` e `curved-stroke-192-phase0` por cobertura local; `lex`
reprova `arcs-96-phase0`, `arcs-384-phase0`, `arcs-384-phase0.5` e
`thin-neck-384-phase0` por cobertura/máximo. Não interpretar esses números
como solução das duas falhas antigas de `arcs-192-phase0` e
`curved-stroke-384-phase0`.

No alvo `thin-neck-192-phase0.5`, ambas preservam ponte/topologia e máximo
global 0,75 px, mas o XOR vai de **255,3125 para 255,875 px²** e 340 pixels
RGB diferentes (>8) ficam fora da ROI da junção. Em Mickey, mudam 1.400
(`max-turn`) ou 1.690 (`lex`) pixels RGB; só Logo Perflex permanece idêntica
entre as 12 reais. Assim, nem o alvo principal nem as imagens reais justificam
promover uma âncora.

Um teste Rust direto, com `curvature-back` e a âncora de quinas desligados
para isolar os cortes, usou `thin-neck-192-phase0.5`, `seam-192-phase0.5` e
Mickey em dez representações. Os conjuntos de pontos de corte são equivalentes
em **30/30**, em 43 contornos. Os renders são exatos em **15/30**: todos os
cinco inícios para frente, mas nenhum dos cinco invertidos (até 22, 42.947 e
4.401 pixels RGB diferentes, respectivamente). Logo, depois de estabilizar
os cortes, a ordem/direção do fit Bézier e/ou fill ainda exige investigação
separada. Não atribuir essa diferença residual a `find_splice_points`.

### Isolamento e próximo incremento

Com a nova flag **desligada**, 66 SVGs/RGBA da sonda são exatos, assim como
54/54 SVGs controlados e 12/12 reais do checkpoint experimental anterior. Os
**36 SVGs de produção** continuam byte a byte iguais à baseline. Passaram
**122 testes Python** (incluindo integrações opcionais), **131 Rust** e **2
doctests**. O patch experimental `visioncortex-0.8.10-circular-splice.patch`
foi reconstruído offline por `prepare.py`; os fontes `src/` reconstruídos
coincidem com os testados após normalizar quebras de linha. Binário isolado:
`target-circular-splice/wasm32-wasip1/release/chromapath-backend-probe.wasm`,
SHA256 `3374db84df64f8da1fb44cff70742269374e5629bb38bf77b3b1dea`.

**Próxima hipótese mínima:** medir, no contorno das seams que perde exatamente
dois cortes, o erro de cada arco/fit antes e depois e localizar o evento
geométrico que esses cortes delimitam. Só então testar uma partição circular
por eventos/trechos e qualidade do ajuste, sem escolher um índice canônico
arbitrário. A divergência remanescente sob reversão deve ser separada do
problema dos cortes e do fill de contornos internos. Nenhum threshold ou regra
específica de fixture foi proposto; `curvature-back` permanece experimental.

Artefatos: `circular-splice-offline-audit.json`, `circular-splice-{lex,max-turn}-`
`{controlled,real,compare.json}`, `circular-splice-direct-compare.json`,
`circular-splice-{disabled,canonical-compare,production}` e
`circular-splice-source-verified`, todos em `outputs/backend-investigation/`.
Sem commit/push.

## 2026-09-22 — Invariância de representação do `curvature-back`

**Conclusão: reprovado para o próximo gate; permanece somente experimental.**
Esta rodada não investigou as causas independentes de `arcs` e
`curved-stroke`. Ela alterou apenas a sonda isolada, depois da suavização e
antes da seleção dos cortes, para codificar o **mesmo ciclo de pontos** com
outro início ou direção. Máscara, polígono, suporte, cores e produção não
foram alterados. Foram testados os deslocamentos `zero`, `one`, `quarter`,
`half` e `last` nas duas direções no gate local; no gate amplo foram usados
`forward:{one,quarter,half,last}` e `reverse:{zero,quarter}`.

### Falha causal no alvo

No `thin-neck-192-phase0.5`, a decisão deveria mover sempre o mesmo ponto
físico `(105,75;42,375)` para o vértice original `(108;45)`. Ela ocorre em
`forward:{zero,one,quarter,last}`, mas **não** em `forward:half` nem em nenhum
dos cinco ciclos invertidos. O predicado isolado de déficit de curvatura é
invariante a translação, rotação, escala e reversão; sua integração com os
cortes não é.

A causa aparece antes de `curvature-back`, em `find_splice_points`. O giro é
acumulado linearmente a partir do índice zero e zerado após cada corte. Com o
início original, no ponto `(105,75;42,375)` o acumulado é **0,864188 rad** e
supera o limiar, criando o corte não original esperado. Com meia volta, o
mesmo ponto acumula apenas **0,712720 rad**; o limiar só é alcançado no ponto
seguinte `(104;39)`, com **0,924820 rad**. Esse ponto já é um vértice original,
portanto a precondição da reparação desaparece. Na direção inversa, a mudança
de sinal cria o corte em `(104;39)` antes de visitar a amostra intermediária;
além disso, o padrão dirigido “trecho de três pontos terminando na quina” fica
do lado oposto. Logo, os cortes físicos dependem da fase e a busca da regra
depende da direção.

Não foi acrescentada uma compensação. Corrigir isso exigiria tornar a
partição angular circular e tratar a vizinhança de contato sem direção — uma
mudança estrutural no ajustador inteiro, não um novo threshold local para fazer
o fixture passar.

### Disparos observados nos 66 casos

| Representação | Casos em que `curvature-back` disparou |
| --- | --- |
| `forward:zero` | `thin-neck-192-phase0.5` |
| `forward:one` | `thin-neck-192-phase0.5` |
| `forward:quarter` | `thin-neck-192-phase0.5`, `thin-neck-384-phase0` |
| `forward:half` | `thin-neck-96-phase0`, `thin-neck-384-phase0` |
| `forward:last` | `thin-neck-192-phase0.5` |
| `reverse:zero`, `reverse:quarter` | nenhum |

Assim, a regra tanto perde o alvo como passa a selecionar outros tamanhos/fases
sem mudança geométrica da entrada. Mickey, seams, triple-junctions e as demais
imagens reais não receberam diretamente uma edição de `curvature-back` nesses
modos; suas diferenças vêm da seleção/fase dos cortes e do fit anterior.

### Geometria e SVGs

No alvo, `forward:one` conserva o render canônico, apesar de o texto SVG mudar
por começar em outro ponto. As demais representações mudam o render:

| Representação | Pixels RGB >8 vs canônico | Fora da ROI da junção | XOR total | Máximo | Topologia estrutural |
| --- | ---: | ---: | ---: | ---: | --- |
| `forward:quarter` | 340 | 340 | 255,875 px² | 0,75 px | preservada |
| `forward:half` | 628 | 461 | 254,1875 px² | 0,75 px | preservada |
| `forward:last` | 431 | 431 | 255,8125 px² | 0,75 px | preservada |
| `reverse:zero` | 2.204 | 2.038 | 247,375 px² | 0,75 px | preservada no alvo |
| `reverse:quarter` | 2.387 | 2.221 | 255,125 px² | 0,75 px | preservada no alvo |

O canônico permanece em 255,3125 px² e máximo 0,75 px global/0,707 px no
círculo. Uma área total menor em alguns ciclos invertidos **não é ganho**: há
milhares de pixels deslocados fora da junção e a regra nem sequer dispara.

Todos os 54 SVGs mudam byte a byte quando o ciclo é reescrito, o que é esperado
para `M`/ordem/direção diferentes; a comparação relevante é o render. Casos
com render alterado, listados exatamente:

- `forward:one` (21): `arcs-96-phase0`, `arcs-96-phase0.5`,
  `arcs-192-phase0`, `arcs-192-phase0.5`, `arcs-384-phase0`,
  `arcs-384-phase0.5`, `seam-192-phase0`, `seam-384-phase0`,
  `thin-neck-96-phase0`, `thin-neck-96-phase0.5`, `thin-neck-192-phase0`,
  `thin-neck-384-phase0`, `inclined-neck-96-phase0`,
  `inclined-neck-96-phase0.5`, `inclined-neck-192-phase0`,
  `inclined-neck-192-phase0.5`, `inclined-neck-384-phase0.5`,
  `curved-stroke-96-phase0.5`, `curved-stroke-192-phase0`,
  `curved-stroke-192-phase0.5`, `curved-stroke-384-phase0.5`;
- `forward:quarter` (28): os seis `arcs`; `tips-384-phase0.5`;
  `diagonals-96-phase0.5`; `seam-192-phase0`, `seam-384-phase0`;
  `thin-neck-96-phase0`, `thin-neck-96-phase0.5`,
  `thin-neck-192-phase0.5`, `thin-neck-384-phase0`,
  `thin-neck-384-phase0.5`; `triple-junction-192-phase0`,
  `triple-junction-384-phase0`, `triple-junction-384-phase0.5`;
  `inclined-neck-96-phase0`, `inclined-neck-96-phase0.5`,
  `inclined-neck-192-phase0`, `inclined-neck-192-phase0.5`,
  `inclined-neck-384-phase0`; `curved-stroke-96-phase0.5`,
  `curved-stroke-192-phase0`, `curved-stroke-192-phase0.5`,
  `curved-stroke-384-phase0`, `curved-stroke-384-phase0.5`;
- `forward:half` (29): os seis `arcs`; `tips-192-phase0`,
  `tips-384-phase0`; `diagonals-192-phase0`; `seam-96-phase0`,
  `seam-192-phase0.5`, `seam-384-phase0.5`; `thin-neck-96-phase0`,
  `thin-neck-96-phase0.5`, `thin-neck-192-phase0.5`,
  `thin-neck-384-phase0`, `thin-neck-384-phase0.5`;
  `triple-junction-96-phase0`; `inclined-neck-96-phase0`,
  `inclined-neck-96-phase0.5`, `inclined-neck-192-phase0`,
  `inclined-neck-192-phase0.5`, `inclined-neck-384-phase0`,
  `inclined-neck-384-phase0.5`; `curved-stroke-96-phase0.5`,
  `curved-stroke-192-phase0`, `curved-stroke-192-phase0.5`,
  `curved-stroke-384-phase0`, `curved-stroke-384-phase0.5`;
- `forward:last` (21): os seis `arcs`; `thin-neck-96-phase0`,
  `thin-neck-96-phase0.5`, `thin-neck-192-phase0`,
  `thin-neck-192-phase0.5`, `thin-neck-384-phase0.5`;
  `inclined-neck-96-phase0`, `inclined-neck-96-phase0.5`,
  `inclined-neck-192-phase0`, `inclined-neck-192-phase0.5`,
  `inclined-neck-384-phase0.5`; `curved-stroke-96-phase0.5`,
  `curved-stroke-192-phase0`, `curved-stroke-192-phase0.5`,
  `curved-stroke-384-phase0`, `curved-stroke-384-phase0.5`;
- `reverse:zero` e `reverse:quarter` (47 cada): todos os seis `arcs`,
  `tips`, `diagonals`, `seams`, `thin-neck`, `triple-junction` e
  `inclined-neck`, mais cinco `curved-stroke` — todos exceto
  `curved-stroke-96-phase0`.

Os deslocamentos para frente preservam componentes e furos nos 54 casos. A
inversão muda a topologia estrutural em oito casos (`reverse:zero`): as três
seams fase 0,5 e `triple-junction-{96-phase0,96-phase0.5,192-phase0.5,
384-phase0,384-phase0.5}`. Em `reverse:quarter`, a lista é a mesma sem
`triple-junction-96-phase0`. Isso também comprova que inverter a ordem não é
uma ablação neutra para o ajustador/fill atual; ainda assim, a ausência total
de disparos de `curvature-back` confirma sua dependência direcional.

Nas 12 imagens reais, `forward:{one,half}` preserva apenas o render da Logo
Perflex; `forward:{quarter,last}` e os dois modos invertidos mudam as 12.
Mickey muda em todos os modos não canônicos, embora `curvature-back` não seja
acionado nele. Portanto essas mudanças não podem ser atribuídas à pequena curva
que motivou a rodada anterior.

### Gates e decisão

O gate canônico foi repetido com fonte reconstruída: os **54/54 SVGs** e os
**12/12 SVGs reais** são exatos aos relatórios anteriores. Permanecem somente
as duas reprovações preexistentes: `arcs-192-phase0` (máximo da silhueta) e
`curved-stroke-384-phase0` (cobertura local). Sob as representações alteradas,
o gate reprova respectivamente 6, 3, 4, 4, 13 e 13 casos; são instabilidades
novas da representação e não substituem/resolvem aquelas duas falhas.

Verificação final: **122 testes Python, 131 testes Rust e 2 doctests** passam;
66 SVGs/RGBA com flags desligadas continuam exatos; os **36 SVGs de produção**
permanecem idênticos. A fonte foi reconstruída offline pelo patch aditivo
`visioncortex-0.8.10-junction-representation.patch`; diferenças restantes de
fonte são apenas newline final em dois arquivos. Artefatos principais:
`junction-representation-{audit-local,broad-audit-v2,decisions-*,final-controlled,
final-real,production,disabled,source-final}` e os diretórios por representação
sob `outputs/backend-investigation`.

**Decisão:** a evidência é suficiente para afirmar que o `curvature-back`
atual **não está pronto para o próximo gate**. O ganho canônico continua real,
mas depende acidentalmente da fase/direção dos cortes. Próximo incremento:
investigar, separadamente e ainda na sonda, uma seleção circular de cortes e
uma descrição não dirigida da junção. Só então reaplicar o predicado de
curvatura e repetir toda esta matriz. Não promover nem ampliar a heurística.

## 2026-09-17 — Estabilidade de `junction-back` no thin-neck e no Mickey

**Somente sonda experimental.** Esta rodada não reabriu `arcs`, `curved-stroke`
nem a causa da perda da ponte. O contraponto que regredia era exatamente
`thin-neck-384-phase0.5`: `junction-back` elevava a área divergente renderizada
de **520,5625 para 521,75 px²** (+1,1875). A ponte e a topologia não mudavam;
os pixels diferentes estavam sobretudo na curva do círculo direito.

Os traces `junction-stability-trace` e `junction-stability-analysis-v5`
compararam polígono, amostras suavizadas, cortes, curvas e render. Nos três
casos abaixo, `junction-back` mantinha máscara, polígono e sequência de
amostras **idênticos**: movia só o corte que separa as cúbicas. Os valores de
coordenadas servem apenas ao diagnóstico, nunca à regra.

| Caso | Corte suave → vértice original (mundo) | Recuo na sequência | Aresta entre quinas de contato | Giro esperado no trecho terminal pela curva anterior / giro real da cúbica | Efeito de `junction-back` |
| --- | --- | ---: | ---: | ---: | --- |
| `thin-neck-192-phase0.5` | (124,75; 86,375) → (127; 89) | 1 amostra | 47 px | 0,486 / 0,212 rad | corrige a curva sem perder ponte |
| `thin-neck-384-phase0.5` | (143,191; 125,797) → (142; 123) | 1 amostra | 96 px | 0,203 / 0,247 rad | desloca área da borda; +1,1875 px² de XOR |
| Mickey (dois contornos afetados) | (146,609; 325,965) → (141; 339), no primeiro | 6 amostras | 11 px | 0,042 / 0,439 rad | altera uma curva interna sem ganho demonstrado |

No alvo, os controles da cúbica terminal recolhida coincidiam em `(104;39)`
no sistema local; depois do deslocamento, ficam distintos, aproximadamente
`(103,323;39,543)` e `(103,086;35,649)`. A âncora anterior muda de
`(105,75;42,375)` para `(108;45)` e a tangente de saída dessa curva passa de
`(-0,651;-0,759)` a `(-0,754;-0,657)`. O novo trecho parte com tangente
`(-0,651;-0,759)`, preservando a continuidade. No caso maior, o deslocamento
equivalente muda a borda onde a cúbica antiga **já acompanhava** o giro local;
portanto a condição anterior “duas quinas côncavas + controles recolhidos” era
necessária, mas ampla demais. Mickey também a satisfazia, embora seus contatos
sejam muito curtos e a âncora retroceda seis amostras: não representa a mesma
deficiência geométrica. Sem verdade vetorial para Mickey, a mudança é
**indeterminada visualmente**; o erro máximo do fit sobre as próprias amostras
passava de 0,473 a 0,674 px, e 34 pixels mudavam RGB >8. Isso não prova por si
só piora do desenho real, mas não justifica alterá-lo.

As tangentes deixam a distinção mais nítida: no 384, o final do arco anterior
`(0,392;0,920)` e o início terminal `(0,245;0,970)` já apontam quase na
mesma direção; o reposicionamento os aproxima ainda mais, mas piora a
referência renderizada. No Mickey, já eram praticamente iguais
`(0,427;-0,904)` e `(0,425;-0,905)`; movê-las perturba um detalhe sem lacuna
de tangente a reparar. Em ambos, os controles recolhidos deixam de coincidir
ao mover o corte, mas essa separação isolada não garante melhora. Os arrays
completos de pontos, controles, cortes, tangentes e pixels alterados estão no
relatório de análise; os cortes originais e todas as amostras são preservados
no trace para reproduzir cada comparação.

**Critérios avaliados e rejeitados antes de implementar outra variante.**
Escolher pelo erro do fit contra as amostras dá a
decisão inversa: o erro máximo cresce de 0,166→0,210 px no alvo que melhora
perante a referência, mas cai de 0,471→0,406 px no caso maior que piora.
Distância ao vértice, número de amostras recuadas ou comprimento da ponte
também seriam limiares ad hoc sem mecanismo suficiente; não foram codificados.

**Refinamento `curvature-back`.** Preserva todas as pré-condições de
`junction-back`, mas exige uma propriedade geométrica adicional: no arco
imediatamente anterior, calcula o giro assinado entre os vetores de entrada e
saída e o normaliza pelo comprimento percorrido; projeta esse giro no
comprimento da corda terminal. Só reposiciona o corte se a cúbica terminal
gira no mesmo sentido, porém **menos** do que essa continuação local sugere.
Não há threshold ajustado aos fixtures, ID, cor, nome nem coordenada fixa.
É uma hipótese de continuidade geométrica, não uma prova de que todo arco
deva ter curvatura constante.

Gate local em 4× e recortes 16× (`junction-curvature-gate`):

| Caso | Comparador anterior | `junction-back` | `curvature-back` |
| --- | ---: | ---: | ---: |
| Thin-neck 192 fase 0,5: XOR / máximo do círculo | 255,875 px² / 0,791 px | 255,3125 px² / 0,707 px | **255,3125 px² / 0,707 px**, SVG exato a `junction-back` |
| Thin-neck 384 fase 0,5: XOR | 520,5625 px² | 521,75 px² | **520,5625 px²**, SVG exato ao comparador |
| Mickey: alteração de render vs comparador | 0 | 57 pixels, 34 RGB >8 | **0**, SVG exato ao comparador |

As pontes mantêm a cobertura que tinham no comparador (no alvo, zero área
descoberta na ROI da ponte); cada círculo azul renderizado conserva **um
componente, nenhum furo**. O caso maior ainda tem 8,9375 px² descobertos na
ROI `neck`, já existentes antes de `junction-back`: este refinamento **evita a
regressão**, não corrige esse problema prévio. As seis SVGs das seams são
idênticas às do comparador anterior.

**Gate amplo após aprovação local:** nos 54 casos controlados, 53 SVGs são
byte a byte iguais ao comparador pré-`junction-back`; a única diferença é o
alvo 192, cujo SVG é idêntico ao `junction-back`. Em relação a `junction-back`,
53/54 são iguais; a única diferença é a restauração do 384. Todas as seis
variações de `thin-neck` foram medidas. O gate estrito permanece em **52/54**:
as duas reprovações preexistentes e independentes são `arcs-192-phase0`
(máximo da silhueta) e `curved-stroke-384-phase0` (cobertura local). Não foram
investigadas nesta rodada e não autorizam promoção à produção. As 12 imagens
reais têm SVGs idênticos ao comparador pré-`junction-back`; Mickey volta à
curva anterior. A vaca conserva a diferença já presente de 7 pixels RGB >8
perante `contact-tip`, sem diferença nova desta variante.

**Reprodutibilidade e isolamento:** patch aditivo
`tools/backend_probe/visioncortex-0.8.10-junction-stability.patch`, ativado
somente por `prepare.py --junction-stability` e `fit_variant="curvature-back"`.
Extração offline + cadeia de patches passaram novamente; o fonte reconstruído
difere do diretório de trabalho apenas por nova linha no fim de três arquivos.
Os seis SVGs brutos dos três casos locais, com e sem a variante, ficaram
byte a byte iguais entre builds; o hash do WASM muda com a localização da
fonte, não com esses resultados. **121 testes Python, 130 unitários Rust e
2 doctests passaram**; 66 SVGs/renders com flags desligadas e os **36 SVGs de
produção** permaneceram exatos. Artefatos: `junction-curvature-{local,gate,
full-verified,real-verified,disabled,production}`, `junction-curvature-final-build-local`
e `junction-stability-source-final` sob `outputs/backend-investigation`.

**Decisão:** o critério refinado parece estável e generalizável **dentro desta
bateria**, porque seleciona uma deficiência real de curvatura em vez do nome
ou tamanho do caso e elimina as duas mudanças sem benefício demonstrado.
Ainda é experimental: o gate global tem duas falhas anteriores, faltam
contraprovas adicionais de curvas/junções e invariância do pipeline completo
sob reversão do percurso (o cálculo local foi testado com rotação, escala,
translação e reversão). Não promover `junction-back` nem `curvature-back`.

## 2026-09-17 — Thin-neck: fase dos cortes e suporte do ajuste na junção

**Checkpoint desta rodada. Somente experimento; nada promovido a produção.**
O objeto da investigação foi exclusivamente `thin-neck-192-phase0.5`.
Outras imagens só foram executadas depois de a candidata passar no gate local,
como regressão, sem tentar corrigir seus mecanismos. A correção das seams e o
modo cromático anterior não foram editados. Esta rodada usou `contact-tip`,
**sem ativar a hipótese cromática**; portanto seu gate de 54 não deve ser
confundido com o gate anterior de `contact-tip-color`.

### Cadeia causal comprovada

A instrumentação nova registra o polígono com suas quinas, cada giro e seu
acumulado, todas as amostras suavizadas, cortes, subconjuntos enviados ao
`flo_curves`, controles antes/depois de `retract_handles` e tangentes das
extremidades. Controle e `contact-tip` instrumentados reproduziram SVG e RGBA
salvos exatamente. A ablação que devolve apenas a ponta direita também foi
repetida, sem virar regra.

Coordenadas abaixo são **evidência**, não parâmetros do algoritmo. As listas
Rust do path azul são relativas ao retângulo do cluster: somar `(19,44)`
para obter coordenadas na imagem.

1. As duas pontas continuam azuis em `contact-tip`: `(72,69)` e `(120,69)`.
   No polígono, a borda superior da ponte muda de `(72,70)–(121,70)` para
   `(73,69)–(120,69)`. Na saída para o arco direito, `(122,60),(128,51)`
   passam a `(123,58),(129,50)`. As quatro quinas estruturais da ponte
   continuam marcadas: não é uma quina simplesmente esquecida.
2. `find_splice_points` percorre o contorno fechado, acumula rotação e zera o
   acumulado em cada corte. A mudança da entrada no arco muda a **fase de
   todos os cortes seguintes**. O primeiro corte superior do círculo muda
   de `(137,45)` para `(138.85546875,44.390625)`, depois os demais cortes
   se deslocam em cascata. O trecho inferior em discussão tem as mesmas
   amostras em ambos os casos; não recebeu pixels novos.
3. No controle, o corte inferior está em `(127,89)`; com as pontas, fica em
   `(124.75,86.375)`, uma amostra criada pela subdivisão, não um vértice do
   polígono. No ponto anterior `(127,89)`, o acumulado é só `36.320578°`;
   em `(124.75,86.375)`, chega a `49.514297°` e cruza o limiar existente
   de 45°. Esse corte vira uma âncora obrigatória da curva final.
4. A última cúbica até a junção passa de quatro amostras
   `[(127,89),(124.75,86.375),(123,83),(120,72)]` para somente as três
   últimas. A tangente inicial muda de `(-0.650791,-0.759257)` para
   `(-0.460317,-0.887755)`; a final permanece `(0.263117,0.964764)`.
5. Para essas três amostras, o fit produz controles
   `(121.250526,79.626014)` e `(123.333433,84.222589)`. O teste de
   cruzamento de `retract_handles` é acionado e **ambos** são recolhidos
   para `(123,83)`. No controle os controles são
   `(122.322690,83.543138)` e `(122.086162,79.649260)`, sem recolhimento.
   A amostra deslocada, agora âncora, também fixa o contorno perto do erro
   máximo renderizado `(124.5,86)`.

Logo, não basta dizer que um pixel contaminou a tangente do círculo: a
causa encontrada é **alteração da fase dos cortes → âncora de subdivisão
num trecho terminal com suporte curto → tangente diferente e controles
recolhidos**. O trecho problemático não cruza a quina para ajustar também
a reta da ponte. Todas as chamadas observadas ao fitter retornaram uma só
curva, descartando neste caso a hipótese de truncamento de múltiplas curvas.
Ordem de paths, fill-rule, cor e pós-processamento não mudam nessa correção.

### Candidatas pequenas testadas na sonda

O patch `tools/backend_probe/visioncortex-0.8.10-neck-fit.patch` acrescenta
`CHROMAPATH_FIT_TRACE` e três variantes opt-in. Metadados de vértices/quinas
do polígono acompanham a suavização, sem modificar as amostras.

- `support-join`: remove o corte de subdivisão antes de uma cúbica de três
  amostras com controles recolhidos que termina numa quina preservada.
  Melhora o máximo do círculo, mas aumenta a falta local na junção de
  `0.3125` para `0.875 px²`. **Rejeitada por trocar defeitos.**
- `support-back`: desloca somente esse corte para o vértice original
  anterior, sem atravessar o corte precedente; não move quinas de contato.
  Passa localmente, mas altera 13/54 SVGs e cinco renders reais perante
  a combinação anterior das seams. Há pioras de área: abrangência excessiva.
- `junction-back`: aplica o mesmo deslocamento **somente** quando a aresta
  seguinte é limitada por duas quinas originais côncavas relativamente à
  orientação do contorno. Distingue uma junção/gargalo de quinas convexas
  comuns. É a candidata preferida **ainda experimental**.

A regra não conhece círculos, cores, IDs, nomes de fixtures ou coordenadas.
No alvo, apenas o corte 68 é removido e o 67 é ativado. Polígono, pontos
suavizados e segmentação são idênticos a `contact-tip`; dois trechos cúbicos
adjacentes são reajustados, conservando as duas quinas da ponte e seus pixels.

| Variante | Falta na ponte (px²) | Máximo círculo direito (px, 4×) | Falta na junção direita (px²) |
| --- | ---: | ---: | ---: |
| Controle, fusão inteira | 21 | 0.750000 | 5.0625 |
| Contact-tip | 0 | 0.790569 | 0.3125 |
| Devolver ponta direita, diagnóstico | 4.125 | 0.750000 | 5.0625 |
| Support-join | 0 | 0.707107 | 0.8750 |
| Junction-back | 0 | 0.707107 | 0.0625 |

Todas essas versões têm um componente azul e nenhum furo; a candidata
preserva a conectividade círculo–ponte–círculo. O máximo global do alvo volta
a `0.75 px`; a divergência de área do círculo cai de `55.375` para
`54.6875 px²`. A largura aumentada da ponte já presente em `contact-tip`
não é corrigida: sua divergência continua `42 px²`, embora sem área faltante.
Em zoom, a âncora obrigatória deixa de marcar a pequena deformação inferior.
Checagem adicional do círculo em 8× e 16× confirma que não é apenas efeito
do gate de 4×: em 16× o máximo passa de `0.752600` para `0.707107 px`, e
o XOR local de `54.351563` para `54.074219 px²` (ROI de auditoria diferente
da medição em 4×). A métrica continua sendo distância em grade, não Hausdorff
vetorial exato.

### Validação ampliada, somente após passar no alvo

Comparador: `contact-tip` + as duas proteções existentes das seams, **sem**
regra cromática. `junction-back` mantém **52/54 SVGs exatamente iguais**.
Os únicos alterados são dois tamanhos de `thin-neck`:

- 192 px/fase 0.5: gate passa; divergência total `255.875 → 255.3125 px²`.
- 384 px/fase 0.5: máximo, cobertura das regiões e topologia não pioram,
  mas a divergência total sobe `520.5625 → 521.75 px²`. **Regressão de área
  registrada, não ocultada pela contagem de aprovações.** Não foi investigada
  como novo alvo nesta rodada.

O gate conservado fica em **2/54 reprovações**, ambas já existentes e não
alteradas (`arcs-192-phase0`, `curved-stroke-384-phase0`). Todas as seams,
inclusive as três corrigidas, têm SVG exatamente igual ao comparador.
Cobertura raster e segmentação permaneceram idênticas em 54/54.

Nas 12 imagens reais, **11/12 renders são exatos à combinação anterior**;
só Mickey muda: 57 pixels RGB, 34 acima de diferença 8, numa borda interna
preta/vermelha/branca. O recorte ampliado foi inspecionado: muda a curvatura
de um detalhe estreito. Não há referência vetorial para declarar ganho de
fidelidade ali. A vaca conserva exatamente o resultado das seams; os seus
sete pixels distintos do `contact-tip` puro já existiam antes desta rodada.

Verificações: **120 testes Python passando** (116 anteriores + quatro,
integrações WASM habilitadas, sem skips); **128 testes Rust + dois doctests**;
build WASM offline; **66/66 SVGs e RGBA anteriores exatos com novas flags
desligadas**; **36/36 SVGs de produção exatos à baseline**. `prepare.py
--neck-fit` reconstruiu a cadeia com `git apply --check`. Os 41 arquivos
Rust coincidem após normalizar EOL/espaços finais (35 byte-exatos; 38 apenas
com EOL normalizado). O build da árvore reconstruída também passou e
reproduziu SVG bruto, final e RGBA das quatro variantes locais exatamente.
Os hashes dos dois binários são distintos e estão registrados; não se afirma
identidade binária entre caminhos de compilação diferentes.

Relatórios autoritativos sob `outputs/backend-investigation/`:
`neck-fit-{trace,support,junction}`, `neck-{fit,junction}-{full,real}`,
`neck-fit-disabled`, `neck-fit-production`, `neck-fit-rebuilt-check` e
`neck-fit-final-review`. Este último agrega cadeia causal, controles,
regressões, zooms corretos com a translação da referência e medições 8×/16×.
`neck-fit-review` foi preliminar; `neck-fit-review-final` teve falha de
namespace na renderização. Não usar seus gráficos no lugar da revisão final.

**Conclusão:** causa geométrica identificada e alvo corrigido sem perder a
ponte nem sua topologia, mas ainda não há evidência de segurança geral.
`junction-back` é compensação local para um corte com suporte inadequado,
não eliminação da sensibilidade global da fase dos cortes. Não promover.
Próximo incremento: verificar estabilidade por sentido/início de percurso e
transformações da mesma junção, além de explicar a pequena regressão de
área em 384 px e aprovar o detalhe real alterado, antes de qualquer integração.
Testes sintéticos já cobrem translação, rotação e escala, não garantem
invariância à reversão do contorno. Sem commit/push; `src/` intacto.

## 2026-09-16 — Três perdas residuais após a correção experimental das seams

Checkpoint anterior ao diagnóstico geométrico de 17/09 acima; as seções
seguintes registram etapas anteriores da mesma investigação.

Escopo desta rodada: `arcs-192-phase0`, `thin-neck-192-phase0.5` e
`curved-stroke-384-phase0`. A correção `hole-run-relative` + `curve-anchor` das
seams permaneceu isolada e não foi modificada. Os registros
`residual-stage-audit`, `residual-split-ablation` e `residual-ownership-audit`
confrontam o mesmo raster de entrada com controle nativo e `contact-tip`.
Omitir uma divisão por vez foi **ablação diagnóstica**: IDs e coordenadas desses
registros nunca entram no algoritmo proposto.

| Caso | Primeira divergência causal | Propagação até o gate | Omissão dessa divisão |
| --- | --- | --- | --- |
| `arcs-192-phase0` | A região rejeitada de 17 px é dividida: 10 px para azul e 7 para branco, embora os 7 sejam antialias azul-escuro. | A máscara já perde esses pixels; contorno e Bézier ampliam a diferença. Máximo final 1,00→1,0308 px. | SVG bruto e RGBA voltam **byte a byte** ao controle; máximo 1,00 px. |
| `thin-neck-192-phase0.5` | De uma faixa rejeitada de 55 px, 53 ficam com branco e 2 pontas passam a dois componentes azuis. | A segmentação muda só 2 pixels. A ponte melhora (área descoberta na ROI: 21→0 px²), mas a curva do círculo direito passa a errar 0,7906 em vez de 0,75 px. Polígono e suavização já têm pico 0,7906 em ambos; somente o Bézier do controle o reduz a 0,75. | SVG/RGBA voltam exatamente ao controle, mas a ponte perde os 21 px²; veto completo não é solução. |
| `curved-stroke-384-phase0` | Região rejeitada de 20 px: 12 para branco, 8 para azul no arco. | Máscara e contornos mudam. O SVG **bruto** melhora a ROI da elipse (373,3125→373 px² descobertos), mas no SVG final o gate compara 368,125→368,1875 px². O pós-processador não muda nenhuma geometria/path: só 3/8 fills no controle e 4/9 no `contact-tip`; o render/classificador de antialias após essas trocas amplifica a diferença para o sinal contrário. | SVG bruto e RGBA voltam exatamente ao controle; ROI final volta a 368,125 px². |

Assim, os três compartilham **a primeira operação divergente** (partição/fusão
de uma região rejeitada), mas não a mesma falha estrutural final: borda
atribuída ao fundo em `arcs`, troca de curvatura induzida por duas pontas em
`thin-neck`, e interação entre geometria já diferente e recoloração/render na
curva de 384 px. Extração, polígono, suavização, Bézier e SVG foram medidos
separadamente; não há evidência de um `fill-rule` ou de uma seam comum aos três.

### Hipóteses testadas apenas na sonda

`visioncortex-0.8.10-residual-audit.patch` adiciona um observador de origem e
o modo **isolado** `local-guard-contact-tip-color`. A regra compara o pixel
original com as cores dos destinos *já presentes* na partição; só propõe
reassociação se a distância RGB quadrática atual superar em 2× a alternativa.
Continua exigindo cobertura e ligação de todos os pixels. O primeiro ensaio,
sem restringir o tipo de borda, resolveu `arcs` e a curva de 384 px, mas criou
uma ilhota coral de 1 pixel em cada uma das seams de 192 e 384 px. Gate: **3/54**
reprovados (`seam-192-phase0.5`, `seam-384-phase0.5` e `thin-neck`). Rejeitado.

A segunda hipótese só executa essa correção quando os dois destinos usados na
partição formam um par **neutro/colorido** (canais do neutro variam no máximo
8 unidades). O limiar 8 e a razão 2 são hipóteses, não parâmetros aprovados.
Isso impede o salto azul→coral nas seams e não usa cor/ID/coordenada de fixture
como condição. No alvo, o máximo de `arcs` caiu de 1,0308 para **0,9014 px**;
na elipse de 384 px a área descoberta final caiu de 368,1875 para
**355,3125 px²**. `thin-neck` ficou em 0,7906 px, ainda acima do controle
0,75. As três seams corrigidas continuam com coral residual zero, topologia
correta e máximo 0,7071 px.

Recalculando a topologia **a partir da máscara nova** (não da máscara antiga),
o gate estrito ficou em **1/54 reprovado**, apenas `thin-neck-192-phase0.5`.
Houve 14/54 máscaras alteradas e descritores segmentados de área diferentes
do `contact-tip`, mas **nenhuma** mudou contagem de componentes ou buracos;
nenhuma ficou com pixel raster descoberto. Isso não equivale a
aprovação. Contra o candidato anterior das seams, não apenas contra o controle
nativo, pioraram seis medições: `thin-neck-384-phase0.5` (+44,3125 px² de
diferença total e máximo 0,75→0,7906), quatro `inclined-neck` em diferença
total (+1,75 a +4,25 px²) e `curved-stroke-384-phase0.5` na cobertura da
elipse (300,6875→307,6875 px²). Esses casos ainda passam o gate relativo ao
controle, mas são regressões frente ao melhor experimento anterior.

Ablação independente da ponte de 192 px: devolver só a ponta direita ao
branco restaura máximo 0,75, porém perde 4,125 px² de cobertura na ponte;
devolver só a esquerda perde 4,3125 px² e ainda deixa máximo 0,7906.
As pontas são praticamente simétricas no raster. Não existe evidência para
escolher um lado por cor, tamanho ou posição; nenhuma regra assim foi
integrada. A causa geométrica da diferença de ajuste Bézier ainda requer
investigação própria.

Nas **12 imagens reais**, a variante restrita mudou quatro renders comparados
ao candidato anterior: cubo (4.064 pixels RGB), robô limpo e sua duplicata
`small-regions-clean` (610 cada), e vaca (712). Os demais 8 foram exatos.
Número de paths e cores permaneceu igual nesses quatro; comparação visual em
tamanho inteiro do cubo/robô não mostrou defeito grosseiro, mas sem referência
vetorial e inspeção ampliada isso **não prova ganho**. A mudança anterior das
seams era de só 7 pixels de antialias na vaca; portanto a regra cromática
expande bastante o raio de mudança nas imagens reais.

Verificações: 54 controlados com gate completo; 12 reais; 116/116 testes Python;
123 testes + 2 doctests Rust; build WASM offline; 66/66 SVGs brutos e RGBA
exatos ao `contact-tip` com as flags novas desligadas; **36/36 SVGs de produção
exatos** à baseline. Reconstrução offline do patch em
`residual-source-verify-fixed`: 52/52 arquivos equivalentes após normalizar
quebras de linha e newline final. O patch fica sobre a árvore ignorada de
`outputs/`, sem mexer em `src/`, `main.py` ou dependências. Os relatórios
principais estão em `residual-neutral-controlled-verified/report.json`,
`residual-neutral-real/report.json`, `residual-neck-ablation/report.json` e
`residual-production-verify/report.json` sob `outputs/backend-investigation`.

**Decisão:** nem a regra de cor nem a ablação de uma ponta estão prontas para
produção. Prosseguir no mecanismo do Bézier na junção círculo/ponte e ampliar
contraexemplos da regra neutro/colorido antes de qualquer promoção. Sem commit
nem push nesta rodada.

## Continuação em 16/09 — de máscara limpa a SVG com coral nas seams

Esta seção é posterior à seção “Junções por contato” registrada abaixo no
arquivo e parte dos resultados `junction-tip-*` já concluídos; não
repete a busca de parâmetro de cor nem altera o pipeline instalado. A sonda
`tools/seam_path_audit.py` usou o **mesmo RGBA segmentado** do `contact-tip` e
interrompeu a geometria nos estágios pixel, remoção de degraus, polígono,
suavização e spline Bézier. O SVG final sem flags foi confirmado byte a byte
igual ao `contact-tip` anterior nas seis seams. Uma verificação adicional com
as opções desligadas confrontou todos os **66 casos** (54 controlados + 12
reais): SVG bruto e RGBA idênticos em 66/66. Os SVGs de prefixo mostram as
três camadas na ordem coral (fundo), branco com recorte e azul.

| Seam fase 0,5, coral na ROI inferior (px²) | 96 | 192 | 384 |
| --- | ---: | ---: | ---: |
| Máscara segmentada / contorno pixel | 0 / 0 | 0 / 0 | 0 / 0 |
| Após `remove_staircase` | 5,125 | 10,25 | 20,5 |
| Após `limit_penalties` / suavização | 5,125 | 10,25 | 20,5 |
| Spline final | 5,0625 | 10,0625 | 20,125 |

Nas três seams fase zero todos os estágios têm coral zero nessa ROI. **Primeira
operação causal:** `PathSimplify::remove_staircase`, antes da simplificação por
penalidade e da curva. Na seam de 96px, por exemplo, o recorte branco desce
um pixel entre duas retas horizontais longas; o estágio pixel mantém as duas
quinas, mas `remove_staircase` liga seus extremos com uma diagonal. O contorno
azul é gerado separadamente e não cobre toda a área que essa diagonal expõe.
O coral já existente como camada de fundo reaparece por ordem/sobreposição,
não por nova classificação de cor ou perda de cobertura na máscara. O
`fill-rule` implícito (`nonzero`) não explica a diferença: pixel e polígono usam
o mesmo recorte/ordem, mudando apenas o contorno.

Há **um segundo mecanismo** no canto superior. Nos 96/192/384px fase 0,5 o
polígono e o path suavizado ainda rendem um componente coral; só a etapa de
ajuste Bézier cria uma ilhota separada (em 192px: dois pixels no render 4×,
posição diagnóstica x=84, y=83–84). O ponto `(-1,1)` relativo ao azul existe
no path suavizado, mas o ajuste de curva passa por ele sem transformá-lo em
âncora; o azul cobre menos a borda antialias do recorte branco. Os SVGs
`*-prefix-1/2/3.svg` e os RGBs por prefixo confirmam a exposição progressiva
do coral. Posição e IDs são apenas evidência, nunca condições da regra.

### Regras experimentais e gate integral

O patch isolado `visioncortex-0.8.10-seam-contours.patch` adiciona modos de
diagnóstico por ambiente. `hole-run-relative` preserva um degrau de 1px entre
retas paralelas de mesmo sentido **somente em recortes**, quando ambas as retas
têm pelo menos 1/4 da dimensão menor do contorno (mínimo 2px). A regra não
usa cor, ID nem coordenada de fixture. `curve-anchor` ancora quinas inteiras
com diagonal de 1px e mudança de direção mensurável no ajuste Bézier. São
duas intervenções separadas, e a fração 1/4 e o limiar de ângulo ainda são
hipóteses experimentais, não parâmetros aprovados.

| Variante sobre `contact-tip` | Falhas no gate de 54 | Resultado relevante |
| --- | ---: | --- |
| Preservar todas as quinas com um lado longo | 38 | Corrige coral, destrói detalhes/curvas; rejeitada. |
| Preservar degrau entre retas em recortes | 7 | Corrige faixa inferior, mas introduz falhas em arcos; rejeitada. |
| Mesmo degrau com comprimento proporcional | 6 | Sem novas falhas em relação a `contact-tip`; ilhota Bézier permanece. |
| Comprimento proporcional + âncora de curva | **3** | Três seams passam; ainda não passa gate total. |

O candidato combinado zerou a ROI inferior (5,0625/10,0625/20,125→0px²) e
restaurou 1 componente coral renderizado nas três seams, como a referência.
As máscaras segmentadas são idênticas ao `contact-tip` em **54/54** casos. O
SVG final mudou em apenas quatro: três seams e `curved-stroke-192-phase0`;
neste último, acrescentou um segmento e 0,0625px² de diferença total, sem
piorar cobertura local, topologia ou máximo de silhueta. Pontas, diagonais,
junções, coberturas e detalhes passaram nos critérios já existentes.

Restam **três reprovações**, com SVG do candidato byte a byte igual ao
`contact-tip` nesses próprios casos: `arcs-192-phase0` e
`thin-neck-192-phase0.5` (máximo da silhueta pior que controle), e
`curved-stroke-384-phase0` (cobertura local pior). São perdas da partição
anterior, não da reconstrução das seams. Não misturar esses mecanismos nem
relaxar o gate só porque 6→3.

Nas **12 imagens reais**, máscaras 12/12 idênticas; render 11/12 idêntico ao
`contact-tip`. Na vaca, sete pixels de antialias em uma linha (x=840–846,
y=691) mudaram de tom; não há ground truth vetorial para declarar ganho. A
variante menos restrita causou serrilhado visível no robô, motivo para
descartá-la. Os **36 SVGs de produção** foram refeitos e permaneceram
idênticos à baseline. Suíte Python: **116/116** com integrações Node/WASI;
visioncortex Rust: **123 unitários + 2 doctests**; build WASM offline passou.
Fonte reconstruída offline com o novo patch: **52/52 arquivos iguais** após
normalizar finais de linha. WASM auditado SHA256
`0e146eb503323e159d137d3192c52bcf258f9a2bb2be6bddd31c7e0817e3d54c`.

Relatórios em `outputs/backend-investigation/seam-path-{substage,guard1,
guard2,guard3,smooth-stage,curve-anchor}/report.json`,
`seam-contour-{guard1,hole-run,relative,combined}-controlled/report.json`,
`seam-contour-{hole-run,relative,combined}-real/report.json` e
`seam-production-verify/report.json` e
`seam-contour-disabled-verify/report.json`; a árvore reconstruída está em
`seam-source-verify`. O relatório `seam-path-stage-fixed` também preserva a
primeira comparação pixel/polígono/spline.

**Decisão:** a causa da franja das seams está localizada e a correção
combinada funciona nelas, mas o candidato geral ainda **não está pronto para
produção**. O próximo incremento deve tratar separadamente as três perdas
remanescentes de partição e ampliar contraexemplos de contornos compartilhados
antes de propor promoção. Nenhum arquivo em `src/`, `main.py` ou dependências
foi modificado; sem commit ou push.

## 2026-09-16 — Junções por contato e perda de uma ponta curva

Atualização mais recente colocada antes do detalhamento histórico de 10/09,
para facilitar a retomada; a seção antiga abaixo permanece como checkpoint.

### Ablação da junção que estava pendente

A execução interrompida em 14/09 já havia gerado `junction-ablation`,
`junction-contact-ablation`, `junction-{geometry,counterexamples,stress,regressions}`
e o patch experimental `visioncortex-0.8.10-junction.patch`. A auditoria final
foi completada em `junction-final-audit-20260914.json`: 54 controles nativos,
comparadores anteriores exatos, cobertura completa e 36 SVGs de produção
idênticos. Os 100 testes então existentes passaram com as integrações WASI.

Na junção de 192px/fase 0,5, os merges 500→739, 272→501 e o estado posterior
739→501 não são efeitos independentes: retirar um veto pode fazer outro deixar
de ocorrer. As combinações solicitadas em `junction-ablation` devem ser lidas
pelas intervenções **efetivamente registradas**, não apenas pelo nome da linha.
O pin diagnóstico em 501 muda uma atribuição, mas também dispensa o veto axial
integral dessa origem; sozinho não prova que o pixel explica toda a diagonal.

O candidato `anchor` fixa somente contatos diretamente expostos; `contact-run`
fixa cada componente 4-conectada da máscara de testemunhas axiais ao seu único
destino exposto. Um componente pode conter pontos sem contato direto: na junção
501, um ponto expõe 424 e o segundo é propagado. Com `contact-run`, a área
descoberta da ROI diagonal voltou a 0,125px² nos tamanhos 96/192/384 (igual ao
controle), enquanto `union` perde 17/33,75/67,25px². `anchor` não recuperou a
diagonal. A cobertura raster e a ligação de cada divisão ao destino foram
preservadas. Nenhum ID de fixture é condição desses candidatos.

### A nova perda foi isolada

`contact-run` introduziu perda no traço curvo de 192px/fase 0,5: elipse
descoberta 68,25→85,1875px²; curva aberta 23→23,25px²; máximo da silhueta
1,457738→1,5px. O XOR global até melhora (582,25→526,625px²), provando que
essa medida sozinha não protege detalhes. `anchor` é pior nesse caso:
94,6875px² descobertos na elipse e máximo 21,478188px.

A máscara de `contact-run` protegeu 37 dos 54 pixels da origem diagnóstica 262;
só um deles tinha o destino 323 diretamente exposto. A divisão resultante
mandou 53 pixels a 323 e o pixel 5883 ao fundo 2. Esse pixel toca o apoio fino
552, excluído da lista de destinos sólidos. O veto integral da origem 262 devolve
SVG e RGBA exatamente a `union`; vetar apenas a operação posterior 552 deixa o
resultado de `contact-run`. Assim, a primeira decisão causal está em 262. O
tamanho da máscara, por si só, **não** foi provado como causa: proteger só uma
âncora produz perda ainda maior.

Para separar o destino do pixel da cascata, o patch diagnóstico
`visioncortex-0.8.10-contact-loss.patch` permite reatribuir **um** pixel depois
da proteção, somente com contexto explícito. A verificação de cobertura e
ligação continua ativa. Em 5883: manter fundo 2 não muda nada; enviar a 552
recupera cobertura local, mas mantém máximo 1,5px e piora o XOR global para
586,75px²; enviar ao componente protegido 323 recupera os 68,25/23px² locais
e o máximo 1,457738px. Na junção 501, devolver o segundo ponto de contato ao
fundo reproduz a perda da diagonal. Isso confirma a importância da **ligação
na ponta** em ambos os casos, sem estabelecer ainda uma regra universal.

### Variante espacial mínima e gate completo

`visioncortex-0.8.10-contact-tip.patch` acrescenta `local-guard-contact-tip`
apenas à sonda. Parte de `contact-run` e reassocia ao único destino protegido
adjacente uma parte residual com **exatamente um pixel**. Não usa IDs fixos,
tolerância de cor, raio novo ou ajuste de spline. Nos 54 casos controlados a regra
atuou uma única vez, em 5883→323; nas 12 imagens reais, seus SVGs experimentais
ficaram byte a byte iguais aos de `contact-run`. A condição é uma hipótese
geométrica estreita, não uma decisão aprovada para produção.

| Modo | Reprovações no mesmo gate de 54 casos | Junção tripla fase 0,5 | Curva 192/fase 0,5 |
| --- | ---: | --- | --- |
| `union` | 9 | diagonal perdida | preservada |
| `anchor` | 12 | diagonal perdida | piora acentuada |
| `contact-run` | 7 | diagonal recuperada | nova perda |
| `contact-tip` | 6 | diagonal recuperada | cobertura e máximo recuperados |

As **seis reprovações restantes** de `contact-tip` são `arcs-192-phase0`
(silhueta), as três seams fase 0,5 (topologia renderizada e coral residual no
SVG), `thin-neck-192-phase0.5` (silhueta) e `curved-stroke-384-phase0`
(cobertura local). Na seam fase 0,5 ainda há 5,0625/10,0625/20,125px² de
coral externo no SVG, embora a segmentação esteja limpa. Não relaxar esse gate
nem chamar a variante de solução final.

Relatórios: `junction-loss-final/report.json` documenta ablações por operação e
por pixel; `junction-tip-{geometry,counterexamples,stress,regressions}/report.json`
contém a bateria completa; `junction-tip-final-audit-20260916.json` confirma
comparadores anteriores, cobertura, vaca e produção. O fonte foi reconstruído
offline em `junction-tip-source-check`: 52/52 arquivos iguais aos compilados
após normalizar LF/CRLF. Binário WASI SHA256
`e1dabfb23c2dacc7c9dee7d46fa0508e9f774cb4e246efa7df7a048dcefd958f`.
Os 36 SVGs de produção permanecem idênticos. Os testes finais devem ser lidos
junto do gate vermelho: **116 testes passaram**, com todas as integrações
Rust/Node habilitadas. Testes verdes não aprovam o backend.

Próximo incremento: investigar a franja **no SVG** e a topologia das seams já
segmentadas sem coral, delimitando contorno compartilhado/âncoras após provar
que a partição não piora pontas e curvas. `arcs`, `thin-neck` e o contorno de
384px continuam controles obrigatórios. Não integrar os patches no pipeline.

## 2026-09-10 — Ablação dos vetos e geometria do apoio

### Conclusão desta continuação

O alongamento da origem sozinho realmente protegia associações geométricas
indevidas. Exigir alongamento do destino (`support`) ou da união origem/destino
(`union`) removeu a piora da silhueta das seams, mantendo as linhas recuperadas
e os dois contornos laterais da vaca. **Nenhuma das duas regras está aprovada:**
ambas voltam a perder detalhes nas três junções em fase 0,5. A franja residual
do SVG também permanece. São critérios globais de forma, não prova de
continuidade local ou de alinhamento das tangentes.

### Ablação causal, antes dos novos candidatos

`tools/continuity_ablation.py` executa as oito combinações dos três vetos
observados em seam-192-phase0.5, além dos comparadores nativo e `barrier`.
`--bypass-veto-sources` cancela **somente** `elongated_support`, não a divisão:
reavalia a proteção de anel e mantém os vetos axiais, cobertura e ligação ao
destino. Exige contexto, modo exatamente `local-guard-ribbon`, IDs positivos e
nenhum `skip-source`. O ambiente herdado é limpo antes da sonda. Esses IDs são
exclusivos do diagnóstico da fixture, nunca condições dos candidatos.

| Vetos desligados | Erro máximo da silhueta (px) | Coral externo no SVG (px²) |
| --- | ---: | ---: |
| Nenhum (`ribbon`) | 1,75 | 10,3125 |
| 196 | 3 | 0 |
| 273 | 1,75 | 10,3125 |
| 1024 | 1,75 | 10,0625 |
| 196 + 273 | 0,7071 | 10,3125 |
| 196 + 1024 | 0,7071 | 10,0625 |
| 273 + 1024 | 1,75 | 10,0625 |
| 196 + 273 + 1024 | 0,7071 | 10,0625 |

Desligar os três reproduz o SVG bruto de `barrier`. Retirar só 196 zera o coral,
mas piora a silhueta e fragmenta a região coral em quatro componentes no render.
Portanto não existe uma contribuição independente e aditiva de cada veto.
Os pares com 196 removem a deformação medida; mudar apenas 1024 reduz parte do
coral, mas não corrige o máximo. Cobertura raster completa em todas as ablações.

`support_context` registra coordenadas da origem e do destino antes da decisão,
limitadas a 4096 por região; listas maiores são explicitamente incompletas.
Uma PCA independente em Python mede as coordenadas únicas, sem interferir na
decisão Rust. Na execução `ribbon` da seam:

| Associação | Razão do destino | Razão da união | Ângulo entre eixos |
| --- | ---: | ---: | ---: |
| 196→499 | 3,076 | 2,530 | 74,60° |
| 273→502 | reta exata | 3,058 | 90° |
| 1024→502 | 3,058 | 2,530 | 74,43° |

Razões são de desvios-padrão principais, não de autovalores. `ratio: null` nos
relatórios com região linear significa variância transversal zero. O booleano
`elongated4` continua explícito. O terceiro estado depende dos merges anteriores;
sem o veto 273, a união de 1024 tem razão aproximadamente 3,0 e ângulo 90°.

### Duas hipóteses mínimas comparadas

O quinto patch, `visioncortex-0.8.10-continuity.patch`, adiciona:

- `local-guard-support`: todas as condições de `ribbon`, mais destino com
  razão principal ≥4:1;
- `local-guard-union`: todas as condições de `ribbon`, mais união das coordenadas
  de origem/destino com razão principal ≥4:1.

Reutilizam o fator 4 existente, sem ajustá-lo às imagens. A união deduplica
coordenadas, inclusive se o destino tem camadas. Os dois critérios consideram
o destino inteiro: não medem a tangente apenas no ponto de contato. Anéis,
vetos axiais, cobertura e caminhos de quatro vizinhos continuam protegidos.
Não houve ajuste de cor, Delta E, watershed, raio de busca ou spline.

`union` rejeita os três apoios da seam. `support` ainda aceita inicialmente
273→502, apesar do ângulo reto: duas regiões alongadas não são necessariamente
alinhadas. As cascatas diferentes terminam na mesma geometria das seis seams,
exatamente igual ao SVG bruto de `barrier` para os dois candidatos.

### Ganhos mantidos e regressões

Foram repetidos **54 casos controlados e 12 imagens anteriores**, com nativo,
`barrier`, `ribbon`, `support` e `union`. Os comparadores anteriores continuam
idênticos; os 36 SVGs de produção permanecem byte a byte iguais. Todas as divisões
passam em cobertura e ligação ao destino; nenhum candidato cria pixels alpha
zero onde havia cobertura nas 12 amostras. Isso não garante preservar detalhes.

- Seam fase 0,5: erro máximo volta de 1,25/1,75/3 px para **0,7071 px**, nos
  tamanhos 96/192/384. Coral segmentado zero; coral no SVG ainda
  **5,0625/10,0625/20,125 px²**. Fases zero permanecem sem coral externo.
- Vaca: os **535 pixels cinza** perdidos por `barrier` nas duas ROIs continuam
  preservados. Os 12 SVGs brutos dos candidatos são idênticos aos de `ribbon`,
  inclusive vaca, robôs, cubo e detalhes separados. A vaca mantém 43 caminhos,
  oito cores e 918 pixels RGB diferentes do controle; não é igualdade global
  com o original. Os contornos também foram inspecionados visualmente.
- `thin-lines-384-phase0.5`, a ponte `thin-neck-96-phase0`, os dois contornos
  `curved-stroke-192` e as 12 pontas/diagonais seguem exatos em relação ao controle.
- Nos 54 casos, `support` e `union` produzem 52 SVGs brutos idênticos. As duas
  diferenças são thin-lines-96/192 fase 0,5, no retângulo coral: `union` reduz
  área ausente global de 179→151,5 e 434→378,5 px², mas aumenta área excedente;
  o erro XOR e o máximo permanecem iguais. Não significa recuperar as linhas
  mais finas que o próprio controle já perde.

**Regressão que impede selecionar qualquer uma das duas regras:**

| Triple-junction, fase 0,5 | Área ausente na ROI diagonal, controle/`ribbon` | `support` / `union` |
| --- | ---: | ---: |
| 96 | 0,125 px² | 17 px² |
| 192 | 0,125 px² | 33,75 px² |
| 384 | 0,125 px² | 67,25 px² |

Também piora o número de componentes azuis no render, respectivamente
16→21, 16→23 e 15→24. A região central chamada `junction` não perde cobertura;
é a **diagonal da fixture de junção** que piora. O contexto novo não autoriza
afirmar uma causa por operação antes da próxima ablação.

Em 192 fase 0,5, o contexto mostra:

1. 500→739 forma uma continuação quase vertical legítima (união 537:1),
   preservada pelos três modos;
2. 272→501 acrescenta um topo perpendicular: destino 548:1, união 3,018:1;
   `support` protege, `union` não;
3. em `support`, a origem 739 depois encontra esse destino em L; destino
   3,018:1, união 1,402:1. A proteção de alongamento não é aplicada.

Isso delimita os próximos estados a decompor. Um critério global que corrige a
seam também pode alterar a cadeia que preservava a diagonal de uma junção.

| Variante | Casos reprovados entre 54 |
| --- | ---: |
| `barrier` | 10 |
| `ribbon` | 6 |
| `support` | 9 |
| `union` | 9 |

As nove falhas são arcs-192-phase0, três seams fase 0,5, thin-neck-192-phase0.5,
três triple-junction fase 0,5 e curved-stroke-384-phase0. O gate não foi relaxado.
Não há vencedor apto a integração: `union` é mais coerente para testar a forma
da união, mas não demonstra superioridade geral e não resolve continuidade local.

### Artefatos, verificação e próximo incremento

Tudo sob `outputs/backend-investigation`:

- `continuity-ablation-final/report.json`: oito combinações e controles;
- `continuity-{geometry,counterexamples,stress,regressions}/report.json`:
  baterias completas, SVGs, segmentações e renders;
- `continuity-context/report.json`: seam, junção e vaca, com SVG/RGBA observados
  iguais aos da execução sem contexto;
- `continuity-final-audit.json`: comparadores, cobertura, ROIs, gates e hashes;
- `continuity-source-check`: reconstrução offline dos cinco patches, fonte
  idêntico ao compilado após normalizar quebras de linha.

Binário final: `target-continuity-candidates/wasm32-wasip1/release/chromapath-backend-probe.wasm`,
SHA256 `d677ee60f7c299d0ef0de2ab1cc55d459e2e3f552f11d87ce92b12271a6b8147`.
A primeira ablação em `continuity-ablation` usou um binário somente diagnóstico,
anterior aos candidatos; foi repetida com o final em `continuity-ablation-final`,
com todos os SVGs idênticos. Não misturar o hash preliminar com o final.

**86 testes passaram, incluindo 21 integrações opcionais Rust/Node.** Os 15
novos verificam argumentos/isolamento do ambiente, observador sem efeito,
PCA independente, três vetos, linhas e filtro zero. Testes verdes validam a
instrumentação; `support` e `union` continuam reprovados no gate de qualidade.

Próximo incremento delimitado: decompor a cadeia 500/739/272/501 da junção,
usando as decisões da seam como contraste, antes de formular proteção **local
do trecho de contato**. Comparar um trecho protegido com veto da origem inteira,
sem preservar indiscriminadamente todo apoio em L/U ou reduzir o fator 4 para
fazer a fixture passar. Não abrir spline enquanto partições ainda pioram
detalhes/cobertura/silhueta. A estratégia espacial tem ganhos parciais reais,
mas sua viabilidade sem regressões ainda não foi demonstrada.

Fechamento em **14/09**, após a interrupção por limite de uso: os 86 testes
passaram novamente (21 integrações); a auditoria repetida em
`continuity-final-audit-20260914.json` é idêntica à anterior. Hash do binário,
fonte reconstruído e ausência de alterações em produção foram reconferidos.
`next-steps.md` e o README da sonda agora refletem esse ponto; não foi iniciada
a ablação das junções nem alterado o critério de aceitação.

Produção intacta; sem commit ou push.
## 14/10/2026 — fontes nativas offline, sem execução de build/paridade

Checkpoint manual recebido: cargo-c 0.10.10+cargo-0.86.0 executou no Ubuntu;
Rust 1.92 separado e nove helpers ii já confirmados. Não repetir suites.
Preparação nova: 38 inputs oficiais da receita/patches/fontes congelados,
AOM 3.14.1 única versão ajustada; 350 crates verificados pelos checksums
do Cargo.lock distribuído no librsvg 2.62.91. Nenhum deles declara MSRV
acima de 1.92. Fontes/archives foram apenas inspecionados no Windows.

Kit separado ChromaPath-native-inputs.zip: 200.483.716 bytes, SHA-256
0fe945985554cecee0ccf38efab9388f84133048d3dd5321e28abb04a3dd9564.
399 arquivos hash-verificados/400 entries; AST cinco scripts, Bash sintaxe
de dois scripts e guard de draft validados. Oito testes NOVOS de preparo
passaram; só o teste afetado pelo mapa diagnóstico foi revalidado depois.
Original ZIP/hash e 22 fontes src/api preservados. Nenhum render/fit novo.

Roteiro ubuntu-native-alignment.md: usuário executará prepare.sh usando
venv já existente; grafo Cargo efetivo será podado offline e fixado no
Ubuntu. Fontes transientes/scratch fora do projeto, não ativam renderer.
Build condicional precisa revisão explícita das flags nightly de diagnóstico
omitidas sob Rust estável; não instalar outro compiler automaticamente.
Compilador/glibc differem da receita Rocky8 e grafo Cargo Windows completo
é desconhecido. Nenhuma equivalência de pixels inferida dessas entradas.

Paridade permanece pendente; AOM original não mudou, LF público não mudou,
sem produção/deploy/commit/push. Auditoria host em
outputs/backend-investigation/ubuntu-vm/native-alignment-20261014/host-preparation-audit.json.

